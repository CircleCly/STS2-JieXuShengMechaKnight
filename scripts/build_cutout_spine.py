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
from spine_pose_math import BONES, world_points, smoothstep

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'mvp/assets/spine/xusheng'
RIG = BONES + [('hip_armor', 'pelvis', 'pelvis', None), ('weapon_palm', 'weapon_hand', 'grip', None)]
NAMES = ['root'] + [b[0] for b in RIG]
ORDER = ['cape', 'scarf', 'rear_thigh', 'rear_shin', 'rear_foot',
         'leading_thigh', 'leading_shin', 'leading_foot', 'hip_armor',
         'torso', 'head', 'weapon_upper_arm', 'free_upper_arm',
         'weapon_forearm', 'free_forearm', 'weapon', 'weapon_hand',
         'cup', 'wine_card', 'chain', 'free_hand']
BASE_EVENTS = ['flame_start', 'flame_end', 'engine_start', 'engine_stop',
               'activate_shield', 'deactivate_shield']


def rig_transform(points, head_angle=90., cup_angle=-90., body_width=None):
    result = {'root': (np.zeros(2), 0., 1., 1.)}
    for name, parent, start, end in RIG:
        p = points[start]
        direction = points[end]-p if end else np.array([0., 36.])
        if name in ('weapon_hand', 'free_hand', 'weapon_palm'):
            direction = (points['ww']-points['we'] if name in ('weapon_hand', 'weapon_palm')
                         else points['fw']-points['fe'])
            direction = direction/max(np.linalg.norm(direction), .01)*20
        angle = math.atan2(direction[1], direction[0])
        length = max(float(np.linalg.norm(direction)), 1.)
        if name == 'head':
            angle, length = math.radians(head_angle), 36.
        if name == 'cup':
            angle, length = math.radians(cup_angle), 60.
        if name == 'hip_armor':
            angle, length = math.pi/2, 100.
        width = (body_width if body_width is not None else float(np.linalg.norm(points['ws']-points['fs']))) if name == 'pelvis' else 1.
        result[name] = (p, angle, length, width)
    return result


def evaluate(clip, time):
    frames = clip['frames']
    if time >= frames[-1]['time']:
        f = frames[-1]
        return rig_transform(world_points(f, clip['scale']), f.get('head_angle', 90), f.get('cup_angle', -90), f['body_width']*clip['scale']), len(frames)-1
    for i in range(len(frames)-1):
        if time <= frames[i+1]['time']:
            a, b = frames[i:i+2]
            fraction = smoothstep((time-a['time'])/(b['time']-a['time']))
            pa, pb = world_points(a, clip['scale']), world_points(b, clip['scale'])
            points = {k: pa[k]*(1-fraction)+pb[k]*fraction for k in pa}
            va, vb = pa['tip']-pa['grip'], pb['tip']-pb['grip']
            aa, ab = math.atan2(va[1], va[0]), math.atan2(vb[1], vb[0])
            angle = aa+((ab-aa+math.pi) % (2*math.pi)-math.pi)*fraction
            length = np.linalg.norm(va)*(1-fraction)+np.linalg.norm(vb)*fraction
            points['tip'] = points['grip']+np.array([math.cos(angle), math.sin(angle)])*length
            def angle_field(key, default):
                aa, ab = a.get(key, default), b.get(key, default)
                return aa+((ab-aa+180) % 360-180)*fraction
            width = (a['body_width']*(1-fraction)+b['body_width']*fraction)*clip['scale']
            return rig_transform(points, angle_field('head_angle', 90), angle_field('cup_angle', -90), width), i
    raise AssertionError(time)


def local_position(pose, name, parent, setup):
    delta = pose[name][0]-pose[parent][0]
    angle = pose[parent][1]
    c, s = math.cos(angle), math.sin(angle)
    sx, sy = pose[parent][2]/setup[parent][2], pose[parent][3]/setup[parent][3]
    return np.array([(c*delta[0]+s*delta[1])/sx, (-s*delta[0]+c*delta[1])/sy])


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


