#!/usr/bin/env python3
"""Read the actual GLB and test mesh integrity and gear motion in mm."""
import argparse
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path

from shapely import affinity, union_all
from shapely.geometry import Polygon


COMPONENT = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}


def read_glb(path):
    with path.open("rb") as file:
        magic, version, _, header_len, marker = struct.unpack("<5I", file.read(20))
        if (magic, version, marker) != (0x46546C67, 2, 0x4E4F534A):
            raise ValueError(f"{path} is missing a glTF v2 JSON chunk")
        document = json.loads(file.read(header_len))
        data_len, marker = struct.unpack("<2I", file.read(8))
        if marker != 0x004E4942:
            raise ValueError(f"{path} is missing a binary buffer")
        return document, file.read(data_len)


def value_block(document, data, accessor_index):
    accessor = document["accessors"][accessor_index]
    view = document["bufferViews"][accessor["bufferView"]]
    value = struct.Struct("<" + COMPONENT[accessor["componentType"]] * WIDTH[accessor["type"]])
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", value.size)
    return [
        value.unpack_from(data, offset + i * stride)
        for i in range(accessor["count"])
    ]


def scene_meshes(document, data):
    def visit(index, inherited):
        node = document["nodes"][index]
        if "matrix" in node:
            raise ValueError("Matrix nodes require a matrix transformation.")
        tx, ty, tz = node.get("translation", [0, 0, 0])
        sx, sy, sz = node.get("scale", [1, 1, 1])
        qx, qy, qz, qw = node.get("rotation", [0, 0, 0, 1])

        def transform(point):
            x, y, z = point[0] * sx, point[1] * sy, point[2] * sz
            dx, dy, dz = 2 * (qy*z - qz*y), 2 * (qz*x - qx*z), 2 * (qx*y - qy*x)
            return inherited((
                tx + x + qw * dx + qy * dz - qz * dy,
                ty + y + qw * dy + qz * dx - qx * dz,
                tz + z + qw * dz + qx * dy - qy * dx,
            ))
        if "mesh" in node:
            triangles = []
            for primitive in document["meshes"][node["mesh"]]["primitives"]:
                positions = value_block(document, data, primitive["attributes"]["POSITION"])
                points = []
                for point in positions:
                    x, y, z = transform(point)
                    points.append(tuple(round(v * 1000, 5) for v in (x, -z, y)))
                indices = [i for (i,) in value_block(document, data, primitive["indices"])]
                if primitive.get("mode", 4) != 4 or len(indices) % 3:
                    raise ValueError("Unexpected primitive mode or index buffer")
                triangles.extend(tuple(points[i] for i in indices[k:k + 3])
                                 for k in range(0, len(indices), 3))
            yield node["name"], triangles
        for child in node.get("children", []):
            yield from visit(child, transform)

    for root in document["scenes"][document.get("scene", 0)]["nodes"]:
        yield from visit(root, lambda point: point)


def check_triangles(triangles):
    if not triangles:
        raise ValueError("Mesh has no triangles")
    points = set().union(*map(set, triangles))
    undirected = Counter()
    orientation = defaultdict(int)
    signed_volume = 0.0
    degenerate = 0
    min_xyz = [min(p[i] for p in points) for i in range(3)]
    max_xyz = [max(p[i] for p in points) for i in range(3)]
    for a, b, c in triangles:
        det = (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
        signed_volume += det / 6
        if len({a, b, c}) != 3:
            degenerate += 1
        for p, q in ((a, b), (b, c), (c, a)):
            edge = (p, q) if p <= q else (q, p)
            undirected[edge] += 1
            orientation[edge] += 1 if p <= q else -1
    return {
        "triangles": len(triangles),
        "welded_vertices": len(points),
        "boundary_edges": sum(v == 1 for v in undirected.values()),
        "nonmanifold_edges": sum(v > 2 for v in undirected.values()),
        "winding_conflicts": sum(v == 2 and orientation[e] != 0 for e, v in undirected.items()),
        "collapsed_triangles": degenerate,
        "signed_volume_mm3": round(signed_volume, 7),
        "bounds_mm": [min_xyz, max_xyz],
    }


def top_footprint(triangles):
    height = max(point[2] for tri in triangles for point in tri)
    pieces = [
        Polygon([(x, y) for x, y, _ in triangle])
        for triangle in triangles
        if all(abs(z - height) < 1e-4 for _, _, z in triangle)
    ]
    polygon = union_all(pieces, grid_size=1e-5)
    if polygon.geom_type != "Polygon" or not polygon.is_valid:
        raise ValueError("Exported gear top faces did not resolve to one valid polygon")
    return polygon


def sweep(pinion, wheel, samples=181):
    results = []
    for index in range(samples):
        angle = 18 * index / (samples - 1)
        a = affinity.rotate(pinion, angle, origin=(0, 0))
        b = affinity.rotate(wheel, -20 * angle / 32, origin=(32.5, 0))
        overlap = a.intersection(b).area
        results.append({
            "pinion_degrees": angle,
            "wheel_degrees_relative": -20 * angle / 32,
            "intersecting_area_mm2": round(overlap, 9),
            "clearance_mm": round(a.distance(b), 9),
        })
    return {
        "interval_degrees": 18,
        "samples": samples,
        "minimum_clearance_mm": min(row["clearance_mm"] for row in results),
        "maximum_intersection_area_mm2": max(row["intersecting_area_mm2"] for row in results),
        "samples_with_overlap": sum(row["intersecting_area_mm2"] > 1e-7 for row in results),
        "rows": results,
    }


def inspect_stl(path):
    data = path.read_bytes()
    triangle_count, = struct.unpack_from("<I", data, 80)
    face = struct.Struct("<12fH")
    if len(data) != 84 + triangle_count * face.size:
        raise ValueError("Binary STL size does not match its triangle count")
    triangles = []
    for at in range(84, len(data), face.size):
        row = face.unpack_from(data, at)
        triangles.append(tuple(tuple(round(x, 5) for x in row[i:i+3])
                               for i in range(3, 12, 3)))
    return {"format": "binary STL", "mesh": check_triangles(triangles)}


def inspect(path):
    if path.suffix.lower() == ".stl":
        return inspect_stl(path)
    document, data = read_glb(path)
    meshes = dict(scene_meshes(document, data))
    parts = {name: check_triangles(m) for name, m in meshes.items()}
    report = {
        "meshes": len(parts),
        "material_extensions": document.get("extensionsUsed", []),
        "materials": document.get("materials", []),
        "parts": parts,
    }
    if "pinion" in parts and "wheel" in parts:
        report["gear_sweep"] = sweep(top_footprint(meshes["pinion"]), top_footprint(meshes["wheel"]))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    args = parser.parse_args()
    report = inspect(args.mesh)
    print(json.dumps(report, indent=2))
