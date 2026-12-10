"""Benchmark the same three designs through two independent GLB workflows."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import os
import platform
import statistics
import subprocess
import tempfile

import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MODELS = {
    "arch": "public/assets/game/gothic-arch.forma",
    "gear": "experiments/mechanical/benchmark-pinion.sculta",
    "scaffold": "public/assets/biology/scaffold.sculta",
}


def import_model(path):
    scene = trimesh.load_scene(path, process=False)
    pieces = []
    for node in scene.graph.nodes_geometry:
        matrix, geometry = scene.graph[node]
        piece = scene.geometry[geometry].copy()
        piece.apply_transform(matrix)
        piece.merge_vertices(merge_tex=True, merge_norm=True, digits_vertex=10)
        pieces.append(piece)
    whole = trimesh.util.concatenate(pieces)
    return pieces, whole


def loops_at_middle(mesh):
    section = mesh.section(plane_origin=(0, 0, 0), plane_normal=(0, 1, 0))
    if section is None:
        return []
    loops = [np.array(points)[:, (0, 2)] for points in section.discrete]
    return sorted(loops, key=lambda points: np.prod(np.ptp(points, axis=0)), reverse=True)


def arch_opening(mesh):
    intersections = trimesh.intersections.mesh_plane(
        mesh, plane_normal=(0, 1, 0), plane_origin=(0, 1, 0)
    )
    positions = intersections.reshape(-1, 3)[:, 0]
    positive = positions[positions > 0]
    negative = positions[positions < 0]
    return float(positive.min() - negative.max()) if len(positive) and len(negative) else None


def dimensional_checks(name, mesh, nominal=None):
    if name == "arch":
        return {
            "opening_at_1m_height_m": arch_opening(mesh),
            "envelope_m": mesh.extents.tolist(),
        }
    loops = [points * 1000 for points in loops_at_middle(mesh)]
    if name == "scaffold":
        holes = loops[1:]
        diameters = [np.max(np.ptp(points, axis=0)) for points in holes]
        return {
            "envelope_mm": (mesh.extents * 1000).tolist(),
            "midplane_pore_loops": len(holes),
            "pore_mean_diameter_mm": float(np.mean(diameters)) if diameters else None,
            "pore_max_diameter_error_mm": float(np.max(np.abs(np.array(diameters) - (nominal or 2)))) if diameters else None,
            "volume_mm3": mesh.volume * 1e9,
        }
    if len(loops) < 2:
        return {"section_loops": len(loops)}
    outside, bore = loops[:2]
    radial = np.linalg.norm(outside[:-1], axis=1)
    order = np.argsort(np.arctan2(outside[:-1, 1], outside[:-1, 0]))
    threshold = 1.25 * (nominal or 20) / 2 + 0.75
    above = radial[order] > threshold
    return {
        "outside_diameter_mm": float(2 * radial.max()),
        "root_diameter_mm": float(2 * radial.min()),
        "bore_diameter_mm": float(np.linalg.norm(bore, axis=1).max() * 2),
        "thickness_mm": float(mesh.extents[1] * 1000),
        "tooth_peaks": int(np.count_nonzero(above & ~np.roll(above, 1))),
    }


def inspect(name, path, nominal=None):
    pieces, whole = import_model(path)
    solid = [piece.is_watertight and piece.is_winding_consistent and piece.volume > 0 for piece in pieces]
    return {
        "glb_bytes": path.stat().st_size,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "geometry_nodes": len(pieces),
        "triangles": len(whole.faces),
        "watertight_mesh_nodes": int(sum(solid)),
        "connected_mesh_shells": whole.body_count,
        "edge_incidence": dict(Counter(int(value) for value in np.bincount(whole.edges_unique_inverse))),
        "dimensional_checks": dimensional_checks(name, whole, nominal),
    }


def run_command(monitor, command, log):
    environment = {
        **os.environ,
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
    }
    output = subprocess.check_output([str(monitor), str(log), *command], cwd=ROOT, env=environment)
    return {**json.loads(output), "log": str(log.relative_to(ROOT))}


def model_command(engine, name, script, output, sculta, blender, variant=None):
    if engine == "sculta":
        return [sculta, "eval", "--scene", "--out", str(output), str(script)]
    command = [blender, "--background", "--factory-startup", "--threads", "1", "--python-exit-code", "1",
               "--python", str(HERE / "blender_baseline.py"), "--", name, str(output)]
    return command + (["--variant", str(variant)] if variant else [])


def summarize(runs):
    successes = [record for record in runs if record["returncode"] == 0 and "inspection" in record]
    summary = {"successes": len(successes), "failures": len(runs) - len(successes)}
    if successes:
        summary.update({
            "median_wall_ms": statistics.median(record["wall_ms"] for record in successes),
            "median_peak_rss_kib": statistics.median(record["peak_rss_kib"] for record in successes),
            "median_cpu_ms": statistics.median(record["cpu_ms"] for record in successes),
            "consistent_file_hash": len({record["inspection"]["sha256"] for record in successes}) == 1,
            "inspection": successes[-1]["inspection"],
        })
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sculta", default="forma")
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--model", choices=MODELS, action="append")
    parser.add_argument("--arch-source", default=MODELS["arch"])
    parser.add_argument("--gear-source", default=MODELS["gear"])
    parser.add_argument("--scaffold-source", default=MODELS["scaffold"])
    parser.add_argument("--cc", default="cc")
    names = parser.parse_args()
    selected = names.model or list(MODELS)
    paths = {key: Path(getattr(names, f"{key}_source")) for key in selected}

    data = HERE / "results"
    data.mkdir(parents=True, exist_ok=True)
    public = ROOT / "public" / "assets" / "compare"
    public.mkdir(parents=True, exist_ok=True)
    work = tempfile.TemporaryDirectory(prefix="sculta-comparison-")
    monitor = Path(work.name) / "process_metrics"
    subprocess.run([names.cc, "-O2", "-Wall", "-Wextra", str(HERE / "process_metrics.c"), "-o", str(monitor)], check=True)
    cpu_info = Path("/proc/cpuinfo").read_text().splitlines()
    cpu_model = next((line.split(":", 1)[1].strip() for line in cpu_info if line.startswith("model name")), "unknown")
    report = {
        "system": platform.platform(),
        "cpu": cpu_model,
        "machine_logical_cores": os.cpu_count(),
        "blender": subprocess.check_output([names.blender, "--version"], text=True).splitlines()[0],
        "sculta": subprocess.check_output([names.sculta, "--version"], text=True).strip(),
        "repeat_count": names.repeats,
        "validator": {"trimesh": trimesh.__version__, "numpy": np.__version__},
        "method": "Both subprocesses run sequentially, interleaved with the same output path per engine and freshly spawned for each sample. Wall time includes startup and GLB export. Peak RSS is per subprocess.",
        "objects": {},
    }

    for name, script in paths.items():
        if not script.is_file():
            parser.error(f"Source unavailable: {script}")
        entries = {"sculta": [], "blender": []}
        for i in range(names.repeats):
            order = ("sculta", "blender") if not i % 2 else ("blender", "sculta")
            for engine in order:
                output = public / f"{name}-{engine}.glb"
                output.unlink(missing_ok=True)
                log = data / f"{name}-{engine}-{i + 1}.log"
                command = model_command(engine, name, script, output, names.sculta, names.blender)
                measurement = run_command(monitor, command, log)
                if measurement["returncode"] == 0:
                    try:
                        measurement["inspection"] = inspect(name, output)
                    except Exception as error:
                        measurement["inspection_error"] = str(error)
                entries[engine].append(measurement)
        report["objects"][name] = {
            "sculta_source": str(script),
            "sculta_source_sha256": hashlib.sha256(script.read_bytes()).hexdigest(),
            "runs": entries,
            "summary": {engine: summarize(runs) for engine, runs in entries.items()},
        }

    variants = {
        "gear": ("gear(20,", "gear(24,", 24, "20 to 24 teeth at the same module"),
        "scaffold": ("cyl(1,16", "cyl(1.4,16", 2.8, "2.0 to 2.8 mm pore diameter"),
    }
    report["parameter_edits"] = {}
    for name, (before, after, variant, label) in variants.items():
        if name not in paths:
            continue
        source = paths[name].read_text()
        if source.count(before) != 1:
            raise ValueError(f"Expected one matching editable parameter for {name}")
        script = data / f"{name}-variant.sculta"
        script.write_text(source.replace(before, after))
        edited = {}
        for engine in ("sculta", "blender"):
            output = data / f"{name}-{engine}-variant.glb"
            output.unlink(missing_ok=True)
            log = data / f"{name}-{engine}-variant.log"
            command = model_command(engine, name, script, output, names.sculta, names.blender, variant)
            measurement = run_command(monitor, command, log)
            if measurement["returncode"] == 0:
                try:
                    measurement["inspection"] = inspect(name, output, nominal=variant)
                except Exception as error:
                    measurement["inspection_error"] = str(error)
            edited[engine] = measurement
        report["parameter_edits"][name] = {"change": label, "runs": edited}

    (data / "measurements.json").write_text(json.dumps(report, indent=2) + "\n")
    work.cleanup()
    print(json.dumps({name: record["summary"] for name, record in report["objects"].items()}, indent=2))


if __name__ == "__main__":
    main()
