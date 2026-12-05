"""Animate the existing painted flames on camera-facing planes in Blender."""

from math import atan2, pi, radians
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

from study_clips import CLIPS


ART = Path(__file__).resolve().parents[2] / "mvp/assets/flipbook/full_set_60fps/fire_attack"


def fire_plane(name, collection, flip=False, *, texture_name=None, uv_bounds=(0, 0, 1, 1)):
    data = bpy.data.meshes.new(name)
    data.from_pydata([(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [], [(0, 1, 2, 3)])
    uv = data.uv_layers.new(name="Painted flame")
    left, bottom, right, top = uv_bounds
    for coord, (u, v) in zip(uv.uv, [(0, 0), (1, 0), (1, 1), (0, 1)], strict=True):
        horizontal = 1 - u if flip else u
        coord.vector = (left + (right - left) * horizontal, bottom + (top - bottom) * v)
    obj = bpy.data.objects.new(f"火攻 · {name}", data)
    obj.rotation_mode = "QUATERNION"
    collection.objects.link(obj)

    material = bpy.data.materials.new(f"Painted fire · {name}")
    material.use_nodes = True
    data.materials.append(material)
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    nodes.remove(nodes.get("Principled BSDF"))
    image = nodes.new("ShaderNodeTexImage")
    texture_name = texture_name or name
    image.image = bpy.data.images.load(str(ART / f"{texture_name}.png"), check_existing=True)
    image.image.name = f"Fire · {texture_name}"
    image.extension = "CLIP"
    opacity = nodes.new("ShaderNodeMath")
    opacity.operation = "MULTIPLY"
    opacity.label = "Animated opacity"
    link(image.outputs["Alpha"], opacity.inputs[0])
    clear = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = 1.58
    link(image.outputs["Color"], emission.inputs["Color"])
    mix = nodes.new("ShaderNodeMixShader")
    link(opacity.outputs[0], mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(emission.outputs[0], mix.inputs[2])
    link(mix.outputs[0], nodes.get("Material Output").inputs["Surface"])
    return obj, opacity.inputs[1]


def visibility(plane, show_at, hide_at):
    for frame, hidden in ((1, True), (show_at, False), (hide_at, True)):
        plane.hide_render = hidden
        plane.hide_viewport = hidden
        plane.keyframe_insert("hide_render", frame=frame)
        plane.keyframe_insert("hide_viewport", frame=frame)


def animate_plane(plane, opacity, frame, point, rotation, width, height, alpha):
    plane.location = point
    plane.rotation_quaternion = rotation
    plane.scale = (width, height, 1)
    plane.keyframe_insert("location", frame=frame)
    plane.keyframe_insert("rotation_quaternion", frame=frame)
    plane.keyframe_insert("scale", frame=frame)
    opacity.default_value = alpha
    opacity.keyframe_insert("default_value", frame=frame)


def add_fire(scene, rig, collection):
    clip = CLIPS["attack_flame"]
    start = clip.start - 1
    camera = scene.camera
    rotation = camera.rotation_euler.to_quaternion()
    front = rotation @ Vector((0, 0, 1))
    view = rotation.inverted()
    screen_width = scene.render.resolution_x
    screen_height = scene.render.resolution_y
    unit = camera.data.ortho_scale / screen_width

    def turn(angle):
        return rotation @ Quaternion((0, 0, 1), angle)

    for name, keys in {
        "ignition": [
            (8, .46, .62, .27, 0), (13, .47, .83, .31, .72), (19, .48, 1.02, .38, .94),
            (23, .47, 1.07, .41, .74), (27, .51, 1.09, .39, 0),
        ],
        "arc": [
            (19, .51, .70, .43, 0), (24, .56, .98, .60, .74), (28, .55, 1.20, .67, .98),
            (31, .55, 1.18, .63, .68), (36, .57, .99, .56, 0),
        ],
    }.items():
        plane, opacity = fire_plane(name, collection)
        for frame, along, width, height, alpha in keys:
            scene.frame_set(start + frame)
            pose = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
            handle = pose["Sword.Grip.R"].head
            tip = pose["Sword.Tip"].head
            in_view = view @ (tip - handle)
            angle = atan2(in_view.y, in_view.x) - pi
            point = handle.lerp(tip, along) + front * (.045 if name == "ignition" else .012)
            animate_plane(plane, opacity, start + frame, point, turn(angle), width, height, alpha)
        visibility(plane, start + keys[0][0], start + keys[-1][0])

    for name, keys in {
        "burst": [
            (27, 222, 251, .57, .25, 8, 0), (32, 193, 255, 1.03, .47, 2, .90),
            (38, 155, 260, 1.33, .57, -1, 1), (44, 119, 250, 1.12, .48, -5, .66),
            (52, 86, 232, .73, .37, -11, .09), (56, 75, 220, .57, .32, -16, 0),
        ],
        "embers": [
            (37, 206, 248, .30, .33, -20, 0), (44, 167, 235, .52, .50, -33, .69),
            (51, 125, 210, .53, .48, -40, .52), (59, 86, 186, .45, .44, -48, .17),
            (65, 65, 173, .36, .36, -55, 0),
        ],
    }.items():
        plane, opacity = fire_plane(name, collection, flip=name == "burst")
        for frame, x, y, width, height, roll, alpha in keys:
            point = camera.location + rotation @ Vector(((x - screen_width * .5) * unit,
                                                         (screen_height * .5 - y) * unit, -5.95))
            animate_plane(plane, opacity, start + frame, point, turn(radians(roll)), width, height, alpha)
        visibility(plane, start + keys[0][0], start + keys[-1][0])
