# Agent guide for Sculta experiments

## Start here

1. Inspect `research/interface/` and run the installer before executing a recipe. Native Forma 0.4.6 is from tag commit `48d3a9879a6b3662c47b7647edee0e91d1ef3d6c`. The npm 0.4.6 package reports `c2d1aa94b5be42c4445678d0114efd30eaaed51a`. The browser uses tracked WASM from the latter tree, with its own hash.
2. Check `forma spec` and `forma spec --topic <topic>` for the pinned engine. Upstream HEAD examples may use keywords the installed build rejects.
3. Declare units and give physical parts durable names. Prefix helper geometry with `_`. Use `--scene` or `scene: true` to keep all named objects at export.
4. Run strict evaluation and render before accepting an export. Enforce the object's own bounds, volume, expected components, through-channel count, clearance and tolerance. Reopen in the target tool or an independent parser.

```sh
forma eval --strict --scene --json \
  --out output.glb --render preview.png --view iso input.forma
forma lint --json --report-disjoint input.forma
forma inspect --json --unit mm output.glb
```

The native CLI handles imported OBJ/STL/GLB inspection. A raw GLB position array often has coincident vertices for normals or UV seams. Position-weld within a documented scale-relative tolerance before manifold and winding checks. Preserve original indices and material/UV records for in-engine inspection.

## Patterns and recipes

| Need | Recipe | Validation |
| --- | --- | --- |
| Styled scene with independent parts | `public/assets/game/workstation.forma` | Name individual parts, audit GLB materials/UVs, verify draw calls from the runtime |
| Walkable prop | `public/assets/game/apothecary.forma` | Ship simplified collisions separately and sweep a player-sized volume through the doorway |
| Thin hollow glass | `public/assets/history/dropper.sculta` | Revolve a measured cross-section, validate channel continuity and clearance, then use a browser renderer for transmission |
| Closed cutaway | `public/assets/history/dropper-section.sculta` | Model the section as solids with visible caps. Browser clipping is an additional inspection mode |
| Parametric porosity | `public/assets/biology/scaffold.sculta` | Compare a known hole count, face sections and volume loss |
| Organic casts | `public/assets/biology/vascular-fusion.sculta` and `scaffold-foam.sculta` | Preserve curves and separable controls. Independently test connectivity and avoid representative dimensions as quantitative anatomy |
| Precision geometry | `public/assets/mechanical/gearbox.sculta` | Reopen STEP in OCCT. Check phase and paired clearances over motion, not only the rest pose |
| Procedural variants | `experiments/architecture/` | Fixed semantic seeds, unique geometry signatures, raw per-seed logs |
| Live browser generation | `public/lab/playground.mjs` | Debounce sliders, cap allowed input, run in a worker, ignore superseded results |
| Condition and animate | `experiments/ecosystem/` | Record individual tool versions, adapter steps, strict failures and output provenance |

## Troubleshooting

- Set real overlap before a union. Exactly tangent primitives make ambiguous topology. Extend Boolean cutters beyond the surface they must pass through.
- Batch repeated cutter placement where possible. Check expected genus and the independent connectivity of the export after the batch. A watertight closed set can still contain disconnected fragments or have the wrong volume.
- Revolve a wall profile for narrow rotational channels. Test progressively smaller walls against an analytical volume and a valid tolerance.
- Preserve initial failures and their outputs. MCP rollback restores model state, so keep the failed input and response in a separate journal. Include the last accepted model hash before a high-risk edit.
- Pin version-specific syntax. `sphere(rings=…)` and newer scalar expressions failed on tested 0.4.6 builds. Use the pinned specification, or expand expressions in the recipe generator.
- Label glass blend versus transmission. Keep a standalone PNG for WebGL-disabled viewers and test transparency with actually overlapping layers.
- Prefer GLB for Three.js, STEP for interoperability and a named model script for reconstruction. STL drops material, hierarchy and unit metadata. A valid STEP can still contain thousands of planar facets.
- Replace a bad export with a corrected generation in a fresh session and rerun the same checks. Do not treat a subsequent successful render as evidence that the underlying geometry recovered.

See [assessment](docs/assessment.md), [licensing](docs/licensing.md) and the experiment results before promoting any recipe to a production pipeline.
