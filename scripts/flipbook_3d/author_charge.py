"""Add the charge wrap clip to a copy of the Blender project."""

import argparse
from dataclasses import replace
import json
from math import pi, sin
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study_motion import GUARD, charge_poses, key_pose, relaxed_wrist_rotation, euler, sword_rotation
from study_rig import pose_location, pose_rotation

START = 841
COUNT = 129
STAGE_X = 1180.0
STAGE_Y = 804.0
STAGE_SCALE = 1.25
TARGET_X = 240.0
CONTACT = 29
EXIT_FRAME = 70
ENTRY_FRAME = 71
ARRIVAL_FRAME = 125
EXIT_X = -460.0
ENTRY_X = 2140.0


def ease(value):
    t = min(1.0, max(0.0, value))
    return t ** 2 * (3.0 - 2.0 * t)


def travel(frame, left):
    if frame <= 10:
        return 0.0
    if frame <= CONTACT:
        t = (frame - 10.0) / (CONTACT - 10.0)
        return left * (2.14 * t*t - 1.14 * t*t*t)
    if frame <= EXIT_FRAME:
        exit_offset = (EXIT_X - STAGE_X) / STAGE_SCALE
        return left + (exit_offset - left) * (frame - CONTACT) / (EXIT_FRAME - CONTACT)
    entry_offset = (ENTRY_X - STAGE_X) / STAGE_SCALE
    remaining = max(0.0, (ARRIVAL_FRAME - frame) / (ARRIVAL_FRAME - ENTRY_FRAME))
    return entry_offset * remaining ** 1.65


def in_place(pose):
    shift = Vector((pose.pelvis[0], pose.pelvis[1] - GUARD.pelvis[1], 0.0))

    def local(value):
        return tuple(Vector(value[:3]) - shift) + tuple(value[3:])

    attrs = ("pelvis", "sword", "hand_l", "hand_r", "elbow_l", "elbow_r", "feet_l", "feet_r")
    return replace(pose, **{name: local(getattr(pose, name)) for name in attrs})


