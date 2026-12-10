#!/usr/bin/env python3
"""Exercise one fixture through the native, WASM, MCP and embedding interfaces."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "research" / "interface"
FIXTURE = EVIDENCE / "fixture.forma"
ORIGINAL_CAP_BOUNDS = "bbox=[-7.00,-7.00,4.00]..[7.00,7.00,10.00]"


def capture(command, directory, name, *, stdio=None, expected=0):
    run = subprocess.run(
        [str(value) for value in command], cwd=directory, text=True,
        input=stdio, capture_output=True, timeout=180, check=False,
    )
    (directory / (name + ".stdout")).write_text(run.stdout)
    (directory / (name + ".stderr")).write_text(run.stderr)
    if run.returncode != expected:
        raise RuntimeError(f"{name}: expected exit {expected}, got {run.returncode}: {run.stderr}")
    return run.stdout


def fingerprint(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def glb_chunks(path):
    data = path.read_bytes()
    assert data[:4] == b"glTF"
    assert int.from_bytes(data[8:12], "little") == len(data)
    json_size = int.from_bytes(data[12:16], "little")
    return json.loads(data[20:20 + json_size]), data[20 + json_size:]


def check_glb(path):
    manifest, _ = glb_chunks(path)
    assert {"base", "cap", "assembly"} <= {node["name"] for node in manifest["nodes"]}
    assert len(manifest["materials"]) == 2
    assert all("TEXCOORD_0" in mesh["primitives"][0]["attributes"] for mesh in manifest["meshes"])


def cli(binary, directory):
    directory.mkdir(exist_ok=True)
    version = capture([binary, "version"], directory, "version").strip()
    capture([binary, "spec"], directory, "language-spec")
    capture([binary, "spec", "--gbnf"], directory, "grammar")
    capture([binary, "spec", "--topic", "scene"], directory, "scene-spec")
    result = capture([
        binary, "eval", "--strict", "--scene", "--json", "--out", "fixture.glb",
        "--render", "fixture.png", "--draw", "fixture.svg", "--size", "256", FIXTURE,
    ], directory, "eval")
    parts = json.loads(result)["parts"]
    assert {key: part["genus"] for key, part in parts.items()} == {"base": 2, "cap": 1}
    assert all(part["watertight"] and part["non_manifold_edges"] == 0 for part in parts.values())
    capture([binary, "lint", "--json", FIXTURE], directory, "lint")
    capture([binary, "eval", "--strict", "--scene", "--out", "fixture.step", FIXTURE], directory, "step")
    capture([binary, "eval", "--strict", "-"], directory, "invalid", expected=1,
            stdio="staged = box(1,1,1)\ninvalid = missing()\n")
    capture([binary, "eval", "--strict", "-"], directory, "empty-cut", expected=3,
            stdio="zero = box(1,1,1) | cut(box(2,2,2))\n")
    check_glb(directory / "fixture.glb")
    assert (directory / "fixture.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert "<svg" in (directory / "fixture.svg").read_text()
    assert (directory / "fixture.step").read_text().startswith("ISO-10303-21;")
    return {
        "version": version,
        "parts": {key: {name: part[name] for name in ("tris", "genus", "volume", "size")}
                  for key, part in parts.items()},
        "files": {path.suffix[1:]: fingerprint(path) for path in directory.glob("fixture.*")},
    }


def mcp(binary, directory):
    directory.mkdir(exist_ok=True)

    def request(identifier, method, params):
        return {"jsonrpc": "2.0", "id": identifier, "method": method, "params": params}

    def call(identifier, name, **arguments):
        return request(identifier, "tools/call", {"name": name, "arguments": arguments})

    session = [
        request(1, "initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                               "clientInfo": {"name": "sculta-lab", "version": "0.1.0"}}),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        request(2, "tools/list", {}),
        call(3, "eval", code=FIXTURE.read_text(), strict=True, scene=True,
             out=["fused.glb", "fused.png"], view="iso", size=128),
        call(4, "tx", action="checkpoint", tag="datum"),
        call(5, "eval", code="cap = cap | move(0,0,6)", strict=True),
        call(6, "tx", action="rollback", tag="datum"),
        call(7, "eval", code="cap = cap | move(0,0,8)\ninvalid = missing()", strict=True),
        call(8, "eval", code="cap = cap | move(0,0,9)\nzero = box(1,1,1) | cut(box(2,2,2))", strict=True),
        call(9, "inspect", part="cap"),
        call(10, "inspect", lint=True),
        call(11, "export", paths=["roundtrip.glb", "roundtrip.step"], scene=True),
    ]
    requests = "".join(json.dumps(item) + "\n" for item in session)
    (directory / "requests.jsonl").write_text(requests)
    responses = capture([binary], directory, "responses", stdio=requests)
    by_id = {item["id"]: item["result"] for item in map(json.loads, responses.splitlines())}
    tools = [tool["name"] for tool in by_id[2]["tools"]]
    assert set(tools) == {"eval", "inspect", "tx", "export"}

    def content(identifier):
        return by_id[identifier]["content"][0]["text"]

    assert not any(by_id[identifier]["isError"] for identifier in (3, 4, 5, 6, 9, 10, 11))
    assert by_id[7]["isError"] and "line 2" in content(7)
    assert by_id[8]["isError"] and "invariant violation" in content(8)
    assert "bbox=[-7.00,-7.00,10.00]..[7.00,7.00,16.00]" in content(5)
    assert ORIGINAL_CAP_BOUNDS in content(6) and ORIGINAL_CAP_BOUNDS in content(9)
    check_glb(directory / "fused.glb")
    assert fingerprint(directory / "fused.glb") == fingerprint(directory / "roundtrip.glb")
    assert fingerprint(directory / "fused.png")["bytes"] > 0
    assert (directory / "roundtrip.step").read_text().startswith("ISO-10303-21;")

    return {
        "server": by_id[1]["serverInfo"], "protocol": by_id[1]["protocolVersion"], "tools": tools,
        "checkpoint_parse_error_and_strict_failure_rollback": "byte-identical GLB before and after",
        "part_inspection": content(9), "fused_export": fingerprint(directory / "fused.glb"),
        "step": fingerprint(directory / "roundtrip.step"),
    }


def rust_embed(source, directory):
    directory.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sculta-lab-native-") as working:
        project = Path(working)
        (project / "src").mkdir()
        (project / "src" / "main.rs").write_text((EVIDENCE / "native_embed.rs").read_text())
        manifest = """[package]
