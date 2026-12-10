"""Studio-light Sculta's exported glass without editing the modeled geometry.

blender -b -t 6 -P experiments/history/render_studio.py -- \
  public/assets/history/dropper.glb public/assets/history/dropper-studio.png
"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def track(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def surface(name, color, roughness):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    return material, shader


def glass(name, color):
    material, shader = surface(name, color, 0.075)
    shader.inputs["Transmission Weight"].default_value = 1.0
    shader.inputs["IOR"].default_value = 1.49
    return material


def rubber():
    material, shader = surface("Period rubber study", (0.075, 0.031, 0.018), 0.45)
    shader.inputs["Coat Weight"].default_value = 0.10
    shader.inputs["Coat Roughness"].default_value = 0.31
    nodes = material.node_tree.nodes
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 80
    noise.inputs["Detail"].default_value = 3
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.19
    bump.inputs["Distance"].default_value = 0.00005
    material.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    material.node_tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def area(name, position, target, power, color, width, height):
    scene = bpy.context.scene
    light = bpy.data.lights.new(name, "AREA")
    light.shape = "RECTANGLE"
    light.size = width
    light.size_y = height
    light.energy = power
    light.color = color
    obj = bpy.data.objects.new(name, light)
    scene.collection.objects.link(obj)
    obj.location = position
    track(obj, target)
    return obj


def render(source, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    imported = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    section = "section" in source.stem
    for obj in imported:
        name = obj.name.lower()
        if name.startswith("nipple"):
            obj.data.materials.clear()
            obj.data.materials.append(rubber())
        elif not section:
            obj.data.materials.clear()
            tint = (0.92, 0.995, 0.97) if name.startswith("flask") else (0.94, 0.98, 0.992)
            obj.data.materials.append(glass("Softly tinted optical glass", tint))

    zmax = max((obj.matrix_world @ Vector(p)).z for obj in imported for p in obj.bound_box)
    middle = zmax * 0.51
    basic_target = (0, 0, middle)
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=20.0, location=(0, 0, -0.0008))
    ground, _ = surface("Deep green display surface", (0.017, 0.041, 0.038), 0.41)
    bpy.context.object.data.materials.append(ground)

    bpy.ops.object.camera_add(location=(0.14 if section else 0.075, -0.43, middle + 0.045))
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = zmax * 1.19
    track(scene.camera, basic_target)

    area("Warm long softbox", (-0.10, -0.06, middle + 0.025), basic_target, 1.20,
         (1.0, 0.89, 0.72), 0.044, max(0.16, zmax * 1.2))
    area("Cool strip", (0.085, 0.015, middle + 0.012), basic_target, 1.45,
         (0.63, 0.88, 1.0), 0.027, max(0.14, zmax * 1.15))
    area("Soft backlight", (-0.023, 0.11, middle + 0.025), basic_target, 2.00,
         (0.73, 0.85, 0.88), 0.13, 0.15)
    area("Top diffuser", (0.012, -0.045, zmax + 0.10), (0, 0, zmax * 0.78), 0.9,
         (1.0, 0.91, 0.82), 0.12, 0.11)
    if section:
        area("Section fill", (0, -0.105, middle), basic_target, 0.42,
             (0.93, 0.98, 1.0), 0.17, max(0.14, zmax * 1.2))

    scene.world = bpy.data.worlds.new("Subdued studio environment")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (0.12, 0.17, 0.19, 1)
    background.inputs["Strength"].default_value = 0.17
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 80
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 12
    scene.cycles.transmission_bounces = 10
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(output.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(*(Path(p) for p in sys.argv[sys.argv.index("--") + 1:]))