def keyframes():
    old = charge_poses()
    chamber = replace(
        in_place(old[6]), pelvis=(.007, .035, .771), pelvis_rotation=(19, -8, -16),
        spine=(7, -5, -7), chest=(7, 2, 0), head=(-19, 3, -8),
        sword=(-.407, .083, .990, -129, -.08, .095),
        hand_l=(.382, -.207, 1.113), hand_l_rotation=(-31, 2, -5),
        elbow_l=(.66, -.27, 1.22), elbow_r=(-.79, .31, 1.15),
        cloth=(.16, .08, .19, .10, .33, .26),
    )
    bound = replace(
        in_place(old[16]), pelvis=(.010, .022, .955), pelvis_rotation=(22, -6, -18),
        spine=(8, -3, -9), chest=(6, 1, -5), head=(-17, 4, -6),
        sword=(-.337, -.177, 1.150, -97, -.10, .075),
        hand_l=(.438, .156, 1.132), hand_l_rotation=(-20, -7, 12),
        elbow_l=(.65, .37, 1.23), elbow_r=(-.89, -.148, 1.32),
        cloth=(.65, .74, .80, .67, .34, .36),
    )
    strike = replace(
        in_place(old[22]), pelvis=(.028, -.016, .769), pelvis_rotation=(28, -4, -19),
        spine=(12, -4, -8), chest=(7, -2, -4), head=(-27, 2, -10),
        sword=(-.254, -.612, 1.146, -96, -.105, .060),
        hand_l=(.388, .062, .985), hand_l_rotation=(-24, -9, 14),
        elbow_l=(.73, .28, 1.08), elbow_r=(-.87, -.43, 1.18),
        cloth=(.86, .65, .88, .73, .44, .48),
    )
    recoil = replace(
        GUARD, pelvis=(-.009, .029, .852), pelvis_rotation=(-4, 5, 8),
        spine=(2, -4, 4), chest=(5, -1, 0), head=(4, 3, -8),
        sword=(-.409, -.193, 1.062, -108, -.09, .08),
        hand_l=(.437, -.159, 1.113), hand_l_rotation=(-21, -6, 5),
        cloth=(-.28, .35, -.19, .28, .22, .25),
    )
    keys = {
        0: GUARD,
        8: chamber,
        12: replace(chamber, pelvis=(.006, .021, .865), sword=(-.393, -.060, 1.042, -108, -.10, .08),
                    hand_l=(.381, -.138, 1.114), cloth=(.39, .35, .48, .25, .36, .33)),
        16: bound,
        21: replace(bound, pelvis=(.016, .012, .958), sword=(-.296, -.258, 1.145, -96, -.105, .060)),
        25: replace(strike, pelvis=(.023, .003, .835), sword=(-.273, -.457, 1.144, -96, -.105, .060),
                    chest=(7, -1, -5), cloth=(.80, .76, .85, .69, .40, .45)),
        29: strike,
        31: replace(strike, pelvis=(.027, -.020, .761), sword=(-.255, -.612, 1.146, -96, -.105, .060),
                    cloth=(.72, .59, .78, .61, .42, .47)),
        34: replace(strike, pelvis=(.022, -.009, .824), pelvis_rotation=(23, -4, -17),
                    sword=(-.303, -.481, 1.102, -101, -.10, .08),
                    cloth=(.74, .56, .81, .65, .41, .45)),
        111: replace(recoil, pelvis=(.001, .024, .882), pelvis_rotation=(11, 0, -8),
                     spine=(5, -2, -3), sword=(-.378, -.22, 1.082, -124, -.09, .07),
                     cloth=(.38, .23, .48, .29, .20, .21)),
        118: replace(GUARD, pelvis=(.001, .025, .862), pelvis_rotation=(6, 0, -3),
                     sword=(-.374, -.188, 1.064, -133, -.08, .07),
                     cloth=(.24, .23, .28, .22, .16, .17)),
        124: replace(GUARD, pelvis=(0, .025, .902), chest=(.8, 0, -.5),
                     cloth=(.07, .09, .11, .08, .12, .12)),
        128: GUARD,
    }
    plant = replace(
        bound, pelvis=(.010, .022, .818), pelvis_rotation=(17, -5, -16),
        spine=(7, -3, -6), chest=(4, 1, -2), head=(-13, 3, -6),
        sword=(-.362, -.263, 1.067, -116, -.08, .085),
        cloth=(.58, .55, .68, .49, .32, .34),
    )
    flight = replace(plant, pelvis=(.010, .015, .898), sword=(-.369, -.239, 1.11, -121, -.08, .08),
                     hand_l=(.405, -.084, 1.122), cloth=(.66, .63, .76, .57, .35, .36))
    for start in (35, 44, 53, 62, 74, 83, 93, 104):
        keys[start] = plant
        keys[start + 5] = replace(plant, pelvis=(.010, .018, .832),
                                  sword=(-.368, -.266, 1.077, -120, -.08, .085))
        if start + 7 < 111:
            keys[start + 7] = flight
    return dict(sorted(keys.items()))


# Each forward step holds its contact point while the stage moves left.
CONTACTS = {
    "L": [(0, 12, GUARD.feet_l[1]), (35, 40, -.36), (53, 58, -.34),
          (74, 79, -.34), (93, 99, -.34), (114, 121, -.22), (128, 128, None)],
    "R": [(0, 7, GUARD.feet_r[1]), (26, 32, -.418), (44, 49, -.40),
          (62, 67, -.36), (83, 88, -.38), (104, 110, -.31), (123, 128, None)],
}


def foot_sample(side, i, horizontal_y, left):
    rest = GUARD.feet_l if side == "L" else GUARD.feet_r
    anchors = CONTACTS[side]

    def contact_y(contact, frame):
        arrive, leave, initial = contact
        if initial is None:
            return rest[1] + (travel(leave, left) - travel(frame, left)) / horizontal_y
        return initial + (travel(arrive, left) - travel(frame, left)) / horizontal_y

    for index, firm in enumerate(anchors):
        start, stop, _ = firm
        if start <= i <= stop:
            return (rest[0], contact_y(firm, i), rest[2], 0.0, 0.0, 0.0)
        if index and i < start:
            before = anchors[index - 1]
            phase = (i - before[1]) / (start - before[1])
            peak = .25 if i < CONTACT else .206
            if start - before[1] <= 2:
                peak = .086
            y0, y1 = contact_y(before, before[1]), contact_y(firm, start)
            z = rest[2] + sin(pi * phase) * peak
            return (rest[0], y0 + (y1 - y0) * ease(phase), z,
                    -18.0 * sin(2.0 * pi * phase), 0.0, 0.0)
    return rest


