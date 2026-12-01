"""Conventional Spine cutout rig, with key poses measured from selected concepts.

Original generated PNGs remain unchanged. Alpha-component analysis constructs
atlas regions and vector mesh outlines; this script does not edit raster pixels.
"""
import hashlib
import json
import math
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from scipy.spatial import Delaunay
from spine_pose_math import BONES, constrain_legs, pose_scale, world_points

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'mvp/assets/spine/xusheng'
RIG = BONES + [('hip_armor', 'pelvis', 'pelvis', None), ('weapon_palm', 'weapon_hand', 'grip', None),
               ('weapon_shoulder_bridge', 'root', None, None),
               ('free_shoulder_bridge', 'root', None, None),
               ('weapon_wrist_bridge', 'root', None, None)]
NAMES = ['root'] + [b[0] for b in RIG]
ORDER = ['cape', 'scarf', 'rear_thigh', 'rear_shin', 'rear_foot',
         'leading_thigh', 'leading_shin', 'leading_foot', 'hip_armor',
         'torso', 'head', 'weapon_upper_arm', 'free_upper_arm',
         'weapon_forearm', 'free_forearm', 'weapon', 'weapon_hand',
         'cup', 'wine_card', 'chain', 'free_hand']
BASE_EVENTS = ['flame_start', 'flame_end', 'engine_start', 'engine_stop',
               'activate_shield', 'deactivate_shield']


def rig_transform(points, head_angle=90., cup_angle=-90., body_width=None, hip_angle=90.):
    result = {'root': (np.zeros(2), 0., 1., 1.)}
    for name, parent, start, end in RIG:
        if name.endswith('shoulder_bridge'):
            # Inside the breastplate: only the short sleeve span outside the
            # torso remains visible. Existing anatomical pivots are untouched.
            p = points['pelvis']*.22 + points['neck']*.78
            direction = points['ws' if name.startswith('weapon') else 'fs']-p
        elif name == 'weapon_wrist_bridge':
            p = points['ww']
            direction = points.get('palm', points['grip'])-p
        else:
            p = points[start]
            direction = points[end]-p if end else np.array([0., 36.])
        if name in ('weapon_hand', 'free_hand', 'weapon_palm'):
            direction = (points['ww']-points['we'] if name in ('weapon_hand', 'weapon_palm')
                         else points['fw']-points['fe'])
            direction = direction/max(np.linalg.norm(direction), .01)*20
            if name == 'free_hand' and 'support_grip' in points:
                direction = points['support_grip']-p
                direction = direction/max(np.linalg.norm(direction), .01)*20
            if name == 'weapon_palm':
                p = points.get('palm', p)
        angle = math.atan2(direction[1], direction[0])
        length = max(float(np.linalg.norm(direction)), 1.)
        if name == 'head':
            angle, length = math.radians(head_angle), 36.
        if name == 'cup':
            angle, length = math.radians(cup_angle), 60.
        if name == 'hip_armor':
            angle, length = math.radians(hip_angle), 100.
        width = (body_width if body_width is not None else float(np.linalg.norm(points['ws']-points['fs']))) if name == 'pelvis' else 1.
        result[name] = (p, angle, length, width)
    return result


def monotone_interpolate(frames, values, index, fraction):
    """Cubic Hermite interpolation that passes through poses without stopping at each one.

    Tangents are zero at clip endpoints and at local extrema. This keeps planted
    feet and blade reversals controlled while avoiding smoothstep's repeated
    stop-start motion between every authored pose.
    """
    times = [float(frame['time']) for frame in frames]
    left, right = index, index + 1
    duration = times[right] - times[left]

    def tangent(i):
        if i == 0 or i == len(values) - 1:
            return 0.0
        before = (values[i] - values[i-1]) / (times[i] - times[i-1])
        after = (values[i+1] - values[i]) / (times[i+1] - times[i])
        if before * after <= 0.0:
            return 0.0
        return 2.0 * before * after / (before + after)

    a, b = values[left], values[right]
    m0, m1 = tangent(left), tangent(right)
    u = fraction
    h00 = 2*u**3 - 3*u**2 + 1
    h10 = u**3 - 2*u**2 + u
    h01 = -2*u**3 + 3*u**2
    h11 = u**3 - u**2
    return h00*a + h10*duration*m0 + h01*b + h11*duration*m1


