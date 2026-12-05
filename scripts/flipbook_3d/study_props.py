"""Build the separately editable props and cloth for the Blender study."""

from math import cos, pi, sin, tau

import bpy
from mathutils import Matrix, Vector


def painted(name, dark, light, roughness, metallic=0.0, grain=7.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*light, 1)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    surface = nodes.get("Principled BSDF")
    surface.inputs["Metallic"].default_value = metallic
    surface.inputs["Roughness"].default_value = roughness
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = grain
    noise.inputs["Detail"].default_value = 2.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.19
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*light, 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs[0], surface.inputs["Base Color"])
    return material


def palette():
    return {
        "gold": painted("Chased warm gold", (.12, .045, .008), (.66, .37, .095), .38, .48),
        "border": painted("Gold edge highlights", (.31, .15, .031), (.83, .54, .166), .33, .39),
        "bronze": painted("Oxidized bronze", (.06, .022, .008), (.26, .111, .027), .51, .29),
        "steel": painted("Bladed steel", (.055, .071, .085), (.24, .28, .316), .34, .57),
        "edge": painted("Honed edge", (.23, .29, .34), (.71, .79, .84), .26, .57),
        "black": painted("Dark wrapped hide", (.014, .009, .008), (.052, .037, .027), .64),
        "wine": painted("Wine", (.068, .006, .010), (.16, .019, .023), .24),
        "silk": painted("Crimson silk", (.17, .004, .006), (.68, .022, .023), .51, grain=5),
        "silk_edge": painted("Crimson silk hems", (.174, .007, .007), (.54, .052, .026), .50),
        "cape": painted("Malachite cape embroidery", (.006, .057, .028), (.023, .205, .090), .66),
        "hem": painted("Ochre cloth hems", (.19, .068, .012), (.59, .30, .069), .55),
        "skin": painted("Hand skin", (.23, .088, .044), (.48, .225, .124), .63),
    }


def mesh(name, vertices, faces, materials, indices=None, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    for material in materials:
        data.materials.append(material)
    for face in data.polygons:
        face.use_smooth = smooth
        if indices is not None:
            face.material_index = indices[face.index]
    return obj


def lathe(name, profile, materials, sides=48):
    vertices = []
    for radius, z, _ in profile:
        vertices.extend((radius * cos(angle * tau / sides), radius * sin(angle * tau / sides), z)
                        for angle in range(sides))
    faces, indices = [], []
    for row in range(len(profile) - 1):
        start = row * sides
        for side in range(sides):
            a, b = start + side, start + (side + 1) % sides
            faces.append((a, b, b + sides, a + sides))
            indices.append(profile[row][2])
    faces.extend([tuple(reversed(range(sides))), tuple(range(len(vertices) - sides, len(vertices)))])
    indices.extend([profile[0][2], profile[-1][2]])
    return mesh(name, vertices, faces, materials, indices)


def cord(name, points, radius, material):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 2
    data.resolution_u = 12
    path = data.splines.new("POLY")
    path.points.add(len(points) - 1)
    for target, point in zip(path.points, points):
        target.co = (*point, 1.0)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(material)
    return obj


def sword(materials):
    sections = [
        (.117, 0, .059, .016), (.160, 0, .070, .017), (.300, .004, .073, .016),
        (.495, .017, .080, .014), (.710, .046, .090, .013), (.900, .090, .088, .010),
        (1.046, .140, .064, .007), (1.140, .195, .029, .004), (1.192, .240, .001, .001),
    ]
    vertices = []
    for z, center, width, depth in sections:
        for x, y in ((-1, 0), (-.77, 1), (.64, 1), (1, 0), (.64, -1), (-.77, -1)):
            vertices.append((center + x * width, y * depth, z))
    faces, slots = [], []
    for row in range(len(sections) - 1):
        for side in range(6):
            i = row * 6 + side
            j = row * 6 + (side + 1) % 6
            faces.append((i, j, j + 6, i + 6))
            slots.append(0 if side in (1, 4) else 1)
    faces += [tuple(reversed(range(6))), tuple(range(len(vertices) - 6, len(vertices)))]
    slots += [0, 1]
    blade = mesh("古锭刀 · steel and edge", vertices, faces,
                 [materials["steel"], materials["edge"]], slots, smooth=False)
    grip = lathe("古锭刀 · wrapped grip and pommel", [
        (.018, -.254, 1), (.035, -.238, 2), (.046, -.220, 1), (.039, -.204, 2),
        (.031, -.188, 0), (.032, -.168, 0), (.031, .051, 0), (.038, .073, 2),
        (.038, .090, 1), (.052, .112, 2), (.043, .135, 1),
    ], [materials["black"], materials["gold"], materials["border"]])

    wrap = cord("古锭刀 · grip braid", [
        (.033 * cos(t * tau * 9 / 160), .033 * sin(t * tau * 9 / 160), -.191 + .258 * t / 160)
        for t in range(161)
    ], .0038, materials["bronze"])
    details = [blade, grip, wrap]
    for sign in (-1, 1):
        guard = mesh("古锭刀 · wing guard", [
            (sign * x, y, z) for y in (-.027, .027)
            for x, z in ((0, .076), (.086, .076), (.137, .140), (.128, .187), (.076, .133), (0, .143))
        ], [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)]
            + [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)],
            [materials["gold"]], smooth=False)
        bevel = guard.modifiers.new("Guard bevel", "BEVEL")
        bevel.width, bevel.segments = .007, 3
        details.append(guard)
    for sign in (-1, 1):
        for shift in (-.021, .021):
            details.append(cord("古锭刀 · gold vine", [
                (.195 * (z / 1.14) ** 2.75 + shift + .013 * sin(z * tau / .126),
                 sign * (.019 - .008 * z), z)
                for z in [.19 + i * .71 / 110 for i in range(111)]
            ], .0023, materials["gold"]))
    return details