def main():
    poses = json.loads((OUT/'poses.json').read_text(encoding='utf-8'))
    binding = json.loads((OUT/'parts_binding.json').read_text(encoding='utf-8'))
    image = Image.open(OUT/binding['sheet']).convert('RGBA')
    alpha = np.array(image)[:, :, 3]
    count, labels, stats, centers = cv2.connectedComponentsWithStats((alpha>70).astype(np.uint8), 8)
    components = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA]>700]
    assert len(components) == 20, f'Expected 20 separated parts; found {len(components)}'
    last = poses['clips']['charge']['frames'][-1]
    setup = rig_transform(world_points(last, poses['clips']['charge']['scale']), body_width=last['body_width']*poses['clips']['charge']['scale'])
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
            vertices.extend([1, NAMES.index(bone), round(float(xx), 6), round(float(yy), 6), 1.])
            uvs.extend([round((px-x)/w, 8), round((py-y)/h, 8)])
        slot = 'free_hand' if name.startswith('free_hand_') else name
        attachments.setdefault(slot, {})[name] = {'type': 'mesh', 'path': name,
                'uvs': uvs, 'triangles': triangles, 'vertices': vertices, 'hull': 0, 'width': w, 'height': h}
        metadata.append({'part': name, 'bone': bone, 'rect': [x, y, w, h], 'vertices': len(pts), 'triangles': len(triangles)//3})
    # The selected wine card is a native atlas region from the untouched reference.
    atlas += ['', 'drink_b.png', 'size: 1224,1285', 'format: RGBA8888', 'filter: Linear,Linear', 'repeat: none',
              'wine_card', '  rotate: false', '  xy: 197,100', '  size: 33,51', '  orig: 33,51', '  offset: 0,0', '  index: -1', '']
    attachments['wine_card'] = {'wine_card': {'type': 'region', 'path': 'wine_card', 'width': 28, 'height': 43, 'rotation': 90}}
    # The iron-chain card for attack_flame lives on its own page so the
    # concept reference art stays untouched.
    atlas += ['', 'chain.png', 'size: 93,130', 'format: RGBA8888', 'filter: Linear,Linear', 'repeat: none',
              'iron_chain', '  rotate: false', '  xy: 0,0', '  size: 93,130', '  orig: 93,130', '  offset: 0,0', '  index: -1', '']
    attachments['chain'] = {'iron_chain': {'type': 'region', 'path': 'iron_chain', 'width': 40, 'height': 56, 'rotation': 90}}
    slots = []
    for name in ORDER:
        bone = next(d['bone'] for d in binding['source_roles'] if d['name'] == name) if name not in ('free_hand', 'wine_card', 'chain') else ('free_hand' if name == 'free_hand' else 'cup')
        slots.append({'name': name, 'bone': bone, 'attachment': 'free_hand_open' if name == 'free_hand' else ('iron_chain' if name == 'chain' else name),
                      'color': 'ffffff00' if name in ('cup', 'wine_card', 'chain') else 'ffffffff'})
    animations = {}
    for clip_name, clip in poses['clips'].items():
        times = sorted(set([round(t, 6) for t in np.arange(0, clip['duration'], 1/60)] + [f['time'] for f in clip['frames']] + [clip['duration']]))
        tracks = {n: {'translate': [], 'rotate': [], 'scale': []} for n in NAMES[1:]}
        last_angles = {}
        for time in times:
            pose, _ = evaluate(clip, time)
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
            'attack_cleave': [(0.77, 'voice_heavy')],
            'attack_flame': [(0.75, 'voice_chain')],
            'wind_up': [(0.9, 'voice_wine')],
            'die': [(0.1, 'voice_die')],
        }.get(clip_name, [])
        slots_anim = {
            'free_hand': {'attachment': [{'name': 'free_hand_closed' if clip_name in ('wind_up', 'attack_cleave', 'attack_flame') else 'free_hand_open'}]},
            'cup': {'alpha': ([{'value': 0, 'curve': 'stepped'}, {'time': .20, 'value': 1}, {'time': clip['duration'], 'value': 1}] if is_drink else [{'value': 0}, {'time': clip['duration'], 'value': 0}])},
            'wine_card': {'alpha': ([{'value': 1, 'curve': 'stepped'}, {'time': .20, 'value': 0}, {'time': clip['duration'], 'value': 0}] if is_drink else [{'value': 0}, {'time': clip['duration'], 'value': 0}])},
            'chain': {'alpha': ([{'value': 0, 'curve': 'stepped'}, {'time': .30, 'value': 1}, {'time': 1.0, 'value': 1}, {'time': 1.01, 'value': 0}, {'time': clip['duration'], 'value': 0}] if is_flame else [{'value': 0}, {'time': clip['duration'], 'value': 0}])}}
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
              'parts_sheet_sha256': hashlib.sha256((OUT/binding['sheet']).read_bytes()).hexdigest(), 'bones': len(bones), 'slots': len(slots)}
    (OUT/'build_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Built Spine 4.2: {len(bones)} bones, {len(slots)} slots, {len(metadata)} separate parts, {len(animations)} animations.')


if __name__ == '__main__':
    main()
