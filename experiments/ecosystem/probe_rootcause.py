#!/usr/bin/env python3
"""Check whether public Rootcause execution is available."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess


def request(url, payload=None):
    command = ["curl", "--silent", "--show-error", "--max-time", "20", "--write-out", "\n%{http_code}", url]
    if payload is not None:
        command.extend([
            "--header", "Content-Type: application/json",
            "--header", "Accept: application/json, text/event-stream",
            "--data", json.dumps(payload),
        ])
    process = subprocess.run(command, capture_output=True, text=True, timeout=25)
    body, _, status = process.stdout.rpartition("\n")
    return body, int(status) if status.isdecimal() else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", type=Path, required=True)
    args = parser.parse_args()
    manifest, manifest_status = request("https://wrong.systems/stack.json")
    engine = next(item for item in json.loads(manifest)["engines"] if item["slug"] == "rootcause")
    _, git_status = request("https://api.github.com/repos/wrong-nebula/rootcause")
    docs, docs_status = request("https://wrong.systems/rootcause.md")
    request_body = {"jsonrpc": "2.0", "method": "tools/list", "params": {}, "id": 1}
    tools, tools_status = request("https://wrong.systems/mcp", request_body)
    names = [tool["name"] for tool in json.loads(tools).get("result", {}).get("tools", [])]
    result = {
        "native_binary": shutil.which("rootcause"),
        "manifest_http": manifest_status,
        "docs_http": docs_status,
        "docs_describe_private_repository": "private repository" in docs.lower(),
        "public_github_repository_http": git_status,
        "remote_mcp_tools_http": tools_status,
        "remote_mcp_tool_names": names,
        "version": engine["version"],
        "advertised_license": engine["license"],
        "advertised_source_url": engine["github_url"],
        "public_wasm_url": engine["wasm_url"],
        "public_package_name": engine["package_name"],
    }
    args.result.parent.mkdir(parents=True, exist_ok=True)
    args.result.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