# The contact point is on the rim edge at local +Y.
CUP_RADIUS = .087


def cup(materials):
    profile = [
        (.038, -.207, 0), (.056, -.200, 1), (.052, -.189, 2), (.027, -.177, 0),
        (.022, -.155, 1), (.035, -.142, 1), (.042, -.123, 2), (.055, -.111, 0),
        (.066, -.087, 1), (.071, -.051, 0), (.081, -.018, 1), (CUP_RADIUS, -.009, 2),
        (CUP_RADIUS, 0, 2), (.077, 0, 1), (.073, -.017, 0), (.061, -.069, 0),
        (.043, -.119, 0), (.016, -.127, 0),
    ]
    goblet = lathe("酒杯 · open bronze bowl", profile,
                   [materials["bronze"], materials["gold"], materials["border"]])
    surface = lathe("酒杯 · wine surface", [
        (.060, -.078, 0), (.061, -.073, 0),
    ], [materials["wine"]])
    emblems = []
    for step in range(8):
        angle = step * tau / 8
        emblems.append(cord("酒杯 · relief", [
            ((.070 - .007 * sin(t)) * cos(angle + .16 * cos(t)),
             (.070 - .007 * sin(t)) * sin(angle + .16 * cos(t)), -.078 + .026 * sin(t))
            for t in [i * tau / 29 for i in range(30)]
        ], .0027, materials["gold"]))
    return [goblet, surface, *emblems]


def cloth(name, width_steps, length_steps, point, settled, materials):
    vertices = [point(col / width_steps, row / length_steps, 0.0, 0.0)
                for row in range(length_steps + 1) for col in range(width_steps + 1)]
    faces, slots = [], []
    for row in range(length_steps):
        for col in range(width_steps):
            index = row * (width_steps + 1) + col
            faces.append((index, index + 1, index + width_steps + 2, index + width_steps + 1))
            slots.append(int(col in (0, width_steps - 1) or row == length_steps - 1))
    obj = mesh(name, vertices, faces, materials, slots)
    obj.shape_key_add(name="Rest")
    for name, wind, lift in (("Wind", 1.0, 0.0), ("Lift", 0.0, 1.0)):
        key = obj.shape_key_add(name=name)
        key.slider_min = -1.0
        for index, vertex in enumerate(key.data):
            row, col = divmod(index, width_steps + 1)
            vertex.co = point(col / width_steps, row / length_steps, wind, lift)
    key = obj.shape_key_add(name="Settled")
    for index, vertex in enumerate(key.data):
        row, col = divmod(index, width_steps + 1)
        vertex.co = settled(col / width_steps, row / length_steps)
    solidify = obj.modifiers.new("Cloth thickness", "SOLIDIFY")
    solidify.thickness = .006
    return obj


