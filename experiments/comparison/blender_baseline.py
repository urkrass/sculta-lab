"""Independent Blender models for the three paired geometry trials."""

import argparse
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


def material(name, color, roughness=0.65, metallic=0.0):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return result


def mesh(name, vertices, faces, surface=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, (), faces)
    editable = bmesh.new()
    editable.from_mesh(data)
    bmesh.ops.recalc_face_normals(editable, faces=list(editable.faces))
    editable.to_mesh(data)
    editable.free()
    data.update()
    result = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(result)
    if surface:
        result.data.materials.append(surface)
    return result


def prism(name, outline, thickness, surface=None):
    count = len(outline)
    vertices = [(x, y, z) for z in (-thickness / 2, thickness / 2) for x, y in outline]
    faces = [tuple(range(count - 1, -1, -1)), tuple(range(count, 2 * count))]
    for i in range(count):
        next_i = (i + 1) % count
        faces.append((i, next_i, next_i + count, i + count))
    return mesh(name, vertices, faces, surface)


def cut(body, cutter):
    bpy.context.view_layer.objects.active = body
    modifier = body.modifiers.new("Subtract through-holes", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def cylinder_outline(x, y, radius, facets):
    return [
        (x + radius * math.cos(math.tau * i / facets),
         y + radius * math.sin(math.tau * i / facets))
        for i in range(facets)
    ]


def arch(opening_width):
    stone = material("Limestone", (0.30, 0.27, 0.22))
    pale = material("Pale limestone", (0.39, 0.33, 0.25))
    bronze = material("Bronze badge", (0.36, 0.23, 0.09), 0.32, 0.70)
    spring = 1.90
    half_width = opening_width / 2
    inner_radius = opening_width
    outer_radius = opening_width + 0.36

    def panel(name, contour, depth, y=0, surface=stone):
        block = prism(name, contour, depth, surface)
        block.rotation_euler.x = math.pi / 2
        block.location.y = y
        return block

    def masonry(name, side, inner, width, z, height, depth, bevel):
        outline = [(side * x, y) for x, y in (
            (inner, z - height / 2), (inner + width, z - height / 2),
            (inner + width, z + height / 2), (inner, z + height / 2)
        )]
        block = panel(name, outline, depth)
        treatment = block.modifiers.new("Dressed edges", "BEVEL")
        treatment.width = bevel
        treatment.segments = 1

    def archivolt(name, centers, thickness):
        # Circular rings perpendicular to the local tangent.
        vertices = []
        sides = 10
        for i, center in enumerate(centers):
            previous = Vector(centers[max(0, i - 1)])
            following = Vector(centers[min(i + 1, len(centers) - 1)])
            tangent = (following - previous).normalized()
            transverse = Vector((0, 1, 0))
            radial = tangent.cross(transverse)
            for edge in range(sides):
                angle = math.tau * edge / sides
                vertices.append(Vector(center) + thickness * (math.cos(angle) * transverse + math.sin(angle) * radial))
        faces = [tuple(range(sides - 1, -1, -1))]
        for ring in range(len(centers) - 1):
            for edge in range(sides):
                next_edge = (edge + 1) % sides
                entry = ring * sides
                faces.append((entry + edge, entry + next_edge, entry + sides + next_edge, entry + sides + edge))
        faces.append(tuple(range(len(vertices) - sides, len(vertices))))
        mesh(name, vertices, faces, pale)

    def column(name, dx, dy):
        profile = [(0.061, 0.17), (0.066, 0.20), (0.037, 0.24), (0.035, 1.76),
                   (0.065, 1.81), (0.056, 1.86)]
        sides = 12
        vertices = [(x, y, z) for radius, z in profile
                    for x, y in cylinder_outline(dx, dy, radius, sides)]
        faces = [tuple(range(sides - 1, -1, -1))]
        for ring in range(len(profile) - 1):
            for edge in range(sides):
                next_edge = (edge + 1) % sides
                entry = ring * sides
                faces.append((entry + edge, entry + next_edge, entry + sides + next_edge, entry + sides + edge))
        faces.append(tuple(range(len(vertices) - sides, len(vertices))))
        mesh(name, vertices, faces, pale)

    for side, side_name in ((1, "east"), (-1, "west")):
        masonry(f"{side_name} plinth", side, half_width - 0.003, 0.56, 0.095, 0.19, 0.91, 0.024)
        for course in range(5):
            masonry(f"{side_name} course {course + 1}", side, half_width, 0.36,
                    0.357 + course * 0.330, 0.322, 0.75, 0.009)
        masonry(f"{side_name} impost", side, half_width - 0.034, 0.47, 1.872, 0.078, 0.82, 0.012)

        def arc(radius, angle):
            return side * (radius * math.cos(angle) - half_width), spring + radius * math.sin(angle)

        for block in range(7):
            def contour_edge(radius):
                extent = math.acos(half_width / radius)
                start = block * extent / 7 + (0.004 if block else 0)
                stop = (block + 1) * extent / 7 - 0.004
                # Match five profile stations per edge, with a uniform joint clearance.
                return [arc(radius, start + (stop - start) * point / 4) for point in range(5)]

            contour = contour_edge(inner_radius) + list(reversed(contour_edge(outer_radius)))
            panel(f"{side_name} voussoir {block + 1}", contour, 0.75,
                  surface=pale if block % 3 == 0 else stone)

        for index, radius in enumerate((inner_radius + 0.055, inner_radius + 0.130)):
            y = -0.39 - index * 0.022
            maximum = math.acos(half_width / radius) - 0.017
            coords = [arc(radius, i * maximum / 28) for i in range(29)]
            archivolt(f"{side_name} molding {index + 1}", [(x, y, z) for x, z in coords], 0.022 + 0.005 * index)
            column(f"{side_name} column {index + 1}", side * (half_width + 0.07 + index * 0.087), y)

    panel("Crown keystone", [(0, 4.44), (0.116, 4.265), (0.085, 4.04), (0, 4),
                             (-0.085, 4.04), (-0.116, 4.265)], 0.13, -0.425, pale)
    badge = []
    for index in range(8):
        angle = index * math.pi / 4
        radius = 0.028 if index % 2 else 0.077
        badge.append((radius * math.cos(angle), 4.24 + radius * math.sin(angle)))
    panel("Crown badge", badge, 0.020, -0.498, bronze)


def gear(teeth):
    module = 1.25
    pitch_radius = module * teeth / 2
    root_radius = pitch_radius - 1.25 * module
    tip_radius = pitch_radius + module
    thickness = 5.0
    bore_radius = 2.5
    pressure_angle = math.radians(20)
    base_radius = pitch_radius * math.cos(pressure_angle)
    half_pitch_angle = math.pi / (2 * teeth)
    involute_at_pitch = math.tan(pressure_angle) - pressure_angle

    def flank_angle(radius):
        alpha = math.acos(base_radius / radius)
        return half_pitch_angle + involute_at_pitch - (math.tan(alpha) - alpha)

    def point(radius, angle):
        return radius * math.cos(angle), radius * math.sin(angle)

    outline = []
    flank_sample_radii = [base_radius + (tip_radius - base_radius) * i / 5 for i in range(6)]
    for tooth in range(teeth):
        center_angle = math.tau * tooth / teeth
        baseline = flank_angle(base_radius)
        root_edge = math.pi / teeth
        tip_angle = flank_angle(tip_radius)
        outline.append(point(root_radius, center_angle - root_edge))
        outline.append(point(root_radius, center_angle - baseline))
        outline.extend(point(radius, center_angle - flank_angle(radius)) for radius in flank_sample_radii)
        outline.append(point(tip_radius, center_angle - tip_angle / 3))
        outline.append(point(tip_radius, center_angle + tip_angle / 3))
        outline.extend(point(radius, center_angle + flank_angle(radius)) for radius in reversed(flank_sample_radii))
        outline.append(point(root_radius, center_angle + baseline))

    surface = material("Bronze", (0.37, 0.21, 0.10), 0.32, 0.72)
    body = prism("20-degree pressure-angle spur gear", outline, thickness, surface)
    cut(body, prism("Bore", cylinder_outline(0, 0, bore_radius, 64), thickness + 2))


def scaffold(diameter):
    width, length, thickness = 30.0, 24.0, 12.0
    contour = [(-width / 2, -length / 2), (width / 2, -length / 2),
               (width / 2, length / 2), (-width / 2, length / 2)]
    body = prism("Porous block", contour, thickness, material("Sintered ceramic", (0.66, 0.66, 0.58)))
    cutters = []
    for row in range(4):
        y = (row - 1.5) * 5.0
        offset = 0.65 if row % 2 else -0.65
        for column in range(6):
            x = (column - 2.5) * 4.5 + offset
            contour = cylinder_outline(x, y, diameter / 2, 20)
            cutters.append(prism(f"Pore {row + 1}-{column + 1}", contour, thickness + 2))

    bpy.ops.object.select_all(action="DESELECT")
    for cutter in cutters:
        cutter.select_set(True)
    bpy.context.view_layer.objects.active = cutters[0]
    bpy.ops.object.join()
    cut(body, cutters[0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("object", choices=("arch", "gear", "scaffold"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--variant", type=float)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    start = time.perf_counter()
    if args.object == "arch":
        arch(args.variant or 2.40)
    elif args.object == "gear":
        gear(int(args.variant or 20))
    else:
        scaffold(args.variant or 2.0)
    if args.object != "arch":
        for obj in bpy.context.scene.objects:
            obj.data.transform(Matrix.Scale(0.001, 4))
            obj.location *= 0.001
    model_ms = (time.perf_counter() - start) * 1000
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(args.output), export_format="GLB", export_yup=True)
    total_ms = (time.perf_counter() - start) * 1000
    print(f"BENCHMARK model_ms={model_ms:.3f} model_and_export_ms={total_ms:.3f}")


if __name__ == "__main__":
    main()
