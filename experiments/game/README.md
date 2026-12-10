# Experiment A · Game assets

The study targets assets for *Wandering Alchemist*. A Python authoring script assembles versioned Forma-Pipe text from a material palette and dimensional design. Sculta 0.4.6 creates every exported polygon, UV and normal. Each published GLB has its original standalone `.forma` file and a native 1024 px preview in [the asset directory](../../public/assets/game/).

| Asset | Construction | GLB mesh nodes | Triangles drawn | UV-bearing unique meshes |
|---|---|---:|---:|---:|
| Astrolabe staff | Turned haft, spiral binding, armillary bands and faceted mineral | 24 | 11,736 | 16 of 18 |
| Observatory Maul | Chamfered fantasy head, radial crest, grips and faceted endcaps | 33 | 18,904 | 13 of 16 |
| Maul, authored LOD | Reduced segment counts on the smallest ornaments | 33 | 5,472 | 13 of 16 |
| Maul, QEM LOD | `decimate()` applied to the same ornaments | 33 | 6,268 | 13 of 16 |
| Workbench | Copper still, hollow flasks, mortar, notebook and lantern | 42 | 9,312 | 35 of 38 |
| Limestone Lantern Gate | Independent convex masonry blocks, slender rails and crown badge | 38 | 4,288 | 30 of 34 |
| Apothecary | Open entrance, removable roof, wall panels, furniture and glazing inserts | 258 | 6,244 | 87 of 91 |

## Reproduce

Run on Linux from the repository root with Python 3 and a C compiler. The command regenerates Experiments A and E. The runner reads Sculta's strict JSON and independently checks the GLB header, buffer accessors, index bounds, UV ranges, normal lengths and triangle edges after a 1 µm position weld.

```bash
python3 experiments/game/run.py --sculta /absolute/path/to/forma
```

Use a specific standalone source without the Python scripts.

```bash
forma eval --strict --scene --out gate.glb --render gate.png --view iso public/assets/game/gothic-arch.forma
```

Run the browser fixture with Playwright and a Chromium binary. An installed `@sparticuz/chromium` package can supply the binary and launch arguments instead.

```bash
CHROMIUM_PATH=/absolute/path/to/chromium node experiments/game/verify-three.mjs
# Or:
CHROMIUM_PACKAGE_JSON=/absolute/path/to/npm-prefix/package.json node experiments/game/verify-three.mjs
```

## Findings

- The materials, parent-child hierarchy and mesh sharing survived GLTFLoader in Three.js r180. The stock models and two detached-roof/collision routes rendered in headless Chromium with SwiftShader. The principal browser cost for the workstation was the material transmission pass. It rose from 42 mesh nodes and 9,312 sourced triangles to 80 calls and 16,128 triangles in the verification scene.
- All examined published game GLBs have finite indexed positions, unit normals and valid present UV ranges. The independent position-welded check found zero open edges, non-manifold edges and zero-area triangles per unique mesh. Assemblies contain intentional joins and intersections between closed pieces. This check covers each exported mesh individually.
- Use `unwrap()` before export on each visibly textured component. It yields per-mesh UVs. Multiple independently unwrapped pieces overlap in atlas space and require a separate packing step for a shared baked texture. All work here uses PBR factors without imported textures. Tiny added detail can avoid UVs until it needs texture.
- Turn on low geometric segment counts before adding repeated small ornament. The main hammer's eight default torus wraps alone cost 8,192 triangles. Fewer primitive segments saved 71% of model triangles. Selected QEM reduced 67%. The provided same-view renders show the small faceting trade-off.
- Name prop, roof, drawer and detail groups before export. GLTFLoader exposes separate objects such as flask groups for selection. The apothecary roof group is nested under the building and keeps the world-origin pivot. Set animation pivots at the hinge or grip in the target application.
- Execute a movement test against dedicated proxy solids before integrating art. The arch has two piers and eight convex segment proxies. The apothecary has nine boxes including two front wings separated by an open entry. A Three.js AABB sweep cleared the center for a 0.56 m wide, 1.80 m tall actor. An offset sweep hit the relevant collision side. The visual center ray in the apothecary first hit the rear wall; from 4 m in front of the origin it traveled 5.98 m. The collision test fixes the actor floor height, excludes floor/step from side blockers and runs no physics integration. The narrowest geometric doorway is 1.04 m before clearance margins. Windows have opaque physical walls behind decorative glazing.
- The accessible interior is single-level and the roof can be hidden as a group. The roofless artifact exposes room geometry with a floor, counter, cabinet and stocked bench. The front door is fixed open as a mesh. Hinges, navmeshes, game animation, LOD switching and texture baking remain game integration work.

[Strict observations and independent GLB validation](observations.json) · [Browser observations](three-verification.json)

## Revision record

The initial apothecary door was positioned perpendicular to the façade and visually read as shut from the iso camera. It was moved beside the entry against the interior wall. Visual review also found interior jars floating above their shelf and bench; their bases now sit at the actual support height. The source and renders of both earlier states are in [attempts](attempts/).

For comparison work, the arch uses 2.40 m internal and 2.76 m external radii about centres 1.20 m off the symmetry line, a 1.90 m springline and .75 m tunnel depth. Seven voussoirs form each half with deliberate visual seams. The endpoint angle is solved separately per radius so the crown joins at the symmetry plane. Native Z-up exports via `(x, y, z) → (x, z, −y)` to a Y-up GLB.
