"""Fit the Asset Lab mesh and assign the cloth and armor weights."""

import math

import bpy
from mathutils import Matrix, Vector

from study_props import mesh
from study_rig import SIDES, bind_mesh, drive


def load_base(path, yaw=0.0):
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = [obj for obj in bpy.context.selected_objects if obj.type == "MESH"]
    if not objects:
        raise ValueError(f"The Asset Lab mesh at {path} contains no mesh objects")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        transform = Matrix.Rotation(math.radians(yaw), 4, "Z") @ obj.matrix_world
        obj.parent = None
        obj.matrix_world = Matrix.Identity(4)
        obj.data.transform(transform)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    base = objects[0]
    coordinates = [vertex.co for vertex in base.data.vertices]
    low = Vector([min(point[i] for point in coordinates) for i in range(3)])
    high = Vector([max(point[i] for point in coordinates) for i in range(3)])
    center = (low + high) / 2
    base.data.transform(Matrix.Scale(2.0 / (high.z - low.z), 4)
                        @ Matrix.Translation((-center.x, -center.y, -low.z)))
    base.data.update()
    base.name = "Asset Lab · painted body"
    for material in base.data.materials:
        if not material.use_nodes:
            continue
        nodes = material.node_tree.nodes
        surface = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
        metallic = surface.inputs["Metallic"]
        for link in list(metallic.links):
            material.node_tree.links.remove(link)
        metallic.default_value = .12
        color = surface.inputs["Base Color"]
        if color.is_linked:
            color_node = color.links[0].from_node
            color_node.select = True
            nodes.active = color_node
    return base


def body_joints():
    joints = {name: Vector(point) for name, point in {
        "pelvis": (0.0, .025, .94), "waist": (0.0, .022, 1.128),
        "ribs": (0.0, .015, 1.372), "neck": (0.0, .013, 1.65),
        "head": (0.0, .004, 1.755), "crown": (0.0, .01, 1.988),
    }.items()}
    for side, sign in SIDES.items():
        joints[side] = {
            "arm": [Vector((sign * x, y, z)) for x, y, z in (
                (.235, .047, 1.582), (.349, .039, 1.328),
                (.462, -.030, 1.063), (.474, -.058, .957),
            )],
            "leg": [Vector((sign * x, y, z)) for x, y, z in (
                (.147, .044, 1.024), (.199, .005, .667),
                (.240, .090, .158), (.302, -.157, .061),
            )],
        }
    return joints


