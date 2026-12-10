#!/usr/bin/env python3
"""Sample relative screw rotation and matched axial travel, using Forma contact queries."""
import argparse
import json
import re
import shutil
import subprocess
import time
from pathlib import Path


def audit(engine, master, angle_step):
    source = master.read_text()
    fastener = source[source.index('_bolt_x = '):]
    begin = fastener.index("bolt = _male")
    end = fastener.index("\n", begin)
    rows = []
    for angle in range(0, 361, angle_step):
        travel = angle / 360
        line = (
            f"bolt = _male | add(_head) | rot(0,0,{angle}) "
            f"| move(_bolt_x,_bolt_y,0.15+{travel})"
        )
        text = 'units("mm")\n' + fastener[:begin] + line + fastener[end:] + "\nclearance(bolt, nut)\n"
        start = time.perf_counter()
        run = subprocess.run([engine, "eval", "--strict", "--json"], input=text,
                             capture_output=True, text=True, timeout=20)
        result = json.loads(run.stdout)
        observation = next((q for q in result.get("text", "").splitlines()
                            if "query: clearance(bolt, nut)" in q), "")
        match = re.search(r"(CLEAR|TOUCH|OVERLAP)\s+min_dist=([-0-9.]+)", observation)
        rows.append({
            "angle_deg": angle,
            "axial_shift_mm": travel,
            "elapsed_ms": round((time.perf_counter() - start) * 1000, 4),
            "return_code": run.returncode,
            "relation": match.group(1) if match else None,
            "clearance_mm": float(match.group(2)) if match else None,
            "observation": observation or result.get("error"),
        })
    return {
        "pitch_mm": 1.0,
        "samples": len(rows),
        "clear_samples": sum(row["relation"] == "CLEAR" for row in rows),
        "minimum_clearance_mm": min((row["clearance_mm"] for row in rows
                                     if row["clearance_mm"] is not None), default=None),
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forma", default=shutil.which("forma") or "forma")
    parser.add_argument("--angle-step", type=int, default=15)
    parser.add_argument("source", type=Path, default=Path(__file__).with_name("gearbox.sculta"), nargs="?")
    args = parser.parse_args()
    if args.angle_step <= 0 or 360 % args.angle_step:
        parser.error("--angle-step must divide 360")
    report = audit(args.forma, args.source, args.angle_step)
    print(json.dumps(report, indent=2))
