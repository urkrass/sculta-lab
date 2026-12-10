# D · Bearing and gear demonstrator

Two coupled spur gears on keyed shafts, two open ball bearings, and a separate threaded fastener test. This is a compact geometry and fit demonstrator. Its carriers meet the base at flush surfaces and the open bearings omit cages, retainers and lubrication. The motion checks cover the simulated geometry and do not establish load capacity, forced assembly, an ISO thread fit or manufacturability.

The gear pair has 20 and 32 teeth, 1.25 mm module, 20° pressure angle and 32.50 mm center distance. A 5.625° phase offset puts the driven wheel's valley opposite the pinion tooth. The 5 mm thick gears have D-shaped bores for their D-shafts; the bearing span remains round. The wheel carries six Boolean-cut lightening holes. The two 14 mm outer-diameter bearings each have two grooved rings and seven 1.64 mm balls. The threaded fastener uses a 1 mm pitch and a Boolean subtraction of an oversized helical cutter for the female thread.

## Results

| Check | Observed result |
| --- | --- |
| Native strict mesh check | All 13 named parts and 14 sphere instances generated successfully. |
| Nominal assembly interference | 351 unordered pairs tested by native lint. There were 349 disjoint pairs, two flush carrier-to-base interfaces and zero reported overlaps. |
| Closest bearing ball to a race | 0.0330 mm, native contact graph. |
| Gear, shaft and bearing clearances | 0.0500 mm gear-to-shaft and 0.0999 mm inner ring-to-shaft or carrier-to-outer ring. |
| Gear motion | 181 independent profile samples of the exported mesh, spanning one 18° pinion tooth pitch at the correct 20:32 counter-rotation ratio. Minimum gap 0.049806 mm and zero overlap area above 0.0000001 mm². The test models unloaded gears with clearance. |
| Thread motion | 25 native geometry queries at 15° steps, covering one turn with the matching 1.00 mm axial shift. All 25 reported clear. Minimum measured gap 0.0607 mm. |
| GLB triangle audit | All 27 meshes had positive signed volume and zero boundary edges, nonmanifold edges, winding conflicts or collapsed triangles after coordinate welding. |
| STL audit | 32,078 triangles in one binary file, no open edges or winding conflicts after coordinate welding. STL does not store the scene hierarchy or a unit marker. |
| STEP audit | Open CASCADE 7.8.1 read one transferred root with 27 closed, valid, positive-volume solids. Assembly validity passed. |
| STEP surface entities | 9,567 planes, 34 cylinders and 40 cones. No spherical, toroidal or B-spline surface entities. Thin helical and ball surfaces survive the export as many valid flat faces. |

The STEP file includes analytic surfaces where the exporter has source provenance. Its solid bodies omit an editable gear, thread or joint feature history. The mechanical browser asset keeps the working parts in named groups, and the exploded asset shows the rings and balls hidden under the gears.

## Failures preserved

- Sculta macros expanded inside a mesh-producing expression, as used for `gear_front(...)`; using a material macro directly as a pipe operator failed. Keep explicit `mat(...)` stages.
- A `sphere(..., rings=12)` keyword documented in upstream main failed in v0.4.6. This release accepts `segs`. Use the pinned release's own `spec` for syntax.
- First-pass cylindrical shafts would allow the gears to slip. The final geometry uses matching D-shaped features. The independently comparable single pinion in `benchmark-pinion.sculta` retains its circular bore.

## Reproduce

```sh
SCULTA_BIN=../sculta-toolchain/forma experiments/mechanical/generate.sh
python -m pip install shapely==2.1.2 cadquery-ocp==7.8.1.1.post1
python experiments/mechanical/verify_mesh.py public/assets/mechanical/gearbox.glb
python experiments/mechanical/verify_mesh.py public/assets/mechanical/gearbox.stl
python experiments/mechanical/verify_step.py public/assets/mechanical/gearbox.step
python experiments/mechanical/verify_thread.py --forma ../sculta-toolchain/forma
../sculta-toolchain/forma lint --strict --json --report-disjoint experiments/mechanical/gearbox.sculta
```

The contact graph, threaded motion, per-part telemetry, independent mesh output and independent STEP results are stored next to the source. Downloadable [assembly assets](../../public/assets/mechanical/) include Sculta source, GLB, STEP and STL.
