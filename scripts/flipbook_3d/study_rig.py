"""Assemble the armature, hand sockets and cloth controls."""

from math import pi

import bpy
from mathutils import Matrix, Vector

from study_props import CUP_RADIUS


SIDES = {"L": 1, "R": -1}
PALM_CENTER = .079


def create_rig(joints, mouth):
    data = bpy.data.armatures.new("界徐盛 · armature")
    rig = bpy.data.objects.new("界徐盛 · controls", data)
    bpy.context.collection.objects.link(rig)
    rig.show_in_front = True
    data.display_type = "STICK"
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bones = data.edit_bones

    def bone(name, head, tail, parent=None, connect=False, deform=True, roll=None):
        result = bones.new(name)
        result.head, result.tail = head, tail
        result.use_deform = deform
        if parent is not None:
            result.parent = bones[parent]
            result.use_connect = connect
        if roll is not None:
            result.align_roll(Vector(roll))
        return result

    def control(name, head, parent=None, axes=None, deform=False):
        base = Vector(head)
        direction = Vector((0, 1, 0)) if axes is None else axes[1]
        roll = None if axes is None else axes[2]
        return bone(name, base, base + direction * .10, parent, deform=deform, roll=roll)

    bone("Pelvis", joints["pelvis"], joints["waist"])
    bone("Spine", joints["waist"], joints["ribs"], "Pelvis", True)
    bone("Chest", joints["ribs"], joints["neck"], "Spine", True)
    bone("Neck", joints["neck"], joints["head"], "Chest", True)
    bone("Head", joints["head"], joints["crown"], "Neck", True)
    control("Mouth.Contact", mouth, "Head")
    control("Sword", (0, 0, 0), deform=True)
    control("Sword.Tip", (.24, 0, 1.192), "Sword")
    control("Cup", (0, 0, 0), deform=True)
    control("Cup.Rim", (0, 0, 0), "Cup")

    def wrist_socket(prefix, name, grip, across, toward):
        x, y = Vector(across).normalized(), Vector(toward).normalized()
        control(f"{prefix}.Grip.{name}", grip, prefix)
        control(f"{prefix}.Wrist.{name}", Vector(grip) - y * PALM_CENTER, prefix, (x, y, x.cross(y)))

    wrist_socket("Sword", "R", (0, 0, 0), (0, 0, 1), (-.96, -.28, 0))
    wrist_socket("Sword", "L", (0, 0, -.154), (0, 0, -1), (.91, -.415, 0))
    wrist_socket("Cup", "L", (.042, -CUP_RADIUS + .014, -.119), (-1, 0, 0), (0, .39, .921))

    for side in SIDES:
        arm, leg = joints[side]["arm"], joints[side]["leg"]
        shoulder, elbow, wrist, fingers = arm
        hip, knee, ankle, toes = leg
        bone(f"Upper arm.{side}", shoulder, elbow, "Chest")
        bone(f"Forearm.{side}", elbow, wrist, f"Upper arm.{side}", True)
        bone(f"Hand.{side}", wrist, fingers, f"Forearm.{side}", True)
        bone(f"Pauldron.{side}", shoulder, elbow, "Chest")
        bone(f"Thigh.{side}", hip, knee, "Pelvis")
        bone(f"Shin.{side}", knee, ankle, f"Thigh.{side}", True)
        bone(f"Boot.{side}", ankle, toes, f"Shin.{side}", True)
        control(f"Wrist.{side}", wrist)
        control(f"Ankle.{side}", ankle)
        control(f"Elbow pole.{side}", pole_position(shoulder, elbow, wrist, .58))
        control(f"Knee pole.{side}", pole_position(hip, knee, ankle, .62))
        control(f"Palm.Center.{side}", bones[f"Hand.{side}"].matrix @ Vector((0, PALM_CENTER, 0)),
                f"Hand.{side}")

    bpy.ops.object.mode_set(mode="OBJECT")
    controls = data.collections.new("Pose controls")
    deform = data.collections.new("Deform bones")
    sockets = data.collections.new("Sockets and poles")
    data.collections.active = controls
    for b in data.bones:
        if b.use_deform and b.name not in ("Pelvis", "Sword", "Cup"):
            deform.assign(b)
        elif "." in b.name and not b.name.startswith(("Wrist.", "Ankle.")):
            sockets.assign(b)
        else:
            controls.assign(b)
        rig.pose.bones[b.name].rotation_mode = "QUATERNION"
    deform.is_visible = False
    sockets.is_visible = False

    for side in SIDES:
        for controller, part in (("Wrist", "Hand"), ("Ankle", "Boot")):
            target = rig.pose.bones[f"{controller}.{side}"]
            target.rotation_quaternion = data.bones[f"{part}.{side}"].matrix_local.to_quaternion()
            copy_pose(rig.pose.bones[f"{part}.{side}"], rig, target.name, "Align", "COPY_ROTATION")
        for lower, joint, pole in (("Forearm", "Wrist", "Elbow pole"), ("Shin", "Ankle", "Knee pole")):
            constraint = rig.pose.bones[f"{lower}.{side}"].constraints.new("IK")
            constraint.name = f"{joint} target"
            constraint.target = rig
            constraint.subtarget = f"{joint}.{side}"
            constraint.pole_target = rig
            constraint.pole_subtarget = f"{pole}.{side}"
            constraint.chain_count = 2
            constraint.use_stretch = False
            calibrate_pole(rig, f"{lower}.{side}", constraint)
        pauldron = rig.pose.bones[f"Pauldron.{side}"]
        lift = copy_pose(pauldron, rig, f"Upper arm.{side}", "Follow the upper arm", "COPY_ROTATION")
        lift.owner_space = lift.target_space = "LOCAL"
        lift.influence = .56

    copy_pose(rig.pose.bones["Wrist.R"], rig, "Sword.Wrist.R", "Primary sword grip")
    free_hand = rig.pose.bones["Wrist.L"]
    copy_pose(free_hand, rig, "Sword.Wrist.L", "Secondary sword grip").influence = 0.0
    copy_pose(free_hand, rig, "Cup.Wrist.L", "Cup grip").influence = 0.0
    copy_pose(rig.pose.bones["Cup"], rig, "Mouth.Contact", "Rim to mouth", "COPY_LOCATION").influence = 0.0

    for name in ("Cape wind", "Cape lift", "Ribbon wind", "Ribbon lift", "Sleeve L", "Sleeve R",
                 "Show cup", "Settle cloth", "Relax hand L", "Relax hand R"):
        rig[name] = 0.0
        rig.id_properties_ui(name).update(min=-1.0, max=1.0, soft_min=-1.0, soft_max=1.0)
    return rig


