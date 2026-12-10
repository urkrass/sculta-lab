"""Render both exported GLBs with one camera, scale, and lighting setup."""

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector


DIRECTIONS = {"arch": (0.88, -3.5, 1.35), "gear": (1.1, -1.4, 2.9), "scaffold": (1.65, -2.2, 2.7)}
COLORS = {"arch": (0.44, 0.32, 0.20), "gear": (0.47, 0.27, 0.11), "scaffold": (0.55, 0.66, 0.60)}


def track(target, obj):
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, xyz, power, color, size):
    light = bpy.data.lights.new(name, "AREA")
    light.energy = power
    light.shape = "DISK"
    light.size = size
    light.color = color
    obj = bpy.data.objects.new(name, light)
    obj.location = xyz
    bpy.context.collection.objects.link(obj)
    track(Vector(), obj)


def imported_meshes(path):
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [obj for obj in bpy.context.selected_objects if obj.type == "MESH"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("object", choices=DIRECTIONS)
    parser.add_argument("sculta", type=Path)
    parser.add_argument("blender", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    groups = {name: imported_meshes(path) for name, path in (
        ("sculta", args.sculta), ("blender", args.blender)
    )}
    vertices = [
        obj.matrix_world @ Vector(corner)
        for group in groups.values() for obj in group for corner in obj.bound_box
    ]
    center = Vector([(min(v[i] for v in vertices) + max(v[i] for v in vertices)) / 2 for i in range(3)])
    scale = max(max(v[i] for v in vertices) - min(v[i] for v in vertices) for i in range(3))

    surface = bpy.data.materials.new("Shared inspection material")
    surface.use_nodes = True
    shader = surface.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*COLORS[args.object], 1)
    shader.inputs["Roughness"].default_value = 0.44
    if args.object == "gear":
        shader.inputs["Metallic"].default_value = 0.45

    for group in groups.values():
        poses = [(obj, obj.matrix_world.copy()) for obj in group]
        for obj, matrix in poses:
            obj.parent = None
            matrix.translation -= center
            matrix.translation /= scale
            obj.matrix_world = matrix
            obj.scale /= scale
            obj.data.materials.clear()
            obj.data.materials.append(surface)
            for polygon in obj.data.polygons:
                polygon.material_index = 0
                polygon.use_smooth = False

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 5
    scene.render.resolution_x = 760
    scene.render.resolution_y = 630
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.18, 0.22, 0.28, 1)
    scene.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.4

    camera_data = bpy.data.cameras.new("Shared camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 1.66
    camera = bpy.data.objects.new("Shared camera", camera_data)
    bpy.context.collection.objects.link(camera)
    camera.location = Vector(DIRECTIONS[args.object]).normalized() * 4
    track(Vector(), camera)
    scene.camera = camera

    area("Key", (1.0, -1.4, 2.1), 184, (1, 0.85, 0.63), 1.8)
    area("Fill", (-1.5, -1.5, 0.7), 106, (0.57, 0.76, 1), 2)
    area("Rim", (0.45, 1.8, 1.2), 213, (0.67, 0.91, 1), 1)

    args.output.mkdir(parents=True, exist_ok=True)
    for name in groups:
        for group_name, group in groups.items():
            for obj in group:
                obj.hide_render = group_name != name
        scene.render.filepath = str(args.output / f"{args.object}-{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