def place_support_hand(points, clip, time):
    if 'support_grip_at' not in clip:
        return
    start = clip['support_grip_at']
    blend = float(np.clip((time-start)/.10, 0., 1.))
    if blend == 0:
        return
    blade = points['tip']-points['grip']
    axis = blade/max(float(np.linalg.norm(blade)), .01)
    grip = points['grip']-axis*31
    forearm = points['fw']-points['fe']
    wrist = grip-forearm/max(float(np.linalg.norm(forearm)), .01)*16
    points['fw'] += (wrist-points['fw'])*blend
    points['support_grip'] = points['fw']+forearm*(1-blend)+(grip-points['fw'])*blend


def evaluate(clip, time, leg_chains=()):
    frames = clip['frames']
    if time >= frames[-1]['time']:
        f = frames[-1]
        points = world_points(f, clip['scale'])
        constrain_legs(points, leg_chains)
        place_support_hand(points, clip, time)
        return rig_transform(points, f.get('head_angle', 90), f.get('cup_angle', -90),
                             f['body_width']*pose_scale(f, clip['scale']), f.get('hip_angle', 90)), len(frames)-1
    for i in range(len(frames)-1):
        if time <= frames[i+1]['time']:
            a, b = frames[i:i+2]
            fraction = (time-a['time'])/(b['time']-a['time'])
            world = [world_points(frame, clip['scale']) for frame in frames]
            points = {
                key: np.array([monotone_interpolate(frames, [pose[key][axis] for pose in world], i, fraction)
                               for axis in range(2)])
                for key in world[0]
            }
            blade_vectors = [pose['tip']-pose['grip'] for pose in world]
            angles = []
            for vector in blade_vectors:
                raw = math.atan2(vector[1], vector[0])
                angles.append(raw if not angles else angles[-1]+((raw-angles[-1]+math.pi) % (2*math.pi)-math.pi))
            angle = monotone_interpolate(frames, angles, i, fraction)
            lengths = [float(np.linalg.norm(vector)) for vector in blade_vectors]
            length = monotone_interpolate(frames, lengths, i, fraction)
            points['tip'] = points['grip']+np.array([math.cos(angle), math.sin(angle)])*length
            def angle_field(key, default):
                values = []
                for frame in frames:
                    raw = float(frame.get(key, default))
                    values.append(raw if not values else values[-1]+((raw-values[-1]+180) % 360-180))
                return monotone_interpolate(frames, values, i, fraction)
            widths = [float(frame['body_width'])*pose_scale(frame, clip['scale']) for frame in frames]
            width = monotone_interpolate(frames, widths, i, fraction)
            constrain_legs(points, leg_chains)
            place_support_hand(points, clip, time)
            return rig_transform(points, angle_field('head_angle', 90), angle_field('cup_angle', -90),
                                 width, angle_field('hip_angle', 90)), i
    raise AssertionError(time)


def local_position(pose, name, parent, setup):
    delta = pose[name][0]-pose[parent][0]
    angle = pose[parent][1]
    c, s = math.cos(angle), math.sin(angle)
    sx, sy = pose[parent][2]/setup[parent][2], pose[parent][3]/setup[parent][3]
    return np.array([(c*delta[0]+s*delta[1])/sx, (-s*delta[0]+c*delta[1])/sy])


