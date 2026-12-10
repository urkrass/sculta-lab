#!/usr/bin/env python3
"""Run deterministic Sculta geometry and MCP recovery cases on Linux."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import select
import shlex
import signal
import subprocess
import tempfile
import time

def drill_pattern(spacing, radius):
    points = ", ".join(
        f"({-9 + spacing * (i % 24):.4f},{-5 + spacing * (i // 24):.4f},0)"
        for i in range(240)
    )
    return f"plate = box(20,20,2) | cut(cyl({radius},3,segs=8),at=[{points}])\nsection(plate,0)\n"


CASES = {
    "bores_240": drill_pattern(0.8, 0.12),
    "intersecting_bores_240": drill_pattern(0.31, 0.19),
    **{
        f"wall_{label}": f'units("mm")\nvessel = box(100,100,100) | shell({thickness},open_top=true)\nsection(vessel,0)\n'
        for label, thickness in (
            ("100um", "0.1"), ("1um", "0.001"), ("100nm", "0.0001"), ("100pm", "0.0000001")
        )
    },
    "dense_irregular": """stone = sphere(5,segs=64) | subsurf(levels=2)
  | deform("lattice",corners=[(-5.2,-5.7,-4.0),(5.6,-5.4,-4.8),(-4.5,6.3,-6.1),(5.1,4.1,-4.1),(-5.3,-3.5,4.7),(5.7,-4.6,6.2),(-3.8,3.6,5.6),(5.6,5.2,3.1)])
  | deform("twist",axis=z,angle=145)
""",
    "curved_sweep_100": """profile = [(0.21*cos(2*pi*i/20),0.13*sin(2*pi*i/20)) for i in range(20)]
rail = [(2.2*cos(0.20*i),2.7*sin(0.20*i),0.09*i+0.27*sin(0.51*i)) for i in range(100)]
spring = sweep(profile,rail,scale_end=0.45,twist=160)
""",
    "curved_sweep_foldback": """profile = [(0.6*cos(2*pi*i/16),0.6*sin(2*pi*i/16)) for i in range(16)]
overlap = sweep(profile,[(0,0,0),(4,0,0),(4,0.7,0),(0,0.7,0)])
""",
    "assembly_320": "\n".join(
        f'part_{i:03d} = box(0.8,0.8,0.8,at=({i % 20},{i // 20},0)) | group("grid/row_{i // 20:02d}")'
        for i in range(320)
    ) + "\n",
    "sequential_edits_120": "block = box(2,2,2)\n" + "block = block | move(0.01,0,0)\n" * 120,
    "head_modulo_syntax": "position = 25%24\npart = box(position,2,2)\n",
    "head_floor_syntax": "position = floor(2.5)\npart = box(position,2,2)\n",
    "head_sphere_rings": "mesh = sphere(5,segs=64,rings=32)\n",
    "empty_strict_cut": "part = box(2,2,2) | cut(box(4,4,4))\n",
    "touching_union": "part = box(2,2,2) | add(box(2,2,2,at=(2,2,0)))\n",
    "healed_union": "part = box(2,2,2) | add(box(2,2,2,at=(1.99,1.99,0)))\n",
}


def process(command, cwd, timeout, stem, measure):
    """A small launcher avoids inheriting the Python harness's peak RSS."""
    started = time.perf_counter()
    metrics_path = cwd / f"{stem}.metrics.json"
    metrics_path.unlink(missing_ok=True)
    timed_out = False
    with (cwd / f"{stem}.stdout").open("wb") as stdout, (cwd / f"{stem}.stderr").open("wb") as stderr:
        child = subprocess.Popen(
            [measure, str(metrics_path), *command], cwd=cwd, stdout=stdout, stderr=stderr, start_new_session=True
        )
        try:
            child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()
    metrics = json.loads(metrics_path.read_text()) if metrics_path.exists() else {
        "wall_ms": round((time.perf_counter() - started) * 1000, 2),
        "peak_rss_kib": None,
    }
    return {"return_code": child.returncode, "timeout": timed_out, **metrics}


