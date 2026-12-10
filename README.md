# Sculta Experimental Lab

[Interactive exhibition](https://urkrass.github.io/sculta-lab/) · [Assessment](docs/assessment.md) · [Agent knowledge base](AGENTS.md) · [Licensing](docs/licensing.md)

An independent, reproducible investigation of Sculta for scripted geometry generation. The lab pins native and WASM builds separately, preserves failed cases alongside corrected inputs, and checks selected exports with independent readers. The exhibition loads the actual GLBs generated for the experiments.

## Reproduce

```sh
scripts/install-toolchain.sh --with-native-mcp
python3 scripts/interface_smoke.py --help
python3 -m http.server --directory public 8080
```

Open http://localhost:8080. The browser exhibition is entirely static and uses locally hosted Three.js and Sculta WebAssembly. When WebGL is unavailable, the live controls regenerate Sculta PNG previews as well as GLB downloads. All comparisons and exploratory render settings are documented in their experiment directories.

| Experiment | Evidence |
| --- | --- |
| A · Game assets | [Source, collision and mesh observations](experiments/game/) |
| B · Historical reconstruction | [Primary evidence, assumptions and dimensions](experiments/history/README.md) |
| C · Biological geometry | [Source recipes, strict failures and export audit](experiments/biology/README.md) |
| D · Mechanical engineering | [STEP, motion and tolerance validation](experiments/mechanical/README.md) |
| E · Procedural architecture | [100-seed runner and measurements](experiments/architecture/) |
| F · Interactive WASM | [Browser harness and timings](experiments/playground/README.md) |
| G · Companion engines | [Scene, rig, conditioning and render evidence](experiments/ecosystem/) |
| H · Stress testing | [Inputs, outputs and MCP rollback evidence](experiments/stress/) |
| Blender comparison | [Matched models, repeated benchmark and renders](experiments/comparison/README.md) |
| Interfaces | [CLI, MCP, native Rust and embedded WASM](research/interface/) |

[Asset library](public/assets/) contains downloadable sources, GLBs and renders. The studio viewer scales assets to a common framing size for display. Downloaded exports retain their own units. The browser motion is illustrative. The independent mechanical sweeps are the numerical evidence.

The benchmark machine, commands and repetition counts are recorded with the raw samples. Check the individual run logs when a geometric claim matters.
