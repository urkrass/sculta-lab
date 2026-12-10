import { readFile, writeFile } from "node:fs/promises";

function binaryGlTF(bytes) {
  if (bytes.toString("ascii", 0, 4) !== "glTF" || bytes.readUInt32LE(4) !== 2) {
    throw new Error("Expected a version 2 GLB.");
  }
  const jsonSize = bytes.readUInt32LE(12);
  const gltf = JSON.parse(bytes.toString("utf8", 20, 20 + jsonSize));
  return {gltf, bin: bytes.subarray(28 + jsonSize)};
}

function extract(gltf, bin, accessorIndex, lengths) {
  const acc = gltf.accessors[accessorIndex];
  if (!lengths.includes(acc.type) || acc.sparse) throw new Error("Unexpected accession type.");
  const buffer = gltf.bufferViews[acc.bufferView];
  const base = (buffer.byteOffset || 0) + (acc.byteOffset || 0);
  const type = {5121: ["readUInt8", 1], 5123: ["readUInt16LE", 2], 5125: ["readUInt32LE", 4], 5126: ["readFloatLE", 4]}[acc.componentType];
  if (!type) throw new Error("Unsupported GLB component type.");
  const [method, bytes] = type;
  const fields = acc.type === "VEC3" ? 3 : 1;
  const stride = buffer.byteStride || fields * bytes;
  return Array.from({length: acc.count}, (_, item) =>
    Array.from({length: fields}, (_, field) => bin[method](base + item * stride + field * bytes)));
}

function auditMesh(gltf, bin, mesh) {
  let triangles = 0;
  const edges = new Map();
  const coordinates = new Map();
  const limits = [Infinity, -Infinity, Infinity, -Infinity, Infinity, -Infinity];
  let signedVolume = 0;
  let degenerateTrianglesAtRoundedPositions = 0;
  for (const primitive of mesh.primitives) {
    const positions = extract(gltf, bin, primitive.attributes.POSITION, ["VEC3"]);
    const ind = extract(gltf, bin, primitive.indices, ["SCALAR"]).flat();
    const eps = Math.max(1e-12, 1e-8 * Math.max(...positions.flat().map(Math.abs)));
    const ids = positions.map((value) => {
      const key = value.map(x => Math.round(x / eps)).join(",");
      const id = coordinates.get(key) ?? coordinates.size;
      coordinates.set(key, id);
      value.forEach((x, i) => {
        limits[i * 2] = Math.min(limits[i * 2], x);
        limits[i * 2 + 1] = Math.max(limits[i * 2 + 1], x);
      });
      return id;
    });
    for (let i = 0; i < ind.length; i += 3) {
      const indices = ind.slice(i, i + 3);
      const [a, b, c] = indices.map(index => ids[index]);
      const [p, q, r] = indices.map(index => positions[index]);
      if (a === b || b === c || c === a) degenerateTrianglesAtRoundedPositions++;
      for (const [v, w] of [[a, b], [b, c], [c, a]]) {
        const key = v < w ? v + ":" + w : w + ":" + v;
        const val = edges.get(key) ?? {count: 0, direction: 0};
        val.count++;
        val.direction += v < w ? 1 : -1;
        edges.set(key, val);
      }
      signedVolume += (p[0] * (q[1] * r[2] - q[2] * r[1]) + p[1] * (q[2] * r[0] - q[0] * r[2]) + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6;
      triangles++;
    }
  }
  const valences = Array.from(edges.values());
  const nonTwoValenceEdges = valences.filter(edge => edge.count !== 2).length;
  return {
    name: mesh.name ?? null, triangles, bounds: limits, vertices: coordinates.size,
    signedVolumeM3: signedVolume, nonTwoValenceEdges, degenerateTrianglesAtRoundedPositions,
    inconsistentWindingEdges: valences.filter(edge => edge.count === 2 && edge.direction !== 0).length,
  };
}

const names = ["dna", "cell", "vascular", "epithelium", "scaffold", "vascular-fusion", "scaffold-tortuous", "scaffold-foam"];
const results = {};
for (const name of names) {
  const bytes = await readFile(new URL("../../public/assets/biology/" + name + ".glb", import.meta.url));
  const {gltf, bin} = binaryGlTF(bytes);
  const meshes = gltf.meshes.map(mesh => auditMesh(gltf, bin, mesh));
  const meshNodes = gltf.nodes.filter(node => node.mesh !== undefined);
  results[name] = {
    bytes: bytes.length, meshNodes: meshNodes.length, uniqueMeshes: meshes.length,
    instantiatedTriangles: meshNodes.reduce((sum, node) => sum + meshes[node.mesh].triangles, 0), meshes,
    totals: Object.fromEntries(["triangles", "nonTwoValenceEdges", "degenerateTrianglesAtRoundedPositions", "inconsistentWindingEdges"].map(key => [key, meshes.reduce((sum, item) => sum + item[key], 0)])),
  };
}
await writeFile(new URL("./glb-audit.json", import.meta.url), JSON.stringify(results, null, 2) + "\n");
