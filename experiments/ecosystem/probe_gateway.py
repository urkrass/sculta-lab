#!/usr/bin/env python3
"""Test the native companion gateway against the lab's own generated instrument."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--sessions", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    here = Path(__file__).parent
    gateway = args.upstream.resolve() / "examples/goal-planner/gateway.py"
    requests = [
        {"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "sculta-lab", "version": "1"}
        }},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
    ]

    def add_call(arguments):
        requests.append({"jsonrpc": "2.0", "id": len(requests), "method": "tools/call", "params": {
            "name": "achieve", "arguments": arguments
        }})

    add_call({
        "goals": ["preview"],
        "geometry": (here / "orrery.sculta").read_text(),
        "motion": (here / "motion.bd").read_text(),
        "frames": [0, 24],
        "preferred_condition": "| weld(preserve_parts=true)",
    })
    add_call({"catalog": "rootcause"})
    add_call({"goals": ["preview"], "revision": 1, "azimuth": -27})

    process = subprocess.run(
        [sys.executable, str(gateway), "--output", str(args.sessions.resolve())],
        capture_output=True, text=True, timeout=90, input="".join(json.dumps(req) + "\n" for req in requests),
    )
    responses = [json.loads(line) for line in process.stdout.splitlines()]
    for record in responses:
        for block in record.get("result", {}).get("content", []):
            if block["type"] != "text":
                continue
            try:
                body = json.loads(block["text"])
            except ValueError:
                continue
            if "directory" in body:
                body["directory"] = Path(body["directory"]).name
            block["text"] = body
    args.result.parent.mkdir(parents=True, exist_ok=True)
    stderr = process.stderr.replace(str(args.upstream.resolve()), "<Sculta checkout>")
    result = {"requests": requests, "responses": responses, "return_code": process.returncode, "stderr": stderr}
    args.result.write_text(json.dumps(result, indent=2) + "\n")
    if len(responses) != 4 or process.returncode:
        raise RuntimeError("incomplete goal-planner transcript")
    built, rootcause, revised = (entry["result"] for entry in responses[1:])
    if built.get("isError") or revised.get("isError"):
        raise RuntimeError(f"preview or revision failed; inspect {args.result}")
    original = built["content"][0]["text"]
    updated = revised["content"][0]["text"]
    assert original["revision"] == 1 and updated["revision"] == 2
    assert original["files"]["animated"] == updated["files"]["animated"]
    assert updated["ran"] == ["preview", "preview"]
    print(f"Gateway rendered two previews, recovered from incomplete conditioning, and reused the clip at revision {updated['revision']}.")
    if rootcause.get("isError"):
        print(rootcause["content"][0]["text"])


if __name__ == "__main__":
    main()