def cape(materials):
    def point(u, t, wind, lift):
        cross = 2 * u - 1
        pleat = sin(u * tau * 3.8 + 1.3 * t) * (.025 + .042 * t)
        x = (.322 + .18 * t) * cross + (.25 + .16 * wind) * t ** 1.3 + .056 * sin(pi * t)
        y = .204 + (.68 + .29 * lift + .085 * wind) * t ** 1.18 + .18 * t * cross + pleat
        z = 1.534 - (1.005 - .20 * lift) * t + .08 * cross * t + .065 * sin(pi * u) * t + .54 * pleat
        z += (.065 * sin(u * tau * 1.6 - .83) - .04 * cross ** 2) * t ** 3
        return x, y, z

    def settled(u, t):
        cross = 2 * u - 1
        pleat = sin(u * tau * 3.8 + .7 * t) * (.025 + .015 * t)
        return ((.322 + .14 * t) * cross + .05 * t, .204 - .15 * t ** 1.2 - .056 * abs(cross) * t + pleat,
                1.534 - 1.18 * t + .042 * cross * t + .54 * pleat)

    return cloth("披风 · pleated cloth", 40, 27, point, settled,
                 [materials["cape"], materials["hem"]])


def ribbons(materials):
    def strip(second):
        def point(u, t, wind, lift):
            x = .075 + (.25 + .145 * wind + second * .083) * t + .045 * sin(tau * t - second) * t
            y = .081 + (.91 - second * .14 + .14 * lift) * t
            z = 1.934 - .045 * second - (.14 + .16 * second - .13 * lift) * t
            z += (.096 + .046 * wind) * sin(t * tau * 1.24 - second * .76) * t ** .79
            half_width = (.041 + .017 * sin(pi * t)) * (1 - t ** 3) + .001
            edge = (2 * u - 1) * half_width
            twist = .46 * sin(t * tau * 1.12 - second * .64) * t
            return x + .37 * edge, y + .065 * sin(pi * t + second * .6) * t + twist * edge, z + edge

        def settled(u, t):
            edge = (2 * u - 1) * ((.036 + .011 * sin(pi * t)) * (1 - t ** 3) + .001)
            x = .075 + (.22 + .084 * second) * t + .055 * sin(t * tau) * t
            y = .081 + .102 * sin(pi * t) + .018 * t
            z = 1.934 - .045 * second - (.66 - .11 * second) * t + .051 * sin(t * tau) * t
            return x + edge, y + .22 * edge, z

        return cloth(f"头巾 · ribbon {second + 1}", 8, 28, point, settled,
                     [materials["silk"], materials["silk_edge"]])

    return [strip(0), strip(1)]


def scarf_knot(materials):
    knot = lathe("头巾 · silk knot", [
        (.008, -.050, 0), (.036, -.033, 0), (.043, -.009, 0),
        (.041, .013, 0), (.029, .030, 0), (.006, .043, 0),
    ], [materials["silk"]], sides=24)
    knot.data.transform(Matrix.Translation((.067, .102, 1.93)))
    return knot


def tube_vertices(points, radii, sides):
    vertices = []
    for i, point in enumerate(points):
        tangent = Vector(points[min(i + 1, len(points) - 1)]) - Vector(points[max(i - 1, 0)])
        across = tangent.normalized().cross(Vector((1, 0, 0))).normalized()
        normal = tangent.normalized().cross(across)
        for side in range(sides):
            angle = side * tau / sides
            vertices.append(Vector(point) + radii[i] * (cos(angle) * across + sin(angle) * normal))
    return vertices


