# H — Geometry and recovery stress tests

The bench runs the same 16 scripts against native Sculta/Forma v0.4.6 and the published Sculta 0.4.6 npm/WASM CLI. All work was local on Linux x86-64. The raw inputs, process responses, OBJ exports and per-case resource measurements are in [results](results). The run records cold process wall time including geometry evaluation and OBJ export, along with peak process RSS read by Linux `wait4`. Each case was measured once in a shared execution environment. These times describe this run.

| Case | Geometry result | Native | Node WASM |
| --- | --- | ---: | ---: |
| 240 independent octagonal through-bores | 8,686 triangles, genus 240, 241 section loops | 1,887 ms / 11.8 MiB | 2,376 ms / 83.5 MiB |
| 240 intersecting octagonal through-bores | 6,872 triangles, genus 1, 2 section loops | 1,930 ms / 10.1 MiB | 2,139 ms / 80.8 MiB |
| Lattice-warped, twisted subdivided stone | 64,512 triangles with closed indexed OBJ topology | 738 ms / 36.7 MiB | 652 ms / 115.0 MiB |
| Twisted 20-point profile on a 100-point nonplanar rail | 3,996 triangles and closed indexed OBJ topology | 27 ms / 3.0 MiB | 226 ms / 70.3 MiB |
| Grouped 320-part assembly | 320 OBJ objects, 3,840 triangles | 34 ms / 4.1 MiB | 359 ms / 88.7 MiB |
| 120 incremental translations in a single script | Box center moved by 1.2 units and volume stayed at 8 | 11 ms / 1.8 MiB | 485 ms / 70.2 MiB |

The sample does not establish the relative speed of native and WASM on dense deformations. CLI startup was a sizeable share of uncached WASM timing on the smaller cases. The persistent MCP test addresses a separate interactive workload.

## Failure analysis

- **Passes strict but fails dimensionally.** The 100 mm open-top enclosure with a 100 µm wall matched the analytical volume. At 100 nm the engine returned a closed manifold with 2.8333 mm³ instead of the analytical 5.0000 mm³, approximately 43.3% low. The 1 µm and 100 pm shells returned strict empty-result failures. The nonmonotonic behavior is evidence for this shell and scale configuration. Check cross-section and known volume when geometry is close to tolerance.
- **Touching solids perturb the result.** Two 2 × 2 × 2 boxes meeting on an edge returned a closed solid of volume 16.000436, slightly above the nominal union. With intentional 0.01 overlap on both axes the union matched the expected 15.9998 at recoverable precision. Keep touch-only contacts as independent parts where joining is unnecessary.
- **Sweep self-intersection is sometimes detected early.** The foldback rail failed with a message identifying the short segment and suggesting a longer rail segment, gentler turn, or smaller profile. Global self-intersection detection remains untested by the independent OBJ check, which detects indexed edge incidence, nonfinite vertices and exactly zero-area triangles.
- **Pin docs and binaries together.** The then-current main branch described `%`, `floor()` and sphere `rings=`. Both pinned 0.4.6 builds rejected these probe inputs. The final grid fixture emits the tuple coordinates in Python and takes the default sphere topology.
- **MCP rollback worked in two sessions.** Each backend completed 120 successive edits. A script moved existing geometry and then invoked an unknown operation, and a second script performed a completely destructive cut. Both failed requests preserved the exact GLB digest. A checkpoint restored the original digest and another edit produced a distinct result. Median / p95 per-request latency was 0.105 / 0.301 ms native and 0.796 / 2.541 ms in Node WASM. These are warm local MCP round trips for simple translations. Export calls are excluded from these per-edit samples.

The log and mesh validator are independent of the engine's reported invariant counts, but they do not replace tolerance, triangle intersection, or CAD B-rep checks. Use each downstream format's own validator.

## Reproduce

Compile the pinned native MCP from the same tagged source as the native CLI. Supply absolute commands to the harness, which uses a Linux C compiler for the small measurement launcher.

```sh
python3 experiments/stress/run.py \
  --native /absolute/path/to/forma \
  --wasm /absolute/path/to/node_modules/.bin/sculta \
  --mcp "node /absolute/path/to/node_modules/sculta-3d/bin/sculta-mcp.mjs" \
  --native-mcp /absolute/path/to/forma-mcp \
  --output experiments/stress/results

bash experiments/stress/render-examples.sh /absolute/path/to/forma \
  experiments/stress/results/native experiments/stress/results/previews
```

See [summary.json](results/summary.json) for raw metrics, [native MCP transcript](results/mcp_native/recovery/transcript.jsonl) and [WASM MCP transcript](results/mcp_wasm/recovery/transcript.jsonl) for recovery requests, and [previews](results/previews) for the independently generated rendering outputs.
