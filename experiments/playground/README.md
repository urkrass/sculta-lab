# F · Interactive Sculta WASM

`public/lab/playground.mjs` exports `controls`, `makeRecipe(kind, params)` and `regenerate(kind, params)`. The worker fetches the pinned local WASM relative to its module and evaluates Sculta-Pipe in a fresh strict session. The worker transfers the resulting GLB bytes to the main thread, returns the source and measurements, and releases the session. The engine instance remains warm across jobs. A changing sample count and a physically precise pore diameter produce quantized porosity, so the output includes both the requested target and the achieved nominal value. The vascular slider adds generations of capped branch geometry. The fused cast is a separate native asset.

The browser adapter and tracked WASM binary came from upstream commit `c2d1aa94b5be42c4445678d0114efd30eaaed51a`. The checked-in WASM SHA-256 is `c0d2b5a57928c46b0bef655e4206fa3052ce9b9e1f8674855f0101bfbf3ae963`. The loader SHA-256 is `4c73b5e9549e013d5504ea6e3fe70de6c7cf0b5a159bd4196a613e59f2d7ee1f`. The packaged npm WASM had different bytes. [Sculta source tree](https://github.com/wrong-nebula/sculta/tree/c2d1aa94b5be42c4445678d0114efd30eaaed51a)

## Browser measurements

Headless Chromium 140.0.7339.0 with Three.js 0.183.0 rendered the recooked GLBs at 960 × 540 using SwiftShader on a shared Linux runner. A browser test used a project-style `/sculta-lab/` URL prefix and streamed the WASM from an HTTP server on the same origin. The first scaffold took 511.6 ms from main-thread request through receipt of the GLB. All 48 mixed warm trials and all 14 min/max corner cases completed strict evaluation, GLB parsing and a WebGL draw.

| Recipe | Warm round-trip median | Warm round-trip p95 | Default frame interval median | Default frame interval p95 |
| --- | ---: | ---: | ---: | ---: |
| Scaffold | 130.8 ms | 180.3 ms | 16.7 ms | 50.0 ms |
| Building | 11.2 ms | 23.9 ms | 16.7 ms | 83.3 ms |
| Gear | 22.7 ms | 86.4 ms | 16.7 ms | 66.7 ms |
| Vascular | 12.8 ms | 88.7 ms | 16.7 ms | 150.0 ms |

Frame intervals are 35 samples per default model during rotation, with a software GPU and other workloads sharing the runner. Warm p95 is the largest of 12 independent measurements per recipe under nearest-rank calculation. These measurements bound this test session only. Prefer a coalesced slider update for Boolean-heavy scaffold edits, and guard against replacing a newer preview with a late worker result. Pin browsers or report browser hardware and versions when comparing deployments.

## Re-run

```sh
npm install --prefix /tmp/sculta-browser-bench \
  playwright@1.62.1 @sparticuz/chromium@140.0.0 three@0.183.0
NODE_PATH=/tmp/sculta-browser-bench/node_modules \
  node experiments/playground/browser-benchmark.mjs
```

The runner exits after saving raw samples, generated/parsed bounds, triangle counts, GLB sizes, WebGL renderer details and machine metadata to `experiments/playground/browser-benchmark.json`.