def tube(name, points, radii, material, sides=8):
    vertices = tube_vertices(points, radii, sides)
    faces = [(row * sides + side, row * sides + (side + 1) % sides,
              (row + 1) * sides + (side + 1) % sides, (row + 1) * sides + side)
             for row in range(len(points) - 1) for side in range(sides)]
    faces += [tuple(reversed(range(sides))), tuple(range(len(vertices) - sides, len(vertices)))]
    return mesh(name, vertices, faces, [material])


def relaxed_shape(obj, points, radii):
    obj.shape_key_add(name="Grip")
    key = obj.shape_key_add(name="Relaxed")
    for vertex, position in zip(key.data, tube_vertices(points, radii, 8), strict=True):
        vertex.co = position


def glove(side, materials):
    # The palm widens across the knuckles and tapers into the wrist.
    sides = 16
    rings = [
        (-.014, .032, 0.0, .023), (.009, .038, -.004, .026),
        (.038, .046, -.012, .029), (.064, .050, -.021, .023),
        (.084, .045, -.029, .016),
    ]
    vertices = [(width * cos(angle * tau / sides), y, center + depth * sin(angle * tau / sides))
                for y, width, center, depth in rings for angle in range(sides)]
    faces = []
    for row in range(len(rings) - 1):
        start = row * sides
        for angle in range(sides):
            a = start + angle
            b = start + (angle + 1) % sides
            faces.append((a, a + sides, b + sides, b))
    faces += [tuple(range(sides)), tuple(reversed(range(len(vertices) - sides, len(vertices))))]
    palm = mesh(f"Hand {side} · leather palm", vertices, faces, [materials["black"]])
    finger_meshes = [palm]
    thumb_side = 1 if side == "R" else -1
    proportions = [(.037, 1.00, .012), (.012, 1.08, .013), (-.013, 1.01, .012), (-.037, .86, .010)]
    for index, (offset, reach, radius) in enumerate(proportions):
        x = thumb_side * offset
        radii = [radius * factor for factor in (1, 1, .98, .86, .78, .66)]
        finger = tube(f"Hand {side} · finger {index + 1}", [
            (x, .066, -.035), (x, .091, -.041), (x, .108 + .013 * reach, -.025),
            (x * .98, .114, .009), (x * .95, .098, .032), (x * .92, .077 - .007 * reach, .036),
        ], radii, materials["skin"])
        relaxed_shape(finger, [
            (x, .066, -.035), (x * 1.02, .087, -.036),
            (x * 1.04, .066 + .048 * reach, -.033), (x * 1.04, .066 + .068 * reach, -.025),
            (x * 1.02, .066 + .086 * reach, -.014), (x * .98, .066 + .095 * reach, .001),
        ], radii)
        finger_meshes.append(finger)
    thumb_x = .042 * thumb_side
    radii = [.016, .015, .014, .012, .009]
    thumb = tube(f"Hand {side} · thumb", [
        (thumb_x, .031, -.013), (thumb_x * 1.29, .050, .006), (thumb_x * 1.16, .074, .031),
        (thumb_x * .75, .086, .039), (thumb_x * .36, .087, .037),
    ], radii, materials["skin"])
    relaxed_shape(thumb, [
        (thumb_x, .031, -.013), (thumb_x * 1.22, .050, -.003), (thumb_x * 1.28, .074, .004),
        (thumb_x * 1.23, .095, .011), (thumb_x * 1.12, .112, .018),
    ], radii)
    finger_meshes.append(thumb)
    return finger_meshes


def glove_cuff(side, materials):
    cuff = lathe(f"Hand {side} · padded cuff", [
        (.050, -.053, 0), (.049, -.043, 0), (.046, -.028, 1), (.044, -.024, 0),
        (.041, -.010, 0), (.040, .012, 0), (.037, .033, 0),
    ], [materials["black"], materials["bronze"]], sides=24)
    cuff.data.transform(Matrix.Diagonal((1.01, 1., .86, 1.)) @ Matrix.Rotation(-pi / 2, 4, "X"))
    return cuff
