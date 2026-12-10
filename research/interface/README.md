# Interface verification

This independent fixture is a 42 × 22 × 4 mm plate with two 6 mm through-bores and a separate ring with an 8 mm bore. It exercises Boolean cuts, hollow geometry, strict validation, materials, hierarchy, UVs, export and session recovery. The plate has genus 2 and 216 triangles. The ring has genus 1 and 256 triangles.

## Reproduce

Run from the repository root with Python 3, Git, curl, Node.js 18 or newer, npm and Rust/Cargo if building the native MCP or Rust embedding example.

```sh
scripts/install-toolchain.sh --with-native-mcp
python3 scripts/interface_smoke.py --rust-embed
```

The installer defaults to sibling directories named `sculta-toolchain` and `sculta-upstream`. The variables `SCULTA_TOOLCHAIN_DIR` and `SCULTA_SOURCE_DIR` select different installation locations. Pass `--toolchain` and `--upstream` to the smoke runner if you use those variables. For an existing custom MCP build, pass its path via `--native-mcp`. Pass `--output` to write a new evidence directory and keep the recorded run intact.

The tested Linux x86-64 release download is digest-verified. Other platforms use a source build and can produce numerical or export differences. The npm package and its transitive dependency set are locked. To reproduce the source-built native MCP as closely as possible, use Rust 1.100.1, which was the installed compiler for the recorded run. The Node runner used v24.22.3.

| Surface | Tested provenance |
| --- | --- |
| Native CLI | Official Linux x86-64 MUSL v0.4.6 archive, native tag `48d3a9879a6b3662c47b7647edee0e91d1ef3d6c`, binary SHA-256 `e6d845b1abe43d9f451cdbc8d310b336783b13895e4e7dd2a5cb284b6d88067b` |
| Native MCP and Rust embedding | Rust crates built from tag commit `48d3a9879a6b3662c47b7647edee0e91d1ef3d6c` |
| npm CLI, MCP and WASM embed | `sculta-3d@0.4.6`, npm package metadata gitHead `c2d1aa94b5be42c4445678d0114efd30eaaed51a`, packaged WASM SHA-256 `ecc2059dc9b40a2a5a0be4de0147a12227dbd45405714ecfccac6bb23f4513d3` |
| Browser exhibit | Separate [browser experiment](../../experiments/playground) against the upstream Git-tracked WASM bytes from the npm provenance commit |

Pinned upstream material reviewed includes [SKILL.md](https://github.com/wrong-nebula/sculta/blob/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/SKILL.md), [CLI](https://github.com/wrong-nebula/sculta/blob/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/docs/reference/cli.md), [API](https://github.com/wrong-nebula/sculta/blob/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/docs/reference/apis.md), [language and formats](https://github.com/wrong-nebula/sculta/blob/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/docs/reference/language-and-formats.md), [grammar](https://github.com/wrong-nebula/sculta/blob/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/grammar/forma_pipe.gbnf), and [examples](https://github.com/wrong-nebula/sculta/tree/48d3a9879a6b3662c47b7647edee0e91d1ef3d6c/examples). The upstream release changed names from Forma to Sculta, so command names and metadata differ between builds reporting 0.4.6.

## Observed results

- Both CLIs reported the same topology, dimensions and volumes. Native and WASM rendered identical PNG bytes. Their GLB binary chunks, including positions, indices, normals and UV data, were identical. The GLB JSON changed its exporter metadata. STEP and SVG matched after normalizing the brand spelling.
- The native GLB inspector reimported the three bores as 6, 6 and 8 mm to within `1e-5` mm. This checks a known coordinate datum with the engine's own importer. The mechanical experiment covers independent CAD validation.
- Both MCP servers negotiated JSON-RPC over stdio with protocol `2024-11-05`. The test exercised all four tools, a fused generation/render/export call, a valid edit, named checkpoint recovery, a parse error after a tentative edit and an empty-cut strict failure after a tentative edit. Each server produced the same GLB bytes before and after the failed edits. The release CLIs returned exit status 1 for the parse error and 3 for the empty-cut failure.
- Native MCP estimated the cap median wall thickness as 6.000 mm. npm WASM MCP estimated 4.493 mm. Both estimated minimum 2.986 mm. The reported outer/inner radii were 7 and 4 mm, and the cap was 6 mm high. Use an independently defined directional thickness or clearance test for acceptance.
- Cap vertex count after UV export was 272 in the release native and npm CLIs and 274 in the source-built native MCP and Rust embed. All exports had 256 cap triangles. The source-built native MCP and Rust embed matched byte for byte within their build. The same held for the npm CLI, MCP and JavaScript embedding. Hash exact delivered assets, and expect assembly-equivalent exports from different builds to have different binary hashes.
- A named material alone omitted `TEXCOORD_0` in the initial fixture. Both builds exported the UV attribute after explicit `unwrap()`. See [UV probe](uv-discovery.md).

## Reusable workflow

Declare units at the top of each script. Use lowercase names for durable parts and `group("assembly/subsystem")` for hierarchy. Overshoot through-cutters past both faces, use a batched placement list for repeated cuts, and request `--scene` or `scene: true` for all parts. Keep strict mode enabled and preserve the failed program plus its returned step and exit code. Inspect formats after conversion, particularly GLB unit scale, UVs, named hierarchy and STEP solids.

Use the native CLI to begin a clean batch process, MCP where persistent agent editing and checkpoint recovery matter, and the WASM edge adapter for browser generation. Validate the same fixture on the exact compiled runtime pinned for a production project. Keep version banners, commits, digests and independent checks alongside the result.

[Machine-readable summary](run/summary.json) · [native stdio requests](run/native-mcp/requests.jsonl) · [WASM stdio requests](run/wasm-mcp/requests.jsonl) · [fixture source](fixture.forma)
