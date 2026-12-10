"""Combine measured results and GLB structural checks for the exhibition."""

import json
import struct

from measure import HERE, ROOT


def glb_metadata(path):
    with path.open("rb") as file:
        header = file.read(12)
        magic, version, _ = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2:
            raise ValueError(f"Expected GLB 2.0 at {path}")
        length, chunk = struct.unpack("<I4s", file.read(8))
        if chunk != b"JSON":
            raise ValueError(f"Expected GLB JSON chunk at {path}")
        detail = json.loads(file.read(length))
    primitives = [primitive for mesh in detail["meshes"] for primitive in mesh["primitives"]]
    return {
        "nodes": len(detail["nodes"]),
        "materials": len(detail.get("materials", [])),
        "primitives": len(primitives),
        "primitives_with_uv": sum("TEXCOORD_0" in item["attributes"] for item in primitives),
        "primitives_with_normals": sum("NORMAL" in item["attributes"] for item in primitives),
    }


def main():
    results = HERE / "results"
    public = ROOT / "public" / "assets" / "compare"
    records = json.loads((results / "measurements.json").read_text())
    silhouette = json.loads((results / "render-comparison.json").read_text())
    models = {}
    for name, record in records["objects"].items():
        models[name] = {
            **record["summary"],
            "silhouette_iou": silhouette["silhouette_iou"][name],
            "source": record["sculta_source"],
        }
        for engine in ("sculta", "blender"):
            models[name][engine]["gltf_metadata"] = glb_metadata(public / f"{name}-{engine}.glb")
    metadata = {key: records[key] for key in ("system", "cpu", "sculta", "blender", "repeat_count", "method")}
    destination = public / "comparison-summary.json"
    destination.write_text(json.dumps({**metadata, "objects": models}, indent=2) + "\n")


if __name__ == "__main__":
    main()