def smooth(low, high, value):
    t = min(1.0, max(0.0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def segment_distance_along(start, end, point):
    axis = (end - start).normalized()
    return (point - start).dot(axis)


def arm_weight(point, side, joints):
    x, _, z = point
    shoulder, elbow, wrist, _ = joints[side]["arm"]
    separation = (.228 + .26 * max(1.57 - z, 0.0))
    arm = smooth(separation - .025, separation + .082, abs(x))
    arm *= smooth(.88, 1.00, z) * (1.0 - smooth(1.693, 1.755, z))
    forearm = smooth(-.070, .066, segment_distance_along(elbow, wrist, point))
    plate = smooth(1.45, 1.59, z) * smooth(.235, .355, abs(x))
    forearm *= 1.0 - plate
    upper = 1.0 - forearm
    return {
        f"Upper arm.{side}": arm * upper * (1 - plate),
        f"Pauldron.{side}": arm * upper * plate,
        f"Forearm.{side}": arm * forearm,
    }, arm


def weights_at(point, joints):
    x, _, z = point
    side = "L" if x >= 0 else "R"
    weights, arm = arm_weight(point, side, joints)
    base = 1.0 - arm
    head = smooth(1.623, 1.764, z)
    neck = smooth(1.583, 1.669, z) * (1 - head)
    legs = 1.0 - smooth(.845, 1.125, z)
    waist = smooth(1.072, 1.268, z)
    chest = smooth(1.29, 1.464, z)
    weights.update({
        "Head": base * head,
        "Neck": base * neck,
        "Chest": base * (1 - neck - head) * chest,
        "Spine": base * (1 - chest) * waist,
        "Pelvis": base * (1 - waist) * (1 - legs),
    })
    _, knee, ankle, toes = joints[side]["leg"]
    shin = smooth(-.055, .10, segment_distance_along(knee, ankle, point))
    boot = smooth(-.052, .072, segment_distance_along(ankle, toes, point))
    boot = max(boot * (1.0 - smooth(.14, .24, z)), 1.0 - smooth(.102, .165, z))
    weights[f"Thigh.{side}"] = base * legs * (1 - shin)
    weights[f"Shin.{side}"] = base * legs * shin * (1 - boot)
    weights[f"Boot.{side}"] = base * legs * shin * boot
    active = {name: value for name, value in weights.items() if value > .003}
    total = sum(active.values())
    return {name: value / total for name, value in active.items()}


def part_at(point, joints):
    x, _, z = point
    side = "L" if x > 0 else "R"
    _, elbow, wrist, _ = joints[side]["arm"]
    _, _, ankle, _ = joints[side]["leg"]
    if z < 1.104 and abs(x) > .40 and segment_distance_along(wrist, wrist * 2 - elbow, point) > .008:
        return None
    if z > 1.881 and abs(x) < .164:
        return "头巾 · headwrap and crest"
    if 1.506 < z < 1.756 and abs(x) > .205:
        return f"肩甲 · shoulder plate {side}"
    if 1.077 < z < 1.337 and abs(x) > .325 and segment_distance_along(elbow, wrist, point) > .035:
        return f"护臂 · bracer {side}"
    if z < ankle.z + .04:
        return f"靴 · boot {side}"
    if z < .728:
        return f"胫甲 · greave {side}"
    return "身甲与绿袍 · painted body and tunic"


def skin(base, rig, joints):
    data = base.data
    weights = [weights_at(vertex.co, joints) for vertex in data.vertices]
    coordinates = [taper_forearm(vertex.co, joints, weights[vertex.index]) for vertex in data.vertices]
    faces_by_part = {}
    for polygon in data.polygons:
        name = part_at(polygon.center, joints)
        if name is not None:
            faces_by_part.setdefault(name, []).append(polygon)

    for name, polygons in faces_by_part.items():
        mapping = {}
        source_indices = []
        faces = []
        for polygon in polygons:
            face = []
            for vertex in polygon.vertices:
                if vertex not in mapping:
                    mapping[vertex] = len(source_indices)
                    source_indices.append(vertex)
                face.append(mapping[vertex])
            faces.append(face)
        obj = mesh(name, [coordinates[i] for i in source_indices], faces, list(data.materials),
                   [polygon.material_index for polygon in polygons])

        for layer in data.uv_layers:
            uv = obj.data.uv_layers.new(name=layer.name)
            for face, original in zip(obj.data.polygons, polygons):
                for loop, source in zip(face.loop_indices, original.loop_indices):
                    uv.uv[loop].vector = layer.uv[source].vector
        normals = [data.corner_normals[loop].vector
                   for polygon in polygons for loop in polygon.loop_indices]
        obj.data.normals_split_custom_set(normals)

        groups = {}
        for index, source in enumerate(source_indices):
            for name, value in weights[source].items():
                if name not in groups:
                    groups[name] = obj.vertex_groups.new(name=name)
                groups[name].add([index], value, "REPLACE")
        if name_needs_sleeve(obj.name):
            add_sleeve_folds(obj, rig, joints)
        bind_mesh(obj, rig)
    bpy.data.objects.remove(base, do_unlink=True)
    bpy.data.meshes.remove(data)


def taper_forearm(point, joints, weights):
    side = "L" if point.x >= 0 else "R"
    _, elbow, wrist, _ = joints[side]["arm"]
    direction = wrist - elbow
    t = (point - elbow).dot(direction) / direction.length_squared
    radial = point - (elbow + t * direction)
    amount = .12 * weights.get(f"Forearm.{side}", 0) * smooth(.22, .93, t)
    return point - radial * amount


def name_needs_sleeve(name):
    return name.startswith(("身甲", "护臂", "肩甲"))


def add_sleeve_folds(obj, rig, joints):
    obj.shape_key_add(name="Rest")
    for side in SIDES:
        key = obj.shape_key_add(name=f"Sleeve fold {side}")
        start, hinge, end, _ = joints[side]["arm"]
        axis = (end - start).normalized()
        for source, target in zip(obj.data.vertices, key.data):
            point = source.co
            along = (point - hinge).dot(axis)
            radial = point - (hinge + along * axis)
            width = radial.length
            mask = math.exp(-((along + .037) / .058) ** 2)
            mask *= smooth(.22, .37, SIDES[side] * point.x) * (1 - smooth(.10, .17, width))
            target.co = point + (radial.normalized() * .019 - axis * .014) * mask
        drive(key, "value", rig, f"Sleeve {side}")
