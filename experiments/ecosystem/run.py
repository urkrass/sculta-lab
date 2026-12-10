#!/usr/bin/env python3
"""Generate and inspect the azimuth instrument through four pinned engines."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time


def stage(name, command, output, expected=0):
    started = time.perf_counter()
    with (output / f"{name}.stdout").open("wb") as stdout, (output / f"{name}.stderr").open("wb") as stderr:
        result = subprocess.run(command, cwd=output, stdout=stdout, stderr=stderr, timeout=90)
    if result.returncode != expected:
        reason = (output / f"{name}.stderr").read_text()[:1800]
        raise RuntimeError(f"{name} returned {result.returncode}; expected {expected}. {reason}")
    return {"return_code": result.returncode, "wall_ms": round((time.perf_counter() - started) * 1000, 2)}


def make_jolt(tracks, frame, pose_code, world=False, lit=False):
    environment = 'import("observatory.glb",as="environment")\n' if world else ""
    framing = "0.77" if world else "0.70"
    camera = f"camera(fov=36) | frame(fill={framing},az=40,el=33)"
    lights = 'env("studio_3point",ev=0.55,rot=-27)'
    if lit:
        eye, target = ((2.55, -2.80, 2.25), (0, 0, 0.04)) if world else ((1.15, -1.32, 1.06), (0, 0, 0.13))
        camera = f"camera(fov=39,pos={eye},target={target})"
        lights = (
            'env("studio_3point",ev=0.16,rot=-27,bg_ev=-2.8)'
            ' + area_light("warm_key",size=(1.7,1.3),ev=5.1,temp=4350) | aim(az=45,el=52,dist=2.9)'
            ' + area_light("cool_rim",size=(1.3,1.5),ev=3.9,temp=8200) | aim(az=-120,el=38,dist=3.3)'
        )
    # Jolteon skips UCX nodes on import, while the GLB retains them for the viewer/physics engine.
    pose = pose_code(tracks, {name: [] for name in tracks}, frame)
    return (
        f'{environment}import("orrery.glb",as="assembly")\n{camera}\n{lights}\n'
        + pose + '\nrender(engine="fast",res=(800,680),tone="agx")\n'
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sculta", required=True, type=Path)
    parser.add_argument("--upstream", required=True, type=Path, help="Sculta checkout pinned to release v0.4.6")
    parser.add_argument("--hullyeah", required=True, type=Path)
    parser.add_argument("--bonedry", required=True, type=Path)
    parser.add_argument("--jolteon", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--publish", type=Path, help="copy tested exhibition assets to this directory")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(args.upstream.resolve() / "examples/rigid-stack"))
    from rigid_glb import bind_clip, pose_code, read_glb
    from stack import validate_animated_asset

    sculta, hull, bones, render = (str(p.resolve()) for p in (args.sculta, args.hullyeah, args.bonedry, args.jolteon))
    stats = {}
    stats["sculta"] = stage("sculta", [
        sculta, "eval", "--scene", "--strict", "--json", "--out", "cad.glb",
        "--render", "sculta-preview.png", "--view", "iso", "--size", "640", str(here / "orrery.sculta")
    ], out)
    stats["sculta_environment"] = stage("environment", [
        sculta, "eval", "--scene", "--strict", "--json", "--out", "observatory.glb", str(here / "observatory.sculta")
    ], out)

    stats["hullyeah"] = stage("hullyeah", [
        hull, "eval", "--strict", "--json", "--out", "visual.glb", "--render", "conditioning.png",
        str(here / "condition.hull")
    ], out)

    for name, source, result, code in (
        ("bonedry_strict_failure", "strict-failure.bd", "strict-failure.glb", 2),
        ("bonedry_recovery", "motion.bd", "motion.glb", 0),
    ):
        script = f'assembly = load("visual.glb")\n{(here / source).read_text()}'
        (out / source).write_text(script)
        stats[name] = stage(name, [bones, "eval", "--strict", "--deny-warnings", "--json", "--out", result, source], out, code)

    started = time.perf_counter()
    tracks, children, times = bind_clip(out / "visual.glb", out / "motion.glb", out / "orrery.glb")
    validate_animated_asset(out / "cad.glb", out / "orrery.glb")
    stats["rigid_adapter"] = {
        "wall_ms": round((time.perf_counter() - started) * 1000, 2),
        "links": len(tracks),
        "samples_per_track": len(times),
        "duration_s": times[-1],
        "hulls": children,
        "approximate_orb_endpoint_delta_m": max(abs(a - b) for a, b in zip(tracks["orb"]["translation"][0], tracks["orb"]["translation"][-1])),
    }
    assert tracks["rotor_pointer"]["rotation"][0] != tracks["rotor_pointer"]["rotation"][24]
    assert tracks["base"]["rotation"][0] == tracks["base"]["rotation"][24]
    assert all(len(hulls) >= 1 for hulls in children.values())
    visual_doc, visual_bytes = read_glb(out / "visual.glb")
    animated_doc, animated_bytes = read_glb(out / "orrery.glb")
    assert animated_bytes.startswith(visual_bytes)
    assert visual_doc["images"] == animated_doc["images"]
    stats["rigid_adapter"]["preserved_embedded_images"] = len(animated_doc["images"])
    stats["rigid_adapter"]["animation_channels"] = len(animated_doc["animations"][0]["channels"])

    for label, frame, world, lit in (
        ("pose-rest", 0, False, False),
        ("pose-24", 24, False, False),
        ("observatory", 24, True, False),
        ("pose-lit", 24, False, True),
        ("observatory-lit", 24, True, True),
    ):
        (out / f"{label}.jolt").write_text(make_jolt(tracks, frame, pose_code, world, lit))
        stats[label] = stage(label, [render, "eval", f"{label}.jolt", "--backend", "cpu", "--out", f"{label}.png"], out)
        png = (out / f"{label}.png").read_bytes()
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack_from(">II", png, 16) == (800, 680)
        stats[label]["sha256"] = hashlib.sha256(png).hexdigest()
    assert stats["pose-rest"]["sha256"] != stats["pose-24"]["sha256"]

    stats["rootcause_binary"] = shutil.which("rootcause")
    (out / "summary.json").write_text(json.dumps(stats, indent=2) + "\n")
    if args.publish:
        args.publish.mkdir(parents=True, exist_ok=True)
        for filename in ("orrery.glb", "observatory.glb", "pose-rest.png", "pose-24.png", "observatory.png", "conditioning.png", "pose-lit.png", "observatory-lit.png"):
            shutil.copyfile(out / filename, args.publish / filename)


if __name__ == "__main__":
    main()
