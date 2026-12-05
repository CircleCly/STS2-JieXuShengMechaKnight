"""Place flickering flames and embers beside the charged pose."""

from math import radians

import bpy
from mathutils import Quaternion, Vector

from study_clips import CLIPS
from study_fire import fire_plane
from study_rig import drive


FLAME_CROPS = [(0, 12, 147, 316), (147, 0, 278, 442), (299, 165, 420, 525)]


def hide_cold(obj, rig):
    for path in ("hide_render", "hide_viewport"):
        drive(obj, path, rig, "Rage strength", "value < 0.01")


def shift_with_heat(obj, rig, movement):
    for axis, delta in enumerate(movement):
        drive(obj, "location", rig, "Rage sway", f"{obj.location[axis]:.8f} + ({delta:.8f}) * value", index=axis)


def ember_mesh(rig):
    mesh = bpy.data.meshes.new("Rage · ember")
    mesh.from_pydata([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.6), (0, 0, -1.6)],
                    [], [(i, (i + 1) % 4, 4) for i in range(4)] + [((i + 1) % 4, i, 5) for i in range(4)])
    material = bpy.data.materials.new("Rage · ember glow")
    material.use_nodes = True
    mesh.materials.append(material)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.remove(nodes.get("Principled BSDF"))
    glow = nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (1.0, .20, .008, 1)
    glow.inputs["Strength"].default_value = 2.3
    clear = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(clear.outputs[0], mix.inputs[1])
    links.new(glow.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes.get("Material Output").inputs["Surface"])
    drive(mix.inputs[0], "default_value", rig, "Rage strength", "0.85 * value")
    return mesh


def add_rage(scene, rig, collection):
    scene.frame_set(CLIPS["idle_loop_wound"].start)
    view = bpy.context.evaluated_depsgraph_get()
    reference_pelvis = rig.evaluated_get(view).pose.bones["Pelvis"].head.copy()
    anchor = bpy.data.objects.new("Rage · pelvis anchor", None)
    collection.objects.link(anchor)
    follow = anchor.constraints.new("COPY_LOCATION")
    follow.target = rig
    follow.subtarget = "Pelvis"
    camera = scene.camera
    rotation = camera.rotation_euler.to_quaternion()
    width = scene.render.resolution_x
    height = scene.render.resolution_y
    unit = camera.data.ortho_scale / width

    def point(x, y, depth):
        offset = Vector(((x - width * .5) * unit, (height * .5 - y) * unit, -depth))
        return camera.location + rotation @ offset - reference_pelvis

    flames = [
        ("前侧", 299, 479, 6.19, .31, .65, -12, 1, .92, False),
        ("前脚", 337, 507, 5.80, .18, .40, 10, 0, .60, True),
        ("后侧", 583, 467, 6.24, .40, .77, -12, 2, .91, True),
        ("后脚", 552, 515, 5.87, .21, .36, 15, 1, .78, False),
    ]
    for index, (name, x, y, depth, size_x, size_y, angle, crop, alpha, flip) in enumerate(flames):
        left, top, right, bottom = FLAME_CROPS[crop]
        uv = (left / 420, 1 - bottom / 525, right / 420, 1 - top / 525)
        plane, opacity = fire_plane(name, collection, flip, texture_name="embers", uv_bounds=uv)
        plane.name = f"怒火 · {name}"
        plane.parent = anchor
        plane.location = point(x, y, depth)
        plane.rotation_quaternion = rotation @ Quaternion((0, 0, 1), radians(angle))
        plane.scale = (size_x, size_y, 1)
        direction = -1 if index % 2 else 1
        movement = rotation @ Vector((.032 * direction, .034 * direction, 0.0))
        shift_with_heat(plane, rig, movement)
        drive(plane, "scale", rig, "Rage sway", f"{size_y} * (1 + ({direction * .16}) * value)", index=1)
        drive(opacity, "default_value", rig, "Rage strength", f"{alpha} * value")
        hide_cold(plane, rig)

    mesh = ember_mesh(rig)
    sparks = [
        (274, 435, .010), (296, 408, .007), (320, 456, .008), (293, 365, .006),
        (344, 460, .006), (568, 431, .007), (615, 412, .008), (592, 386, .012),
        (576, 341, .006), (612, 460, .010), (544, 474, .008), (334, 392, .007),
    ]
    for index, (x, y, size) in enumerate(sparks):
        spark = bpy.data.objects.new(f"怒火 · 火星 {index + 1}", mesh)
        collection.objects.link(spark)
        spark.parent = anchor
        spark.location = point(x, y, 6.1 if index % 2 else 5.82)
        spark.scale = (size, size, size)
        direction = -1 if index % 2 else 1
        shift_with_heat(spark, rig, rotation @ Vector((.078 * direction, .10 * direction, 0)))
        hide_cold(spark, rig)

    data = bpy.data.lights.new("Rage · warm light", "POINT")
    data.color = (1, .22, .06)
    data.shadow_soft_size = .38
    lamp = bpy.data.objects.new(data.name, data)
    collection.objects.link(lamp)
    lamp.parent = anchor
    lamp.location = point(344, 467, 5.55)
    drive(data, "energy", rig, "Rage strength", "16 * value")
