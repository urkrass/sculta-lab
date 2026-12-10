# G — Companion engines

The azimuth instrument is an invented game prop with eight Sculta solids. Its geometry, external presentation, rigid motion and collision proxies were generated and tested in separate stages.

| Engine | Pinned source | Observed result |
| --- | --- | --- |
| Sculta/Forma | v0.4.6, `48d3a9879a6b3662c47b7647edee0e91d1ef3d6c` | Eight watertight named solids and seven separate observatory solids. [Source](orrery.sculta) |
| Hullyeah | v0.4.0, `da43dee73d5c20b9f2c15b2b71158d02223973be` | 2,368 visual triangles, 49 UV charts, reported 46.58% coverage and zero overlap, three PNG texture images, eight convex hulls. One hull wraps each hollow ring and fills its opening, so whole-assembly collision from the default hulls is unsuitable. [Run](results/hullyeah.stdout) |
| BoneDry | v0.2.0, `336d4b4876caeeb7813a79639697c00359a92f07` | Strict first pass rejected a continuous 360° loop and reported swept overlaps. A 150° reciprocating clip with swept checking disabled exported 61 samples. Its orb endpoint translation differed by about 1.7 mm. [Rejected run](results/bonedry_strict_failure.stderr) · [Motion](motion.bd) |
| Jolteon | v0.1.0, `19c386885f39727690f339c43cf0eb3bef6f4856` | The model rendered in two poses and with the separate observatory, at 800 × 680 on CPU. The pose PNG hashes differ and the renderer reported strict passes. Hullyeah's collision nodes were excluded from the render. [Instrument](results/pose-lit.png) · [Observatory](results/observatory-lit.png) |
| RootCause | public docs say v0.1.0 | Maintainer documentation identifies a private repository. The manifest has no download URL or npm package, the public repository endpoint returned HTTP 404, and the public remote MCP offered execution for Sculta and Clipen only. The native goal-planner catalog call failed with a missing executable. A separate observatory made with Sculta is the environment in the browser. [Availability probe](results/rootcause-availability.json) · [Maintainer docs](https://wrong.systems/rootcause.md) |

The release-pinned upstream rigid adapter bound BoneDry's 16 motion channels to the named Hullyeah GLB nodes. The output carries the same raw visual binary prefix and image descriptors as Hullyeah's original file. Each collision hull remains a node under the matching visual part. The tested motion is an animation prototype. Close-fitting or rotating physics assemblies require explicit collision shapes or an appropriate concave decomposition, clearance checks, and a full collision-validation pass.

## Failure recovery and repeatability

The upstream goal planner ran the same original lab model through four native engines. A deliberately incomplete Hullyeah request omitted convex decomposition. The gateway detected the missing owner hull, retried its default conditioning recipe, validated all eight owners and three maps, and generated two previews. Changing only the camera created a second revision and reused the animated GLB without rebuilding CAD, conditioning, or animation. The RootCause catalog failure occurred between the two successful revisions. [Gateway transcript](results/gateway.json)

Hullyeah and BoneDry source distributions declare MIT or Apache-2.0. Jolteon declares MIT. RootCause's maintainer lists MIT or Apache-2.0 while describing a private repository. The lab has verified no public RootCause redistribution route or binary. The pinned upstream Sculta adapter remains under Sculta's GPL and is used from the upstream checkout.

## Reproduce

Clone the pinned source revisions and build the companion CLIs with Rust 1.100.1. Also build `hullyeah-mcp`, `jolteon-mcp` and the pinned Sculta `forma-mcp` for the gateway test. Keep the companion directories named `hullyeah`, `bonedry` and `jolteon` under the same parent.

```sh
python3 experiments/ecosystem/run.py \
  --sculta /path/to/forma \
  --upstream /path/to/Sculta-v0.4.6 \
  --hullyeah /path/to/hullyeah/target/release/hullyeah \
  --bonedry /path/to/bonedry/target/release/bonedry \
  --jolteon /path/to/jolteon/target/release/jolteon \
  --publish public/assets/ecosystem

STACK_REPOS=/path/to/companion/checkouts PATH="/path/to/Sculta-v0.4.6/target/release:$PATH" \
  python3 experiments/ecosystem/probe_gateway.py \
  --upstream /path/to/Sculta-v0.4.6 --sessions /tmp/sculta-ecosystem-gateway \
  --result experiments/ecosystem/results/gateway.json

python3 experiments/ecosystem/probe_rootcause.py \
  --result experiments/ecosystem/results/rootcause-availability.json

# Requires Node with Playwright and a Chromium executable.
node experiments/ecosystem/browser-smoke.mjs /path/to/chromium \
  experiments/ecosystem/results/browser.json
```

The browser fixture loads the animated instrument and static observatory into one actual WebGL scene. It checks the changed needle rotation, fixed base, hidden collision meshes, environment geometry and rendered draw calls. [Browser result](results/browser.json)
