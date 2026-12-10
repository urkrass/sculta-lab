# Experiment E · Procedural architecture

Three settlement layouts reuse the same building grammar and seeded parameters.

- **River Market** has merchant and outfitter façades, a market lane, bridge, stalls and water strip.
- **Ridge Ward** puts a taller family of buildings above a retaining terrace, with steps to the market lane.
- **Abbey Close** groups stone storehouses and merchants around a garden wall and cistern.

The generator [settlements.py](settlements.py) defines 100 buildings in five families. Each seed chooses its archetype, dimensions, palette, number of chimneys and roof course detail. The generated input for each asset remains a readable Sculta program. Each settlement also has source, GLB and 1024 px render in [the asset directory](../../public/assets/architecture/).

## Measured batch

Serial Linux x86-64 fresh processes executed strict native evaluation and full-scene GLB export. A small C launcher measured monotonic fork-to-exit time and `wait4` peak RSS for the real CLI process. A separate generation and native 320 px or 1024 px render ran for each seed, outside the timed build/export stage.

| Measure | Result |
|---|---:|
| Seeds built and exported | 100 of 100 |
| Distinct geometry and transform signatures | 100 |
| Strict failures | 0 |
| Cumulative timed wall | 3.834 s |
| Wall median / p95 | 31.775 / 79.022 ms |
| Peak RSS median / p95 | 4,348 / 4,800 KiB |
| Drawn triangles median / p95 | 3,088 / 4,456 |
| GLB bytes median / p95 | 82,966 / 105,924 |
| Open or non-manifold edges after position weld | 0 in each model |

The [archive](../../public/assets/architecture/architecture-100-building-assets.zip) holds all 100 seeds, original sources, GLBs, previews, build and render reports, and independent GLB checks. [Summary JSON](benchmark.json), [per-seed CSV](benchmark.csv), and [settlement scene observations](observations.json) are versioned alongside the generator. See [the game experiment](../game/) for reproduction commands.

## Findings

- The strict solver was repeatable for bounded, piecewise parametric parts. One source generator covers all building types. Using five base archetypes with continuous parameter variations does not yield 100 fundamentally different building designs. Geometry hashes verify distinct assets without treating names or materials as geometry.
- Sculta scene instancing managed repeated roof seams and boards. Shared meshes remained shared after export and GLTFLoader import. The three settlement exports contained 80–105 distinct geometries, yet the browser drew 813–1,064 mesh nodes individually. At this scene scale low transfer size does not imply few draw calls. Prepare batched static meshes or Three.js `InstancedMesh` groups when targeting a live game.
- Architecture intentionally omits LSCM UV generation for the batch and uses named material factors. The apothecary is the matching textured-workflow specimen with per-component UVs.
- Exterior collision volumes and interiors were validated separately on the apothecary and arch. The larger settlement scenes include scenery and contact overlaps and have no player navmesh. Layout and visual inspection cover only the three settlement compositions, and all 100 individual geometry exports received automated GLB checks.

In the first River Market preview some secondary chimneys appeared detached: their feet used a constant length below the maximum roof height and never reached the local lower roof slopes. The compensated footprint now derives from local slope elevation. The first benchmark also reproduced nearly constant 33,048 KiB peak RSS from a Python fork parent. A tiny compiled launcher removed that measurement floor. [Earlier source, preview, and benchmark measurements](attempts/) record both failures.
