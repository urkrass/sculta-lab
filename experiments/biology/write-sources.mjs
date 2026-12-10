import { writeFile } from "node:fs/promises";
import { dna, cell, vascular, epithelium, makeRecipe, tortuousScaffold, foamScaffold } from "../../public/lab/models.mjs";

const models = {
  dna: dna(),
  cell: cell(),
  vascular: vascular({branching: 3}).source,
  epithelium: epithelium(),
  scaffold: makeRecipe("scaffold").source,
  "vascular-fusion": vascular({branching: 3}, true).source,
  "scaffold-tortuous": tortuousScaffold(),
  "scaffold-foam": foamScaffold(),
};

await Promise.all(Object.entries(models).map(([name, source]) =>
  writeFile(new URL("../../public/assets/biology/" + name + ".sculta", import.meta.url), source)));
