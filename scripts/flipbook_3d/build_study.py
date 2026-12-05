"""Build the editable Blender source from the Asset Lab GLB."""

import argparse
import json
from math import cos, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from study_character import body_joints, load_base, skin, smooth
from study_clips import CLIPS
from study_fire import add_fire
from study_motion import animate
from study_props import CUP_RADIUS, cape, cup, glove, glove_cuff, palette, ribbons, scarf_knot, sword
from study_rig import SIDES, bind_mesh, bind_rigid, create_rig, drive


WIDTH, HEIGHT = 896, 640
ANCHOR = (448, 546)
PIXELS_PER_METER = 189
CAMERA_AZIMUTH = 62


def move_to(obj, collection):
    for source in list(obj.users_collection):
        source.objects.unlink(obj)
    collection.objects.link(obj)


def collection(name):
    result = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(result)
    return result


def light(name, location, power, width, color, stage):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = power
    data.shape = "DISK"
    data.size = width
    data.color = color
    obj = bpy.data.objects.new(name, data)
    stage.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector((0, 0, 1.12)) - obj.location).to_track_quat("-Z", "Y").to_euler()


def setup_stage(scene, stage):
    data = bpy.data.cameras.new("Camera · fixed orthographic")
    camera = bpy.data.objects.new(data.name, data)
    stage.objects.link(camera)
    scene.camera = camera
    set_camera_pose(scene, camera, CAMERA_AZIMUTH)

    light("Warm key", (-2.8, -4.1, 4.7), 470, 3.5, (1.0, .874, .717), stage)
    light("Cool fill", (3.2, -2.6, 3.0), 185, 3.9, (.62, .78, 1.0), stage)
    light("Warm rim", (1.0, 3.1, 4.6), 480, 3.0, (1.0, .862, .65), stage)
    scene.world = bpy.data.worlds.new("Neutral skylight")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.43, .48, .55, 1)
    background.inputs["Strength"].default_value = .68
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .18

    render = scene.render
    render.engine = "CYCLES"
    render.resolution_x, render.resolution_y = WIDTH, HEIGHT
    render.resolution_percentage = 100
    render.fps = 60
    render.film_transparent = True
    render.use_motion_blur = False
    render.use_persistent_data = True
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA"
    render.image_settings.color_depth = "8"
    render.image_settings.compression = 25
    scene.cycles.samples = 16
    scene.cycles.preview_samples = 12
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.cycles.use_animated_seed = False


def set_camera_pose(scene, camera, azimuth):
    angle = radians(azimuth)
    view = Vector((sin(angle), -cos(angle), .115))
    camera.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
    up = camera.rotation_euler.to_matrix() @ Vector((0, 1, 0))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = WIDTH / PIXELS_PER_METER
    camera.data.clip_start, camera.data.clip_end = .05, 30

    depsgraph = bpy.context.evaluated_depsgraph_get()
    boots = [obj.evaluated_get(depsgraph) for obj in scene.objects if obj.name.startswith("靴 ·")]
    bottom = min(up.dot(boot.matrix_world @ vertex.co) for boot in boots for vertex in boot.data.vertices)
    midpoint = Vector((0, -.04, 0))
    floor = midpoint + up * (bottom - up.dot(midpoint))
    camera.location = floor + up * ((ANCHOR[1] - HEIGHT / 2) / PIXELS_PER_METER) + view * 6
    camera["Frame anchor"] = ANCHOR
    camera["Azimuth from character front (deg)"] = azimuth


def assemble(model, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "界徐盛 · fixed camera study"
    body = collection("Character and rig")
    equipment = collection("Sword and cup")
    garments = collection("Cape and ribbons")
    stage = collection("Camera and lights")
    base = load_base(model)
    joints = body_joints()
    rig = create_rig(joints, (0.0, -.1034, 1.773))
    rig["Source"] = "Asset Lab: AssetGen Meta MeshGen V5 Pro, edited and rigged in Blender"
    scene["Clip ranges"] = json.dumps({name: [clip.start, clip.count] for name, clip in CLIPS.items()})
    skin(base, rig, joints)
    for obj in list(scene.objects):
        move_to(obj, body)

    materials = palette()
    for side in SIDES:
        for obj in glove(side, materials):
            bind_rigid(obj, rig, f"Hand.{side}", local=True)
            if obj.data.shape_keys:
                drive(obj.data.shape_keys.key_blocks["Relaxed"], "value", rig, f"Relax hand {side}")
            move_to(obj, body)
        cuff = glove_cuff(side, materials)
        palm = cuff.vertex_groups.new(name=f"Hand.{side}")
        forearm = cuff.vertex_groups.new(name=f"Forearm.{side}")
        for v in cuff.data.vertices:
            hand_weight = smooth(-.043, .024, v.co.y)
            palm.add([v.index], hand_weight, "REPLACE")
            forearm.add([v.index], 1 - hand_weight, "REPLACE")
        cuff.data.transform(rig.data.bones[f"Hand.{side}"].matrix_local)
        bind_mesh(cuff, rig)
        move_to(cuff, body)
    for obj in sword(materials):
        bind_rigid(obj, rig, "Sword")
        move_to(obj, equipment)
    for obj in cup(materials):
        bind_rigid(obj, rig, "Cup")
        for v in obj.data.vertices:
            v.co.y -= CUP_RADIUS
        drive(obj, "hide_render", rig, "Show cup", "value < 0.5")
        drive(obj, "hide_viewport", rig, "Show cup", "value < 0.5")
        move_to(obj, equipment)

    cape_obj = cape(materials)
    knot = scarf_knot(materials)
    bind_rigid(knot, rig, "Head")
    move_to(knot, garments)
    for obj, bone, prop in [(cape_obj, "Chest", "Cape"),
                            *[(ribbon, "Head", "Ribbon") for ribbon in ribbons(materials)]]:
        bind_rigid(obj, rig, bone)
        for key in ("Wind", "Lift"):
            drive(obj.data.shape_keys.key_blocks[key], "value", rig, f"{prop} {key.lower()}")
        drive(obj.data.shape_keys.key_blocks["Settled"], "value", rig, "Settle cloth")
        move_to(obj, garments)

    animate(rig, scene)
    scene.frame_set(1)
    setup_stage(scene, stage)
    add_fire(scene, rig, collection("Painted fire"))
    scene.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.region_3d.view_perspective = "CAMERA"
                view.shading.color_type = "TEXTURE"
                view.overlay.show_extras = False
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.file.pack_all()
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    assemble(args.model.resolve(), args.output.resolve())