def inspect_obj(path):
    vertices, edges = [], Counter()
    faces = objects = degenerate = 0
    for line in path.read_text().splitlines():
        words = line.split()
        if not words:
            continue
        if words[0] == "o":
            objects += 1
        elif words[0] == "v":
            vertices.append(tuple(map(float, words[1:4])))
        elif words[0] == "f":
            indexes = tuple(int(word.split("/")[0]) for word in words[1:])
            faces += 1
            edges.update(tuple(sorted((a, b))) for a, b in zip(indexes, indexes[1:] + indexes[:1]))
            if len(indexes) == 3:
                a, b, c = (vertices[index - 1] for index in indexes)
                u = [q - p for p, q in zip(a, b)]
                v = [q - p for p, q in zip(a, c)]
                cross = [u[(j + 1) % 3] * v[(j + 2) % 3] - u[(j + 2) % 3] * v[(j + 1) % 3] for j in range(3)]
                degenerate += cross == [0.0, 0.0, 0.0]
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
        "objects": objects,
        "vertices": len(vertices),
        "faces": faces,
        "nonfinite_vertices": sum(not all(map(math.isfinite, point)) for point in vertices),
        "zero_area_triangles": degenerate,
        "single_incidence_edges": sum(count == 1 for count in edges.values()),
        "overused_edges": sum(count > 2 for count in edges.values()),
    }


def run_cases(command, output, timeout, label, measure):
    data = {}
    for name, code in CASES.items():
        folder = output / label / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "input.sculta").write_text(code)
        obj = folder / "result.obj"
        obj.unlink(missing_ok=True)
        data[name] = result = process(
            [*command, "eval", "--strict", "--json", "--scene", "--out", "result.obj", "input.sculta"],
            folder, timeout, "eval", measure
        )
        try:
            details = json.loads((folder / "eval.stdout").read_text())
        except (ValueError, UnicodeError):
            details = {}
        if "parts" in details:
            parts = details["parts"]
            result["engine_ms"] = details.get("elapsed_ms")
            result["parts"] = len(parts)
            result["engine_triangles"] = sum(obj["tris"] for obj in parts.values())
            result["engine_nonmanifold_edges"] = sum(obj["non_manifold_edges"] for obj in parts.values())
            result["engine_closed_parts"] = sum(obj["watertight"] for obj in parts.values())
            if len(parts) == 1:
                result["engine_single_part"] = next(iter(parts.values()))
            if name.startswith("wall_") and len(parts) == 1:
                thickness = float(code.split("shell(")[1].split(",")[0])
                expected_volume = 100 ** 3 - (100 - 2 * thickness) ** 2 * (100 - thickness)
                result["analytic_volume_mm3"] = expected_volume
                result["volume_relative_error"] = abs(next(iter(parts.values()))["volume"] - expected_volume) / expected_volume
            result["warnings"] = details.get("warnings")
            result["queries"] = [line for line in details.get("text", "").splitlines() if line.startswith("query:")]
        if obj.exists():
            result["obj"] = inspect_obj(obj)
        print(label, name, result["return_code"], result["wall_ms"], flush=True)
    return data