def copy_pose(bone, rig, source, name, kind="COPY_TRANSFORMS"):
    constraint = bone.constraints.new(kind)
    constraint.name = name
    constraint.target = rig
    constraint.subtarget = source
    constraint.owner_space = constraint.target_space = "WORLD"
    return constraint


def pole_position(start, hinge, end, length):
    line = (end - start).normalized()
    projected = start + line * (hinge - start).dot(line)
    return hinge + (hinge - projected).normalized() * length


def calibrate_pole(rig, name, constraint):
    rest = rig.data.bones[name].head_local
    best_angle = 0.0
    best_distance = float("inf")
    for step in (pi / 8, pi / 64, pi / 512):
        center = best_angle
        for offset in range(-8, 9):
            angle = (center + offset * step + pi) % (2 * pi) - pi
            constraint.pole_angle = angle
            bpy.context.view_layer.update()
            distance = (rest - rig.pose.bones[name].head).length_squared
            if distance < best_distance:
                best_angle, best_distance = angle, distance
    constraint.pole_angle = best_angle
    bpy.context.view_layer.update()


def bind_mesh(obj, rig):
    modifier = obj.modifiers.new("界徐盛 · skin", "ARMATURE")
    modifier.object = rig
    modifier.use_deform_preserve_volume = True
    obj.parent = rig


def bind_rigid(obj, rig, name, local=False):
    if obj.type == "CURVE":
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target="MESH")
    if local:
        obj.data.transform(rig.data.bones[name].matrix_local, shape_keys=True)
    group = obj.vertex_groups.new(name=name)
    group.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    bind_mesh(obj, rig)


def drive(data, path, rig, prop, expression="value"):
    driver = data.driver_add(path).driver
    variable = driver.variables.new()
    variable.name = "value"
    variable.type = "SINGLE_PROP"
    variable.targets[0].id = rig
    variable.targets[0].data_path = f'["{prop}"]'
    driver.expression = expression


def pose_location(bone, location):
    rest = bone.bone.matrix_local
    bone.location = rest.to_3x3().inverted() @ (Vector(location) - rest.translation)


def pose_rotation(bone, rotation, relative=False):
    base = bone.bone.matrix_local.to_quaternion()
    bone.rotation_quaternion = base.inverted() @ rotation
    if relative:
        bone.rotation_quaternion = bone.rotation_quaternion @ base


def direction_rotation(x, y, z):
    return Matrix((x, y, z)).transposed().to_quaternion()