name = "sculta-lab-native-smoke"
version = "0.1.0"
edition = "2021"
publish = false

[dependencies]
forma-core = {path = CORE_PATH}
forma-lang = {path = LANG_PATH}
"""
        manifest = manifest.replace("CORE_PATH", json.dumps(str(source / "crates/forma-core")))
        manifest = manifest.replace("LANG_PATH", json.dumps(str(source / "crates/forma-lang")))
        (project / "Cargo.toml").write_text(manifest)
        result = capture([
            "cargo", "run", "--quiet", "--release", "--manifest-path", project / "Cargo.toml",
            "--", FIXTURE, directory / "fixture.glb",
        ], directory, "embed")
    check_glb(directory / "fixture.glb")
    return {"observation": result.strip(), "glb": fingerprint(directory / "fixture.glb")}


def compare_export_payloads(output):
    native, wasm = output / "native-cli", output / "wasm-cli"
    native_json, native_binary = glb_chunks(native / "fixture.glb")
    wasm_json, wasm_binary = glb_chunks(wasm / "fixture.glb")
    del native_json["asset"]
    del wasm_json["asset"]
    comparison = {
        "glb_binary_chunk_equal": native_binary == wasm_binary,
        "glb_manifest_equal_without_exporter_metadata": native_json == wasm_json,
    }
    for extension in ("step", "svg"):
        native_text = (native / f"fixture.{extension}").read_text()
        native_text = re.sub(r"\bforma(?=\b|_)", "sculta", native_text)
        native_text = native_text.replace("Forma Pure-Rust", "Sculta Pure-Rust")
        native_text = native_text.replace("FORMA v0.4.6 CAD", "SCULTA v0.4.6 CAD")
        comparison[f"{extension}_equal_after_brand_normalization"] = native_text == (
            wasm / f"fixture.{extension}"
        ).read_text()
    return comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain", type=Path, default=ROOT.parent / "sculta-toolchain")
    parser.add_argument("--upstream", type=Path, default=ROOT.parent / "sculta-upstream")
    parser.add_argument("--native-mcp", type=Path)
    parser.add_argument("--output", type=Path, default=EVIDENCE / "run")
    parser.add_argument("--rust-embed", action="store_true")
    args = parser.parse_args()
    toolchain, upstream, output = map(Path.resolve, (args.toolchain, args.upstream, args.output))
    output.mkdir(exist_ok=True, parents=True)
    native = toolchain / "forma"
    native_mcp = (args.native_mcp or toolchain / "forma-mcp").resolve()
    assert subprocess.check_output(["git", "-C", upstream, "rev-parse", "HEAD"], text=True).strip() == \
        "48d3a9879a6b3662c47b7647edee0e91d1ef3d6c"

    summary = {
        "native_cli": cli(native, output / "native-cli"),
        "wasm_cli": cli(toolchain / "node_modules/.bin/sculta", output / "wasm-cli"),
        "native_mcp": mcp(native_mcp, output / "native-mcp"),
        "wasm_mcp": mcp(toolchain / "node_modules/.bin/sculta-mcp", output / "wasm-mcp"),
    }
    result = capture([native, "inspect", "--unit", "mm", "--json", "fixture.glb"],
                     output / "native-cli", "reimport")
    inspection = json.loads(result)
    summary["native_glb_reimport_bore_diameters_mm"] = [
        cylinder["diameter"] for cylinder in inspection["features"]["cylinders"]
        if cylinder["kind"] == "bore"
    ]
    assert len(summary["native_glb_reimport_bore_diameters_mm"]) == 3
    assert all(math.isclose(a, b, abs_tol=1e-5) for a, b in zip(
        sorted(summary["native_glb_reimport_bore_diameters_mm"]), [6, 6, 8]
    ))

    directory = output / "wasm-embed"
    directory.mkdir(exist_ok=True)
    result = capture([
        "node", EVIDENCE / "wasm_embed.mjs", toolchain / "node_modules/sculta-3d", FIXTURE,
        directory / "fixture.glb",
    ], directory, "embed")
    check_glb(directory / "fixture.glb")
    summary["wasm_embed"] = {"observation": result.strip(), "glb": fingerprint(directory / "fixture.glb")}
    if args.rust_embed:
        summary["native_embed"] = rust_embed(upstream, output / "native-embed")
    for format_name in ("glb", "png", "step", "svg"):
        summary.setdefault("cli_cross_runtime_byte_identical", {})[format_name] = (
            summary["native_cli"]["files"][format_name] == summary["wasm_cli"]["files"][format_name]
        )
    summary["cli_cross_runtime_payload_comparison"] = compare_export_payloads(output)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