def mesh_vertex(part_name, bone_name, x, y, setup, skin_weights):
    """Bind the joint bands to both neighboring bones while preserving bind pose."""
    primary_index = NAMES.index(bone_name)
    settings = skin_weights.get(part_name)
    if not settings:
        return [1, primary_index, round(float(x), 6), round(float(y), 6), 1.]

    length = max(float(setup[bone_name][2]), 1.0)
    band = max(float(settings['blend_length']), 0.01) * length
    candidates = []
    start_bone = settings.get('start_bone')
    end_bone = settings.get('end_bone')
    if start_bone:
        amount = max(0.0, min(1.0, (band - x) / band))
        if amount > 0.0:
            candidates.append((float(settings['max_weight']) * amount * amount * (3.0 - 2.0 * amount), start_bone))
    if end_bone:
        amount = max(0.0, min(1.0, (x - (length - band)) / band))
        if amount > 0.0:
            candidates.append((float(settings['max_weight']) * amount * amount * (3.0 - 2.0 * amount), end_bone))
    if not candidates:
        return [1, primary_index, round(float(x), 6), round(float(y), 6), 1.]

    neighbor_weight, neighbor_name = max(candidates, key=lambda item: item[0])
    if neighbor_weight < 0.001:
        return [1, primary_index, round(float(x), 6), round(float(y), 6), 1.]

    origin, angle = setup[bone_name][0], setup[bone_name][1]
    c, s = math.cos(angle), math.sin(angle)
    world = origin + np.array([c*x - s*y, s*x + c*y])
    neighbor_origin, neighbor_angle = setup[neighbor_name][0], setup[neighbor_name][1]
    nc, ns = math.cos(neighbor_angle), math.sin(neighbor_angle)
    delta = world - neighbor_origin
    neighbor_x = nc*delta[0] + ns*delta[1]
    neighbor_y = -ns*delta[0] + nc*delta[1]
    return [2, NAMES.index(neighbor_name), round(float(neighbor_x), 6), round(float(neighbor_y), 6), round(neighbor_weight, 6),
            primary_index, round(float(x), 6), round(float(y), 6), round(1.0-neighbor_weight, 6)]


def component_mesh(mask):
    contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    points = []
    for contour in contours:
        points.extend(cv2.approxPolyDP(contour, .6, True)[:, 0].tolist())
    h, w = mask.shape
    for y in range(4, h-2, 12):
        for x in range(4, w-2, 12):
            if mask[y, x]:
                points.append([x, y])
    points = np.unique(np.array(points, float), axis=0)
    valid = cv2.dilate(mask, np.ones((3, 3), np.uint8))
    kept = []
    for tri in Delaunay(points).simplices:
        v = points[tri]
        samples = [v.mean(axis=0)] + [(v[i]+v[(i+1)%3])/2 for i in range(3)]
        if all(valid[min(h-1, int(p[1]+.5)), min(w-1, int(p[0]+.5))] for p in samples):
            kept.extend(map(int, tri))
    return points, kept


def joint_fill_mesh(definition, setup, patch_rect):
    """A small textured capsule under the painted parts, in native Spine data.

    Full arm spans provide continuous hidden sleeve material. Circular joint
    caps overlap their neighbours through flexion.
    """
    bone = definition['bone']
    length = setup[bone][2]
    x0 = definition.get('start', 0.)*length
    x1 = definition.get('end', 1.)*length
    radius = definition['radius']
    if abs(x1-x0) < 1e-8:
        outline = [(x0+radius*math.cos(a), radius*math.sin(a))
                   for a in np.linspace(0, 2*math.pi, 32, endpoint=False)]
    else:
        outline = [(x0+radius*math.cos(a), radius*math.sin(a))
                   for a in np.linspace(math.pi/2, math.pi*1.5, 17)]
        outline += [(x1+radius*math.cos(a), radius*math.sin(a))
                    for a in np.linspace(math.pi*1.5, math.pi*2.5, 17)]
    points = [((x0+x1)/2, 0.)]+outline
    vertices, uvs, triangles = [], [], []
    for x, y in points:
        vertices.extend([1, NAMES.index(bone), float(x), float(y), 1.])
        uvs.extend([(x-x0+radius)/(x1-x0+2*radius), .5-y/(2*radius)])
    for i in range(len(outline)):
        triangles.extend([0, i+1, (i+1) % len(outline)+1])
    return {'type': 'mesh', 'path': definition['texture'], 'uvs': uvs,
            'triangles': triangles, 'vertices': vertices, 'hull': 0,
            'width': patch_rect[2], 'height': patch_rect[3]}


