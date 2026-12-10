# Independent Sculta and Blender Python comparison

The lab reproduced three matched designs in Blender 4.3.2 using separate mesh construction and Boolean code. The primary Sculta inputs are the Gothic arch from the game trial, the 20-tooth mechanical pinion and the 24-pore acellular scaffold. The analytical gear flanks and arch curves use independent tessellation. The scaffold uses the same 20-sided pore specification in both engines.

| Model | Engine | Wall median | Peak RSS median | GLB triangles | GLB size | Failed batch attempts |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Gothic arch | Sculta | 131.49 ms | 4.50 MiB | 4,288 | 153.3 KiB | 0/5 |
| Gothic arch | Blender | 2,411.63 ms | 228.43 MiB | 3,584 | 193.9 KiB | 0/5 |
| Spur gear | Sculta | 11.31 ms | 2.87 MiB | 1,088 | 36.7 KiB | 0/5 |
| Spur gear | Blender | 2,326.57 ms | 216.02 MiB | 1,616 | 67.4 KiB | 0/5 |
| Through-pore scaffold | Sculta | 93.02 ms | 4.57 MiB | 2,050 | 59.0 KiB | 0/5 |
| Through-pore scaffold | Blender | 2,631.05 ms | 223.48 MiB | 2,118 | 83.7 KiB | 0/5 |

## Geometry and export

| Model | Independently measured agreement | Render silhouette overlap |
| --- | --- | ---: |
| Gothic arch | Both GLBs contain 38 closed pieces and a 2.400000 m opening measured 1 m above the floor. The envelope is 3.514 × 4.440 × 0.963 m in both. | 99.89% |
| Spur gear | Each GLB has 20 tooth peaks, a 27.500 mm tip diameter, a 5.000 mm bore and 5.000 mm thickness. The root section diameters differ by 0.00071 mm. | 99.68% |
| Through-pore scaffold | Each 30 × 24 × 12 mm GLB has 24 holes at its center plane and a 2.000 mm average hole diameter. Volumes agree to 0.00050 mm³ and both match the polygonal target, 7,750.031 mm³. | 100.00% |

The same-camera renders use the same neutral material per pair with flat shading. The arch retains the same silhouette, voussoir seams and overall trim. The gear displays slight tooth and root faceting differences at this view. The scaffold is visually identical at this angle. The percentages measure intersection over union of visible silhouette masks in one camera configuration. [Arch](../../public/assets/compare/arch-comparison.webp) · [Gear](../../public/assets/compare/gear-comparison.webp) · [Scaffold](../../public/assets/compare/scaffold-comparison.webp)

Blender imported all six exports and Cycles rendered them. The independent GLB reader measured watertight, consistently wound, positive-volume pieces after welding coincident positions. All repeated outputs had identical file hashes within each model and engine. These are mesh properties. Solid contact, structural behavior, fatigue, manufacturing and B-rep equivalence sit outside this comparison. The mechanical trial tests STEP separately.

The Sculta arch export preserves eight parent/group nodes and five material definitions. Thirty of its 34 stored GLB primitives carry `TEXCOORD_0`, with remaining groups using simple material shading. The Blender arch implementation has 38 flat nodes, three material definitions and carries no UV maps. Both gear and scaffold implementations carry intentionally plain materials. File sizes and triangle counts describe the exported assets under these choices and the engines' default serialization. Tessellation density, material data and mesh attribute differences all affect file size.

## Repeatability and editing

The result records contain every final invocation, output checksum and measured geometric feature. The comparison measures a fresh noninteractive process from spawn through GLB export with alternating engine order on one host. Blender receives `--threads 1` and both engines receive one-thread environment settings. A small C launcher measures each process with `wait4`, which avoids inflating the peak resident set with the Python validator's memory image. Render and validation time are outside the measured wall time. Other experiments were active in the same workspace.

Blender's separate in-process observations show median geometry construction of 14.23 ms for the arch, 93.58 ms for the gear and 333.90 ms for the scaffold. They include independent profile generation and mesh construction or Boolean subtraction. The Blender medians for geometry plus GLB serialization inside the app are 451.00, 431.54 and 697.62 ms. These numbers help estimate how a resident Blender worker could amortize application startup. A resident-worker comparison and a controlled agent-token A/B trial remain unmeasured.

Changing one source literal from 20 to 24 teeth preserved the gear module, enlarged the tip diameter to 32.5 mm, and retained a closed shell in both engines. Enlarging the scaffold's pores from 2.0 to 2.8 mm preserved all 24 through-pore loops and both models remained closed. The checked variants changed one Sculta literal or one exposed Blender script parameter per model. For opening-width edits in the arch, the Sculta asset's host-language generator or the independent Blender script is a better entry point than manually editing the expanded curve coordinates. The main Sculta arch source uses host-language generation and therefore includes that dependency when comparing authoring complexity.

The preflight archive preserves a missing validator dependency, five Blender arch regression invocations caused by an unimported vector type and a failed Blender render configuration caused by OpenImageDenoise being absent from this build. An initial Blender export also used the default meter interpretation for millimeter coordinates. The script now explicitly scales both millimeter designs to meters before GLB export. The batch's zero failures describe reruns of the corrected workflows. Blender reports an optional Draco library missing, with ordinary GLB exports succeeding.

## Reproduce

Use Linux, Blender 4.3.2, a C compiler and Sculta v0.4.6. Linux `ru_maxrss` is in KiB. Start in the repository root.

```bash
python -m pip install -r experiments/comparison/requirements.txt
python experiments/comparison/measure.py --sculta /absolute/path/to/forma --repeats 5
for model in arch gear scaffold; do
  blender --background --factory-startup --threads 4 --python-exit-code 1 \
    --python experiments/comparison/render_pair.py -- "$model" \
    "public/assets/compare/$model-sculta.glb" "public/assets/compare/$model-blender.glb" \
    experiments/comparison/results/renders
done
python experiments/comparison/panels.py experiments/comparison/results/renders public/assets/compare
python experiments/comparison/publish_summary.py
```

Machine-readable results are available in three files. [measurements.json](results/measurements.json) · [render-comparison.json](results/render-comparison.json) · [comparison-summary.json](../../public/assets/compare/comparison-summary.json)
