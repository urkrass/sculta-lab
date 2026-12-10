# Can Sculta drive an autonomous 3D pipeline?

**Use Sculta as a fast geometry stage for bounded asset families. Promote outputs only after independent checks.** A single named, parameterized script is useful for reruns, agent edits and reviews. Sculta does not replace the reference data, target renderer, established CAD validator or independent game-engine collision tests.

| Domain | Strongest observed result | Required checks before reuse |
| --- | --- | --- |
| Wandering Alchemist | Named props, material groups, UV attributes, simplified collision assets and building variants load as GLB. | Atlas or authored UV work for hand-painted assets, mobile draw-call budgets, room navigation and physics integration. |
| Stroschein project | The dropper’s transparent hollow forms, narrow pipette channel, separate parts and physical section are editable and exportable. OCCT accepted the three STEP solids. | Document the exact source and hypothesized dimensions separately. Acquire scaled images or a measured specimen for any dimensional historical claim. |
| Genera scientific visualization | A connected branching cast and a lobed scaffold with curved pores can be produced from source without a DCC mesh stage. | Use reference geometry and analytical criteria for measurements. Connected display meshes alone do not establish flow, tissue behaviour or manufacturing feasibility. |
| IB teaching software | Browser-only parameter updates and source download work from a static server. The geometry recipes can be reused in lessons on grooves, porosity and branching. | Label schematic scale and assumptions. Give costly sliders a debounce, validate on student hardware and provide accessible alternatives. |
| Mechanical drafts | The 27-solid STEP assembly passed independent OCCT validation. The gear and coarse-thread motion sweeps passed selected geometric poses. | Run interference checks on mating axes and target units. Add manufacturing fits, materials, loads and physical validation when relevant. |

## Evidence with implications for automation

- **Strict mesh checks are useful and incomplete.** One 100 nm nominal-wall case passed but yielded 2.8333 mm³ against a 5.0 mm³ ideal volume, an error of about 43%. A separate 1 µm case failed. Do not infer a general minimum wall thickness from either result. Dense intersecting cuts also produced a closed export containing many separate components.
- **Transactions confine certain failures.** Both MCP variants completed 120 incremental edits. The rejected strict edit and malformed edit preserved a previously exported GLB, and explicit checkpoint rollback restored the exact baseline. Files already emitted to disk remain separate from in-memory transaction state.
- **Small fresh jobs favor the native CLI on this machine.** For the Gothic arch, gear and 24-pore scaffold, the three native medians were 11–131 ms compared with 2.3–2.6 s for Blender, including fresh startup and GLB export. All 30 final runs passed checks. No resident-process or model API token telemetry was captured. Source size, MCP schema counts and total billed agent tokens answer different questions.
- **The browser adds latency and GPU constraints.** Across 48 mixed runs and 14 boundary runs the WASM worker generated usable GLBs. Warm medians ranged from 11.2 to 130.8 ms across the four recipes and the cold scaffold was 511.6 ms. The frame benchmark used software WebGL. Test deployed performance on target hardware before setting a budget.
- **Version parity needs evidence.** Similar CLI artefacts can differ in underlying engine revision. The native and npm MCP inspectors reported different estimated median wall thickness for the same fixture even though matching CLI geometry passed independent invariants.
- **Companions benefit from explicit contracts.** Hullyeah, BoneDry and Jolteon ran in a selected pipeline with a scoped adapter. The strict rig export initially rejected collisions and closure. The accepted clip bypasses one swept-collision gate and needs review for possible contact. RootCause was unavailable in this test. The exhibition environment was generated in Sculta.

## Production acceptance loop

1. Compile a versioned geometry recipe with typed inputs, named outputs and expected invariants.
2. Run strict evaluation in a bounded subprocess or worker. Capture the build identity, code, timings, diagnostics and failed inputs.
3. Re-import using an independent tool. Assert counts, units, dimensions, tolerance and topology for that asset. Use a physical reference or analytical expectation where available.
4. Render with the final engine and exercise the intended view, animation, cutaway or collision path. Keep the last accepted output until its replacement passes.
5. Save the export, source, harness, checks, provenance and dependency notices together.

Sculta earned a trial role in this loop. More robust organic mesh authoring, highly constrained thin geometry, export requirements that need editable analytic surfaces, and proprietary browser integration each merit a different decision.