def main():
    poses = json.loads((OUT/'poses.json').read_text(encoding='utf-8'))
    binding = json.loads((OUT/'parts_binding.json').read_text(encoding='utf-8'))
    image = Image.open(OUT/binding['sheet']).convert('RGBA')
    alpha = np.array(image)[:, :, 3]
    count, labels, stats, centers = cv2.connectedComponentsWithStats((alpha>70).astype(np.uint8), 8)
    components = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA]>700]
    assert len(components) == 20, f'Expected 20 separated parts; found {len(components)}'
    charge = poses['clips']['charge']
    bind = poses.get('bind_pose', charge['frames'][-1])
    bind_scale = pose_scale(bind, charge['scale'])
    setup = rig_transform(world_points(bind, bind_scale), body_width=bind['body_width']*bind_scale)
    leg_lengths = poses.get('leg_lengths', {})
    bones = [{'name': 'root'}]
    for name, parent, _, _ in RIG:
        offset = local_position(setup, name, parent, setup)
        bones.append({'name': name, 'parent': parent, 'inherit': 'onlyTranslation',
                      'x': round(float(offset[0]), 6), 'y': round(float(offset[1]), 6),
                      'rotation': math.degrees(setup[name][1]), 'length': setup[name][2]})
    atlas = [binding['sheet'], f'size: {image.width},{image.height}', 'format: RGBA8888', 'filter: Linear,Linear', 'repeat: none']
    attachments, metadata = {}, []
    used = set()
    for definition in binding['source_roles']:
        name, bone = definition['name'], definition['bone']
        cell = definition['grid_cell']
        center = np.array([((cell%5)+.5)*image.width/5, ((cell//5)+.5)*image.height/4])
        component = min((c for c in components if c not in used), key=lambda c: np.linalg.norm(centers[c]-center))
        used.add(component)
        x, y, w, h = map(int, stats[component, :4])
        mask = (labels[y:y+h, x:x+w] == component).astype(np.uint8)
        pts, triangles = component_mesh(mask)
        pts += [x, y]
        atlas.extend([name, '  rotate: false', f'  xy: {x},{y}', f'  size: {w},{h}', f'  orig: {w},{h}', '  offset: 0,0', '  index: -1'])
        origin = np.array(definition['anchor'], float)
        axis = np.array(definition['end'], float)-origin
        source_length = np.linalg.norm(axis)
        u = np.array([axis[0], -axis[1]])/source_length
        v = np.array([-u[1], u[0]])
        vertices, uvs = [], []
        for px, py in pts:
            delta = np.array([px-origin[0], origin[1]-py])
            xx = np.dot(delta, u)*setup[bone][2]/source_length
            yy = np.dot(delta, v)*definition['cross_scale']
            vertices.extend(mesh_vertex(name, bone, xx, yy, setup, binding.get('limb_skin_weights', {})))
            uvs.extend([round((px-x)/w, 8), round((py-y)/h, 8)])
        slot = 'free_hand' if name.startswith('free_hand_') else name
        attachments.setdefault(slot, {})[name] = {'type': 'mesh', 'path': name,
                'uvs': uvs, 'triangles': triangles, 'vertices': vertices, 'hull': 0, 'width': w, 'height': h}
        metadata.append({'part': name, 'bone': bone, 'rect': [x, y, w, h], 'vertices': len(pts), 'triangles': len(triangles)//3})
    # Reuse the open palm at the weapon-side wrist after the blade is dropped.
    open_palm = attachments['free_hand']['free_hand_open']
    vertices = open_palm['vertices'].copy()
    for i in range(1, len(vertices), 5):
        vertices[i] = NAMES.index('weapon_hand')
    attachments['weapon_hand']['weapon_hand_open'] = {**open_palm, 'vertices': vertices}
    # The selected wine card is a native atlas region from the untouched reference.
    atlas += ['', 'drink_b.png', 'size: 1224,1285', 'format: RGBA8888', 'filter: Linear,Linear', 'repeat: none',
              'wine_card', '  rotate: false', '  xy: 197,100', '  size: 33,51', '  orig: 33,51', '  offset: 0,0', '  index: -1', '']
    attachments['wine_card'] = {'wine_card': {'type': 'region', 'path': 'wine_card', 'width': 28, 'height': 43, 'rotation': 90}}
    # The iron-chain card for attack_flame lives on its own page so the
    # concept reference art stays untouched.
    atlas += ['', 'chain.png', 'size: 93,130', 'format: RGBA8888', 'filter: Linear,Linear', 'repeat: none',
              'iron_chain', '  rotate: false', '  xy: 0,0', '  size: 93,130', '  orig: 93,130', '  offset: 0,0', '  index: -1', '']
    attachments['chain'] = {'iron_chain': {'type': 'region', 'path': 'iron_chain', 'width': 40, 'height': 56, 'rotation': 90}}
    fill_groups = {
        'leg_joint_fill': binding['leg_joint_fill']['parts'],
        'arm_joint_fill': binding['arm_joint_fill']['parts'],
    }
    # Open another atlas page reference to the unchanged source sheet. Regions
    # reuse opaque cloth/skin samples, so no new raster asset is required.
    atlas += ['', binding['sheet'], f'size: {image.width},{image.height}',
              'format: RGBA8888', 'filter: Linear,Linear', 'repeat: none']
    patch_rects = {}
    for group in ('leg_joint_fill', 'arm_joint_fill'):
        for patch, rect in binding[group]['patches'].items():
            patch_rects[patch] = rect
    for patch, rect in patch_rects.items():
        x, y, w, h = rect
        assert np.array(image)[y:y+h, x:x+w, 3].min() > 240, patch
        atlas += [patch, '  rotate: false', f'  xy: {x},{y}', f'  size: {w},{h}',
                  f'  orig: {w},{h}', '  offset: 0,0', '  index: -1']
    atlas.append('')
    for fills in fill_groups.values():
        for fill in fills:
            attachments[fill['name']] = {fill['name']: joint_fill_mesh(fill, setup, patch_rects[fill['texture']])}
    slots = []
    for name in ORDER:
        if name == 'rear_thigh':
            slots.extend({'name': fill['name'], 'bone': fill['bone'], 'attachment': fill['name']}
                         for fill in fill_groups['leg_joint_fill'])
        if name == 'torso':
            slots.extend({'name': fill['name'], 'bone': fill['bone'],
                          'attachment': fill['name']} for fill in fill_groups['arm_joint_fill'])
        bone = next(d['bone'] for d in binding['source_roles'] if d['name'] == name) if name not in ('free_hand', 'wine_card', 'chain') else ('free_hand' if name == 'free_hand' else 'cup')
        slots.append({'name': name, 'bone': bone, 'attachment': 'free_hand_open' if name == 'free_hand' else ('iron_chain' if name == 'chain' else name),
                      'color': 'ffffff00' if name in ('cup', 'wine_card', 'chain') else 'ffffffff'})
    animations = {}
    for clip_name, clip in poses['clips'].items():
        bends = clip.get('leg_bends', {})
        leg_chains = [
            ((side+'h', side+'k', side+'a'), side+'t', lengths, bends.get(side, -1))
            for side, lengths in leg_lengths.items()
        ] if clip.get('fixed_legs') else ()
        times = sorted(set([round(t, 6) for t in np.arange(0, clip['duration'], 1/60)] + [f['time'] for f in clip['frames']] + [clip['duration']]))
        tracks = {n: {'translate': [], 'rotate': [], 'scale': []} for n in NAMES[1:]}
        last_angles = {}
        for time in times:
            pose, _ = evaluate(clip, time, leg_chains)
            for name, parent, _, _ in RIG:
                offset = local_position(pose, name, parent, setup)-local_position(setup, name, parent, setup)
                angle = math.degrees(pose[name][1]-setup[name][1])
                prior = last_angles.get(name, angle)
                angle = prior+((angle-prior+180) % 360-180)
                last_angles[name] = angle
                tracks[name]['translate'].append({'time': time, 'x': round(float(offset[0]), 6), 'y': round(float(offset[1]), 6)})
                tracks[name]['rotate'].append({'time': time, 'value': round(angle, 6)})
                tracks[name]['scale'].append({'time': time, 'x': round(pose[name][2]/setup[name][2], 7), 'y': round(pose[name][3]/setup[name][3], 7)})
        is_drink = clip_name == 'wind_up'
        is_flame = clip_name == 'attack_flame'
        voice_events = {
            'charge': [(0.05, 'voice_dash')],
            'attack_cleave': [(0.72, 'voice_heavy')],
            'attack_flame': [(0.4, 'voice_chain')],
            'wind_up': [(0.9, 'voice_wine')],
            'die': [(0.1, 'voice_die')],
        }.get(clip_name, [])
        slots_anim = {
            'free_hand': {'attachment': [{'name': 'free_hand_closed' if clip_name in ('wind_up', 'attack_cleave', 'attack_flame') else 'free_hand_open'}]},
            'cup': {'alpha': ([{'value': 0, 'curve': 'stepped'}, {'time': .20, 'value': 1}, {'time': clip['duration'], 'value': 1}] if is_drink else [{'value': 0}, {'time': clip['duration'], 'value': 0}])},
            'wine_card': {'alpha': ([{'value': 1, 'curve': 'stepped'}, {'time': .20, 'value': 0}, {'time': clip['duration'], 'value': 0}] if is_drink else [{'value': 0}, {'time': clip['duration'], 'value': 0}])},
            'chain': {'alpha': ([{'value': 0, 'curve': 'stepped'}, {'time': .30, 'value': 1}, {'time': 1.0, 'value': 1}, {'time': 1.01, 'value': 0}, {'time': clip['duration'], 'value': 0}] if is_flame else [{'value': 0}, {'time': clip['duration'], 'value': 0}])}}
        slots_anim.update(clip.get('slot_tracks', {}))
        anim = {'bones': tracks, 'slots': slots_anim}
        if voice_events:
            anim['events'] = [{'time': t, 'name': n} for t, n in voice_events]
        animations[clip_name] = anim
    result = {'skeleton': {'spine': '4.2.22', 'images': './', 'fps': 60, 'width': 900, 'height': 600}, 'bones': bones,
              'slots': slots, 'skins': [{'name': 'default', 'attachments': attachments}], 'animations': animations,
              'events': {n: {} for n in BASE_EVENTS + ['voice_dash', 'voice_heavy', 'voice_chain', 'voice_wine', 'voice_die']}}
    content = json.dumps(result, ensure_ascii=False, separators=(',', ':'))
    for name in ['xusheng.json', 'xusheng.spjson']:
        (OUT/name).write_text(content, encoding='utf-8')
    (OUT/'xusheng.atlas').write_text('\n'.join(atlas), encoding='utf-8')
    report = {'pipeline': 'conventional separated cutout parts', 'selection': poses['selection'], 'parts': metadata,
              'parts_sheet_sha256': hashlib.sha256((OUT/binding['sheet']).read_bytes()).hexdigest(), 'bones': len(bones), 'slots': len(slots),
              'leg_joint_fill': binding['leg_joint_fill'], 'arm_joint_fill': binding['arm_joint_fill']}
    (OUT/'build_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Built Spine 4.2: {len(bones)} bones, {len(slots)} slots, {len(metadata)} separate parts, {len(animations)} animations.')


if __name__ == '__main__':
    main()
