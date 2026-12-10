# C · Biological geometry

This lab authored anatomical illustrations and acellular scaffold forms. It used JavaScript for numerical paths and profiles, Sculta-Pipe for all mesh construction, and the native CLI for the studio renders and GLB exports.

| Asset | GLB nodes / unique meshes | Instantiated triangles | Construction and limitations |
| --- | ---: | ---: | --- |
| B-DNA | 46 / 6 | 6,008 | Two right-handed, phase-offset backbone tubes and 22 paired base rungs. |
| Animal cell | 30 / 13 | 12,108 | Lofted cutaway and individually named nucleus, nucleolus, ER, Golgi, mitochondria, cristae and vesicles. Organelle positions and sizes are illustrative. |
| Vascular cast | 15 / 8 | 2,068 | Tapered parallel-transport sweeps on a deterministic binary branching tree. Separate capped branches act as a visual assembly. |
| Fused vascular cast | 1 / 1 | 2,528 | Strict union of the trunk and 14 branches succeeded as one connected genus-zero solid. It visualizes the cast volume without a wall and lumen. |
| Epithelial sheet | 61 / 32 | 16,292 | 30 clipped Voronoi cells with independently lofted bodies and raised nucleus marks. The small cell gaps and exposed nuclei support visual identification. |
| Perforated scaffold | 1 / 1 | 2,050 | 24 straight polygonal Z ports in a 30 × 24 × 12 mm block. Genus 24, with 25 section loops at midheight. |
| Tortuous scaffold | 1 / 1 | 3,022 | The baseline plus two curved intersecting lateral channels. Genus 35, with 24 section loops at midheight. |
| Lobed porous scaffold | 1 / 1 | 5,774 | Irregular loft cut with 22 curved channels along three axes. One connected solid, genus 55. |

The DNA model uses a 0.34 nm-equivalent rise and approximately 10.5 pairs per turn. Its two strand phases are separated by 135° and 225° at a matched axial height, giving unequal grooves. This phase convention exaggerates groove contrast for viewing. Numerical dimensions in the GLB are display units. The part names encode complementary base identities. The reference describes B-DNA as right-handed and having unequal grooves. [DNA: Alternative Conformations and Biology](https://www.ncbi.nlm.nih.gov/books/NBK6545/)

The simple scaffold has 10.30057% nominal pore volume and a measured 7,750.031 mm³ solid volume from 8,640 mm³ gross. The lateral-channel variant has a measured 7,577.033 mm³ solid volume, corresponding to 12.303% porosity. Genus counts through-handles in the material and should not be read as a number of independent pores. The scaffold forms are educational geometry and have no measured transport, mechanical or manufacturing performance.

## Reproduce and inspect

From the lab root, run `SCULTA_CLI=/path/to/forma bash experiments/biology/run-native.sh`. This saves editable sources, GLBs and studio PNGs under `public/assets/biology`, with CLI observations and section queries beside this note. `audit-glb.mjs` parses positions and indices directly, welds coincident positions within each exported mesh and counts edge valence and winding. All eight exports had zero non-two-valence edges and zero inconsistent winding edges in the audited individual meshes. The audit does not evaluate biological fidelity, intersections between separate named parts, or general self-intersection. Mesh sharing accounts for the distinction between unique and instantiated triangles.

## Patterns and failures

- Build smooth ribbons and curved branches from moderate point counts, small section profiles and overlaps where a solid union is intended. Qualify any anatomical illustration as an abstraction. Keep renderable separated components for fallback when a fusion fails.
- The native release rejected the documented named `rings` argument on `sphere`. The final sources use `segs` while retained `*-rings-keyword.sculta` files show the mismatch.
- The native release rejected the first mitochondrial zigzag because adjacent miter joints intersected. Reducing the radius and smoothing the folds produced strict-valid geometry. The failing input and error are preserved as `cell-tight-cristae.*`.
- Use `--scene` to retain every named part in GLB. Repeated meshes can be instanced through different nodes. For a device or student headset, measure draw calls and frame time in the actual viewer and use instancing or merged batches where individual parts do not need interaction.
- Use Sculta for editable schematic layouts, model families and geometry exercises. Use structure-derived or image-segmented geometry when fine molecular or histological morphology is a learning objective.