def main(output):
    scene = bpy.context.scene
    rig = next(obj for obj in scene.objects if obj.type == "ARMATURE")
    ranges = json.loads(scene["Clip ranges"])
    scene.frame_set(1)
    guard = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
    idle_ankle_x = {}
    for key in ("R", "L"):
        foot = guard[f"Boot.{key}"].head
        idle_ankle_x[key] = world_to_camera_view(scene, scene.camera, foot).x * scene.render.resolution_x
    right = scene.camera.matrix_world.to_3x3() @ Vector((1, 0, 0))
    horizontal_y = right.y * scene.render.resolution_x / scene.camera.data.ortho_scale
    hands = {key: relaxed_wrist_rotation(rig.data.bones[f"Hand.{key}"], key) for key in ("L", "R")}
    anim = rig.animation_data
    keys = keyframes()
    hit = keys[CONTACT]
    tip = Vector(hit.sword[:3]) + sword_rotation(*hit.sword[3:], hit.primary_grip) @ Vector((.24, 0, 1.192))
    tip_uv = world_to_camera_view(scene, scene.camera, tip)
    raw_tip_x = tip_uv.x * scene.render.resolution_x
    raw_tip_y = (1 - tip_uv.y) * scene.render.resolution_y
    left = (TARGET_X - STAGE_X) / STAGE_SCALE - (raw_tip_x - 448)
    target_y = STAGE_Y + (raw_tip_y - 546) * STAGE_SCALE
    rotations = {}
    for index, pose in keys.items():
        key_pose(rig, index + 1, pose, hands, rotations)
    for index in range(COUNT):
        for key in ("L", "R"):
            bone = rig.pose.bones[f"Ankle.{key}"]
            sample = foot_sample(key, index, horizontal_y, left)
            pose_location(bone, sample[:3])
            pose_rotation(bone, euler(sample[3:]) @ rig.data.bones[f"Boot.{key}"].matrix_local.to_quaternion())
            bone.keyframe_insert("location", frame=index + 1, group=bone.name)
            bone.keyframe_insert("rotation_quaternion", frame=index + 1, group=bone.name)
    action = anim.action
    action.name = "Charge · exit left and enter right"
    action.use_fake_user = True
    curves = action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
    for curve in curves:
        for key in curve.keyframe_points:
            key.interpolation = "BEZIER"
            key.handle_left_type = key.handle_right_type = "AUTO_CLAMPED"
    anim.action = None
    strip = anim.nla_tracks[0].strips.new(action.name, START, action)
    strip.extrapolation = "NOTHING"
    scene.frame_end = START + COUNT - 1
    scene.timeline_markers.new("冲锋试做", frame=START)
    ranges["charge_study"] = [START, COUNT]
    scene["Clip ranges"] = json.dumps(ranges)

    diagnostics = []
    for index in range(COUNT):
        scene.frame_set(START + index)
        pose = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
        boots = [pose[f"Boot.{side}"].head for side in ("L", "R")]
        targets = [pose[f"Ankle.{side}"].head for side in ("L", "R")]
        tip_pos = world_to_camera_view(scene, scene.camera, pose["Sword.Tip"].head)
        diagnostics.append({
            "frame": index + 1, "offset_px": round(travel(index, left), 4),
            "screen_tip": [STAGE_X + STAGE_SCALE * (tip_pos.x * scene.render.resolution_x - 448 + travel(index, left)),
                           STAGE_Y + STAGE_SCALE * ((1 - tip_pos.y) * scene.render.resolution_y - 546)],
            "right_palm_error": (pose["Palm.Center.R"].head - pose["Sword.Grip.R"].head).length,
            "ankle_errors": [(foot - target).length for foot, target in zip(boots, targets, strict=True)],
            "ankle_track_px": [
                world_to_camera_view(scene, scene.camera, foot).x * scene.render.resolution_x + travel(index, left)
                for foot in boots
            ],
        })
    output.mkdir(parents=True, exist_ok=True)
    (output / "motion.json").write_text(json.dumps({
        "fps": 60,
        "prototype_frames": COUNT, "phase_samples": {"push": 11, "contact": CONTACT + 1,
                         "exit": EXIT_FRAME + 1, "entry": ENTRY_FRAME + 1, "return": ARRIVAL_FRAME + 1},
        "preview_start_x": STAGE_X, "player_target": [TARGET_X, target_y],
        "contact_intervals": CONTACTS,
        "idle_ankle_x": idle_ankle_x, "frames": diagnostics,
    }, indent=2) + "\n")
    scene.frame_set(START)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve() / "JieXushengWrapStudy.blend"), compress=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    main(args.output)
