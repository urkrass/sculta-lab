# UV parity probe

The initial strict fixture assigned named materials and nested groups without calling `unwrap`. The exported native GLB declared geometry and materials, but its first primitive did not declare `TEXCOORD_0`. The first runner assertion therefore failed before the WASM trial. The revised fixture calls `unwrap()` explicitly on each part; the runner checks the exported attribute independently in both builds.

A base color material works without UV coordinates. For a texture pipeline, inspect the exported `TEXCOORD_0` attribute and the UV map itself.
