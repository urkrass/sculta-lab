#!/usr/bin/env python3
"""Generate game assets and benchmark the parametric architecture family on Linux."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import struct
import subprocess
import sys
import tempfile
import zipfile

from forms import gothic_arch, hammer, staff, workstation

HERE = Path(__file__).resolve().parent
ARCH = HERE.parent / "architecture"
ROOT = HERE.parent.parent
sys.path.insert(0, str(ARCH))
from settlements import SETTLEMENTS, apothecary, apothecary_interior, collision, parameter_record, settlement, single

GAME_ASSETS = {
    "staff": staff,
    "hammer": hammer,
    "hammer-lod": lambda: hammer("authored"),
    "hammer-qem": lambda: hammer("qem"),
    "workstation": workstation,
    "gothic-arch": gothic_arch,
    "apothecary": apothecary,
    "apothecary-interior": apothecary_interior,
    "gothic-arch-collision": lambda: collision("gothic-arch"),
    "apothecary-collision": lambda: collision("apothecary"),
}
SELECTED_SEEDS = frozenset((1, 15, 32, 48, 79))
VALIDATION_COLUMNS = [
    "nodes", "mesh_nodes", "unique_meshes", "materials", "uv_meshes",
    "draw_triangles", "unreferenced_meshes", "position_invalid",
    "normal_invalid", "uv_outside_unit_square", "bad_triangle_indices",
    "zero_area_triangles", "open_edges_after_position_weld",
    "nonmanifold_edges_after_position_weld",
]


def binary_glb(path):
    data = path.read_bytes()
    magic, version, expected_length, json_size, json_type = struct.unpack_from("<4sIIII", data)
    if (magic, version, expected_length, json_type) != (b"glTF", 2, len(data), 0x4E4F534A):
        raise ValueError(f"Invalid glTF 2.0 GLB header in {path}")
    document = json.loads(data[20:20 + json_size])
    bin_size, bin_type = struct.unpack_from("<II", data, 20 + json_size)
    binary = data[28 + json_size:]
    if bin_type != 0x004E4942 or bin_size != len(binary):
        raise ValueError(f"Invalid GLB BIN chunk in {path}")
    return document, binary


def accessor(document, binary, index):
    info = document["accessors"][index]
    view = document["bufferViews"][info["bufferView"]]
    component = {5121:"B", 5123:"H", 5125:"I", 5126:"f"}[info["componentType"]]
    dimension = {"SCALAR":1, "VEC2":2, "VEC3":3}[info["type"]]
    record = struct.Struct("<" + dimension * component)
    start = view.get("byteOffset", 0) + info.get("byteOffset", 0)
    stride = view.get("byteStride", record.size)
    end = start + stride*(info["count"]-1) + record.size
    if end > view.get("byteOffset", 0) + view["byteLength"] or end > len(binary):
        raise ValueError(f"Accessor {index} exceeds its buffer view")
    return [record.unpack_from(binary, start + stride*i) for i in range(info["count"])]


def inspect_glb(path, *, topology=True):
    document, binary = binary_glb(path)
    mesh_uses = Counter(node["mesh"] for node in document["nodes"] if "mesh" in node)
    metrics = dict.fromkeys(VALIDATION_COLUMNS, 0)
    metrics.update(bytes=path.stat().st_size, nodes=len(document["nodes"]),
                   mesh_nodes=sum(mesh_uses.values()), unique_meshes=len(document["meshes"]),
                   materials=len(document.get("materials", [])),
                   unreferenced_meshes=len(document["meshes"])-len(mesh_uses))
    for mesh_id, mesh in enumerate(document["meshes"]):
        edge_counts = Counter()
        has_uv = False
        for primitive in mesh["primitives"]:
            if primitive.get("mode", 4) != 4:
                raise ValueError("GLB primitive uses a non-triangle draw mode")
            attrs = primitive["attributes"]
            abc = [i for (i,) in accessor(document, binary, primitive["indices"])]
            positions = accessor(document, binary, attrs["POSITION"])
            if len(abc) % 3:
                raise ValueError("Triangle index count is not divisible by three")
            metrics["draw_triangles"] += len(abc)//3 * mesh_uses[mesh_id]
            metrics["bad_triangle_indices"] += sum(i>=len(positions) for i in abc)
            metrics["position_invalid"] += sum(not all(math.isfinite(x) for x in xyz) for xyz in positions)
            normals = accessor(document, binary, attrs["NORMAL"])
            if len(normals) != len(positions):
                raise ValueError("GLB normal and position counts differ")
            metrics["normal_invalid"] += sum(abs(math.hypot(*xyz)-1)>0.005 or not all(math.isfinite(x) for x in xyz)
                                             for xyz in normals)
            if "TEXCOORD_0" in attrs:
                has_uv = True
                uv = accessor(document, binary, attrs["TEXCOORD_0"])
                if len(uv) != len(positions):
                    raise ValueError("GLB UV and position counts differ")
                metrics["uv_outside_unit_square"] += sum(not all(-1e-5<=c<=1+1e-5 for c in pair) for pair in uv)
            if not topology or any(i>=len(positions) for i in abc):
                continue
            points = [tuple(round(v, 6) for v in xyz) for xyz in positions]
            for offset in range(0, len(abc), 3):
                a,b,c = (points[i] for i in abc[offset:offset+3])
                v = tuple(y-x for x,y in zip(a,b))
                w = tuple(y-x for x,y in zip(a,c))
                cross = (v[1]*w[2]-v[2]*w[1], v[2]*w[0]-v[0]*w[2], v[0]*w[1]-v[1]*w[0])
                metrics["zero_area_triangles"] += math.hypot(*cross) < 1e-12
                for edge in ((a,b),(b,c),(c,a)):
                    edge_counts[tuple(sorted(edge))] += 1
        metrics["open_edges_after_position_weld"] += sum(count == 1 for count in edge_counts.values())
        metrics["nonmanifold_edges_after_position_weld"] += sum(count > 2 for count in edge_counts.values())
        metrics["uv_meshes"] += int(has_uv)
    transforms = [{k:v for k,v in n.items() if k not in ("name","extras")} for n in document["nodes"]]
    shape = hashlib.sha256(binary + json.dumps(transforms,sort_keys=True).encode()).hexdigest()
    return metrics, shape


def run_native(cli, measure, script, *, glb=None, render=None, view="iso", size=1024):
    cmd = [cli, "eval", "--strict", "--scene", "--json", "--no-fs"]
    if glb:
        cmd += ["--out", str(glb)]
    if render:
        cmd += ["--render",str(render),"--view",view,"--size",str(size)]
    cmd.append(str(script))
    with tempfile.TemporaryDirectory(prefix="sculta-stage-") as measured:
        measurement=Path(measured)/"resources"
        proc=subprocess.run([str(measure),str(measurement),*cmd],capture_output=True,text=True)
        wall,rss=measurement.read_text().split()
        try:
            result=json.loads(proc.stdout)
        except json.JSONDecodeError:
            result={"ok":False,"stdout":proc.stdout}
        result["exit_code"]=proc.returncode
        result["peak_rss_kib"]=int(rss)
        result["wall_ms"]=round(float(wall),3)
        result["stderr"]=proc.stderr
    return result


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True)+"\n")


def run_asset(cli, measure, directory, name, source, *, view="iso"):
    directory.mkdir(parents=True,exist_ok=True)
    source_path = directory/f"{name}.forma"
    mesh = directory/f"{name}.glb"
    png = directory/f"{name}.png"
    source_path.write_text(source)
    result = run_native(cli,measure,source_path,glb=mesh,render=png,view=view)
    if result["ok"] and mesh.exists():
        metrics,_=inspect_glb(mesh)
        result["glb"]=metrics
    return result


def validation_row(seed,result,metrics,shape):
    return {"seed":seed, "kind":parameter_record(seed)["kind"], "ok":result["exit_code"]==0 and result.get("ok",False),
             "wall_ms":result["wall_ms"], "engine_ms":result.get("elapsed_ms"),
             "peak_rss_kib":result["peak_rss_kib"], "named_parts":len(result.get("parts",{})),
             "glb_bytes":metrics.get("bytes"), "unique_meshes":metrics.get("unique_meshes"),
             "mesh_nodes":metrics.get("mesh_nodes"), "draw_triangles":metrics.get("draw_triangles"),
             "open_edges":metrics.get("open_edges_after_position_weld"),
             "nonmanifold_edges":metrics.get("nonmanifold_edges_after_position_weld"),
             "shape_sha256":shape}


def zip_tree(root,destination):
    with zipfile.ZipFile(destination,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=7) as archive:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                archive.writestr(path.relative_to(root).as_posix(),path.read_bytes())


def benchmark(cli, measure, assets, count):
    rows=[]
    with tempfile.TemporaryDirectory(prefix="sculta-architecture-") as workspace:
        workspace=Path(workspace)
        for seed in range(count):
            name=f"building-{seed:03d}"
            directory=workspace/name
            directory.mkdir()
            form=directory/f"{name}.forma"
            mesh=directory/f"{name}.glb"
            render=directory/f"{name}.png"
            form.write_text(single(seed))
            dump(directory/"parameters.json",parameter_record(seed))
            result=run_native(cli,measure,form,glb=mesh)
            dump(directory/"eval.json",result)
            metrics,shape=({},None)
            if result.get("ok") and mesh.exists():
                metrics,shape=inspect_glb(mesh)
                dump(directory/"glb-validation.json",metrics)
                preview_result=run_native(cli,measure,form,render=render,size=1024 if seed in SELECTED_SEEDS else 320)
                dump(directory/"render.json",preview_result)
                if seed in SELECTED_SEEDS:
                    for path in (form,mesh,render):
                        (assets/path.name).write_bytes(path.read_bytes())
            rows.append(validation_row(seed,result,metrics,shape))
        zip_tree(workspace,assets/f"architecture-{count}-building-assets.zip")
    failures=[row["seed"] for row in rows if not row["ok"]]
    valid=[row for row in rows if row["ok"]]

    def summary(field):
        values=sorted(row[field] for row in valid if row[field] is not None)
        if not values:
            return None
        return {"min":values[0],"median":statistics.median(values),
                "p95":values[math.ceil(.95*len(values))-1],"max":values[-1]}

    report={
        "execution":"Serial fresh native process per asset. Lightweight C launcher measures monotonic fork-to-exit wall time and wait4 peak RSS. Strict full-scene eval and GLB export timed together. Separate 320/1024 px render excluded. Python setup and GLB byte inspection excluded.",
        "platform":{"system":platform.platform(),"cpu":platform.processor() or platform.machine(),"os_visible_cpus":os.cpu_count(),
                    "python":platform.python_version()},
        "cli":subprocess.check_output([cli,"--version"],text=True).strip(),
        "seeds":count,
        "failures":failures,
        "failure_rate":len(failures)/count,
        "unique_shape_signatures":len({r["shape_sha256"] for r in valid if r["shape_sha256"]}),
        "sum_wall_ms":round(sum(row["wall_ms"] for row in rows),3),
        "wall_ms":summary("wall_ms"), "engine_ms":summary("engine_ms"), "peak_rss_kib":summary("peak_rss_kib"),
        "mesh_nodes":summary("mesh_nodes"), "unique_meshes":summary("unique_meshes"),
        "draw_triangles":summary("draw_triangles"),"glb_bytes":summary("glb_bytes"),
        "open_edges":summary("open_edges"),"nonmanifold_edges":summary("nonmanifold_edges"),
    }
    dump(ARCH/"benchmark.json",report)
    with (ARCH/"benchmark.csv").open("w",newline="") as fp:
        writer=csv.DictWriter(fp,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (assets/"benchmark.csv").write_bytes((ARCH/"benchmark.csv").read_bytes())
    (assets/"benchmark.json").write_bytes((ARCH/"benchmark.json").read_bytes())
    return not failures


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sculta",default=os.environ.get("SCULTA","forma"))
    parser.add_argument("--count",type=int,default=100)
    args=parser.parse_args()
    if args.count<=0:
        parser.error("--count must be positive")
    if platform.system()!="Linux":
        parser.error("The harness records Linux wait4 peak RSS. Run it on Linux.")
    assets=ROOT/"public"/"assets"
    complete=True
    with tempfile.TemporaryDirectory(prefix="sculta-measure-") as workspace:
        measure=Path(workspace)/"measure"
        subprocess.run([os.environ.get("CC","cc"),"-O2","-Wall","-Wextra","-o",str(measure),str(HERE/"measure.c")],check=True)
        for models,directory,logs in [(GAME_ASSETS,assets/"game",HERE),
                                      ({name:lambda n=name:settlement(n) for name in SETTLEMENTS},assets/"architecture",ARCH)]:
            all_results={}
            for name,func in models.items():
                result=run_asset(args.sculta,measure,directory,name,func(),view="top" if name=="apothecary-interior" else "iso")
                all_results[name]=result
                complete &= result["exit_code"]==0 and result.get("ok",False)
                print(f"{name}: return {result['exit_code']}, {len(result.get('parts',{}))} named parts, {result['wall_ms']} ms with preview")
            dump(logs/"observations.json",all_results)
        complete &= benchmark(args.sculta,measure,assets/"architecture",args.count)
    return 0 if complete else 1


if __name__=="__main__":
    raise SystemExit(main())
