# B · Stroschein’s ophthalmic drop bottle

A source-based reconstruction of the instrument shown by L. Webster Fox in 1894. The experiment evaluates whether Sculta can build a nested thin-walled glass assembly with a small through-channel and export it intact for browser inspection.

## Evidence and modelling choices

| Feature | Basis |
| --- | --- |
| Rounded, thin-glass flask, seated pipette with two expansions, central channel, detachable rubber nipple | Described by Fox in the text accompanying Fig. 7. |
| Overall silhouette, lower tip inside the flask, upper bulb above the lip | Read from Fig. 7. The drawing has no working scale. |
| Exact internal and external curves, wall thickness, glass composition and tint, rubber color, absolute dimensions, and clearance between pieces | Model assumptions. The diagram informed the proportions. No surviving specimen was measured. |
| Lettering on the glass | Fig. 7 shows an inscription across the vessel. The model leaves the surface unlabeled because the lettering process and its presence on a specific surviving specimen are unverified. |
| Catalog identity | Wurach later listed ophthalmic drop bottles by Stroschein with and without lettering. The entries for Mohr, Abelsdorff and Wurach appear separately. The later listing establishes that the names designate distinct catalog offerings. |

Primary reference: L. Webster Fox, *History of the Drop-Bottle*, *Ophthalmic Record*, May 1894 reprint, printed p. 6, Fig. 7. [National Library of Medicine scan, PDF p. 8](https://digirepo.nlm.nih.gov/ext/dw/101765315/PDF/101765315.pdf#page=8).

Additional reference: Reinhold Wurach, *Instrumente und Apparate für das Auge*, Hauptkatalog Nr. 4, circa 1930, viewer p. 147, nos. 2094–2095. [Conservatoire national des arts et métiers catalog page](https://cnum.cnam.fr/pgi/sresrech.php?M9978/0149=).

## Results

The intact, exploded and half-cut variants each contain three watertight component meshes. Independent inspection welded duplicate export vertices at 0.00001 mm and found zero boundary edges, branches on edges or winding conflicts in all nine meshes. The intact GLB carried `KHR_materials_transmission` and `KHR_materials_ior`; the section variant uses opaque colors to separate material walls from cavities. Open CASCADE independently read the STEP export as three closed, valid solids. The file uses 118 conical surfaces to approximate the drawn curvatures alongside four cylindrical surfaces and six planes.

| Model quantity | Result |
| --- | ---: |
| Overall assembled height | 99.4 mm |
| Flask's maximum outer diameter | 47.4 mm |
| Base thickness along the axis | 1.9 mm |
| Wall's radial thickness at the widest station | 1.15 mm |
| Minimum modeled diameter of the pipette channel | 0.84 mm |
| Flask–pipette minimum 3D separation | 0.1627 mm |
| Pipette–nipple minimum 3D separation | 0.1576 mm |

The npm WASM CLI and the native CLI both generated the same dimensions, welded topology and signed volume in the exported GLB under this audit. The files have distinct SHA-256 hashes, and two linear RGB blue channels differ by one 32-bit floating-point step. This geometry matches within the measured resolution. Byte-for-byte stability across runtimes would need an additional canonicalization step.

The flask section produced one loop across the solid base and two through the body or neck. All three sampled pipette sections returned two loops, and the complete pipette has genus 1. Together with the modeled closed annular meridian, these results verify an open axial tunnel. The first fit left only 0.0041 mm between the pipette collar and vessel lip. Lifting and easing the modeled seat increased clearance. No liquid flow or sealing performance was measured.

The native preview preserves the visible hollow silhouettes and component placement. Its glass uses an approximation. The Blender studio image lights the same exported meshes using refractive shaders without remodelling them. The first Blender render with denoising enabled failed because the installed build omitted OpenImageDenoise. The successful configuration uses adaptive Cycles sampling without denoising.

## Reproduce

Set `SCULTA_BIN` to the v0.4.6 native `forma` executable. Run `experiments/history/generate.sh` from the checkout. The scripts in [the asset directory](../../public/assets/history/) are complete standalone Sculta sources, including the exploded and cross-section variants.

```sh
SCULTA_BIN=../sculta-toolchain/forma experiments/history/generate.sh
python experiments/mechanical/verify_mesh.py public/assets/history/dropper-section.glb
sculta eval --strict --scene --json --out experiments/history/dropper.wasm.glb experiments/history/dropper.sculta
python experiments/mechanical/verify_step.py --expected-solids 3 public/assets/history/dropper.step
blender -b -t 6 -P experiments/history/render_studio.py -- public/assets/history/dropper.glb public/assets/history/dropper-studio.png
```
