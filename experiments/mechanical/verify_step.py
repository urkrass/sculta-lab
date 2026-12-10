#!/usr/bin/env python3
"""Independently load the Sculta STEP and report Open CASCADE solid validity."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from OCP.BRep import BRep_Tool
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SHELL, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


def subshapes(shape, kind):
    explorer = TopExp_Explorer(shape, kind)
    while explorer.More():
        yield explorer.Current()
        explorer.Next()


def inspect(path):
    exchange = Counter(re.findall(
        r"^#\d+\s*=\s*([A-Z_]+)\(", path.read_text(), re.MULTILINE
    ))
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        return {"read_ok": False}
    roots = reader.NbRootsForTransfer()
    transferred = reader.TransferRoots()
    shape = reader.OneShape()
    solids = []
    for n, candidate in enumerate(subshapes(shape, TopAbs_SOLID), 1):
        solid = TopoDS.Solid_s(candidate)
        properties = GProp_GProps()
        BRepGProp.VolumeProperties_s(solid, properties)
        centroid = properties.CentreOfMass()
        shells = list(subshapes(solid, TopAbs_SHELL))
        solids.append({
            "index": n,
            "valid": BRepCheck_Analyzer(solid).IsValid(),
            "closed_shells": sum(BRep_Tool.IsClosed_s(shell) for shell in shells),
            "shell_count": len(shells),
            "face_count": sum(1 for _ in subshapes(solid, TopAbs_FACE)),
            "volume_mm3": round(properties.Mass(), 9),
            "centroid_mm": [round(x, 7) for x in centroid.Coord()],
        })
    return {
        "read_ok": True,
        "roots": roots,
        "transferred_roots": transferred,
        "assembly_valid": BRepCheck_Analyzer(shape).IsValid(),
        "solids": len(solids),
        "valid_solids": sum(
            s["valid"] and s["shell_count"] == s["closed_shells"] and s["volume_mm3"] > 0
            for s in solids
        ),
        "surface_entities": {
            name: exchange[name]
            for name in (
                "PLANE", "CYLINDRICAL_SURFACE", "CONICAL_SURFACE",
                "SPHERICAL_SURFACE", "TOROIDAL_SURFACE", "B_SPLINE_SURFACE_WITH_KNOTS",
            )
        },
        "records": solids,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=Path)
    parser.add_argument("--expected-solids", type=int, default=27)
    args = parser.parse_args()
    report = inspect(args.step)
    print(json.dumps(report, indent=2))
    if report.get("valid_solids") != args.expected_solids or not report.get("assembly_valid"):
        raise SystemExit(1)