def mcp_recovery(command, output, timeout, label):
    path = output / label / "recovery"
    path.mkdir(parents=True, exist_ok=True)
    elapsed = []
    record = []
    with (path / "mcp.stderr").open("wb") as stderr, subprocess.Popen(
        command, cwd=path, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, start_new_session=True,
        text=True, bufsize=1
    ) as child:
        def rpc(method, params=None, notification=False):
            request = {"jsonrpc": "2.0", "method": method}
            if not notification:
                request["id"] = len(record)
            if params is not None:
                request["params"] = params
            start = time.perf_counter()
            child.stdin.write(json.dumps(request) + "\n")
            child.stdin.flush()
            reply = None
            if not notification:
                if not select.select([child.stdout], [], [], timeout)[0]:
                    raise TimeoutError(method)
                line = child.stdout.readline()
                if not line:
                    raise RuntimeError(f"MCP connection closed for {command[0]}")
                reply = json.loads(line)
                if reply.get("id") != request["id"]:
                    raise ValueError(f"Unexpected MCP response ID for {method}")
            elapsed_ms = (time.perf_counter() - start) * 1000
            record.append({"request": request, "response": reply, "elapsed_ms": round(elapsed_ms, 3)})
            return reply

        def tool(name, **arguments):
            return rpc("tools/call", {"name": name, "arguments": arguments}).get("result", {})

        def export_digest(name):
            output_path = path / name
            output_path.unlink(missing_ok=True)
            message = tool("export", path=name, scene=True)
            return hashlib.sha256(output_path.read_bytes()).hexdigest() if output_path.exists() else message

        try:
            rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "sculta-lab", "version": "1"}})
            rpc("notifications/initialized", notification=True)
            tool("eval", code="block = box(2,2,2)", strict=True)
            tool("tx", action="checkpoint", tag="baseline")
            baseline = export_digest("baseline.glb")
            errors = []
            for index in range(120):
                reply = tool("eval", code="block = block | move(0.01,0,0)", strict=True)
                if reply.get("isError"):
                    errors.append(index)
                elapsed.append(record[-1]["elapsed_ms"])
            updated = export_digest("after_120.glb")
            old = tool("inspect", part="block")
            bad_script = tool("eval", code="block = block | move(4,0,0)\npart = nonexistent_primitive()", strict=True)
            after_bad = export_digest("after_parse_error.glb")
            bad_geometry = tool("eval", code=CASES["empty_strict_cut"], strict=True)
            after_geom = export_digest("after_strict_failure.glb")
            tool("tx", action="rollback", tag="baseline")
            rolled_back = export_digest("rolled_back.glb")
            tool("eval", code="block = block | move(0.05,0,0)", strict=True)
            healed = export_digest("recovered.glb")
            return {
                "successful_updates": 120 - len(errors),
                "edit_median_ms": sorted(elapsed)[60],
                "edit_p95_ms": sorted(elapsed)[113],
                "moved": isinstance(updated, str) and updated != baseline,
                "script_error_signaled": bad_script.get("isError"),
                "script_failure_preserved_glb": isinstance(updated, str) and updated == after_bad,
                "strict_error_signaled": bad_geometry.get("isError"),
                "strict_failure_preserved_glb": isinstance(updated, str) and updated == after_geom,
                "checkpoint_restored_identical_glb": isinstance(baseline, str) and baseline == rolled_back,
                "subsequent_edit_produced_new_glb": isinstance(healed, str) and healed not in (baseline, updated),
                "end_state_before_failures": old,
                "script_error": bad_script,
                "strict_error": bad_geometry,
            }
        finally:
            (path / "transcript.jsonl").write_text("".join(json.dumps(item) + "\n" for item in record))
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native", help="native CLI command")
    parser.add_argument("--wasm", help="WASM CLI command")
    parser.add_argument("--mcp", help="WASM MCP command")
    parser.add_argument("--native-mcp", help="native MCP command")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--timeout", type=float, default=20)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    results = {}
    with tempfile.TemporaryDirectory(prefix="sculta-measure-") as temporary:
        measure = str(Path(temporary) / "measure")
        subprocess.run(["cc", "-O2", str(Path(__file__).with_name("measure.c")), "-o", measure], check=True)
        for label, command in (("native", args.native), ("wasm", args.wasm)):
            if command:
                results[label] = run_cases(shlex.split(command), output, args.timeout, label, measure)
    for label, command in (("mcp_wasm", args.mcp), ("mcp_native", args.native_mcp)):
        if command:
            try:
                results[label] = mcp_recovery(shlex.split(command), output, args.timeout, label)
            except (TimeoutError, ValueError, RuntimeError, OSError) as error:
                results[label] = {"harness_error": str(error)}

    (output / "summary.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
