import numpy as np

BONES = [('pelvis', 'root', 'pelvis', 'neck'), ('chest', 'pelvis', 'neck', 'head'), ('head', 'chest', 'head', None), ('weapon_upper_arm', 'chest', 'ws', 'we'), ('weapon_forearm', 'weapon_upper_arm', 'we', 'ww'), ('weapon_hand', 'weapon_forearm', 'ww', 'grip'), ('free_upper_arm', 'chest', 'fs', 'fe'), ('free_forearm', 'free_upper_arm', 'fe', 'fw'), ('free_hand', 'free_forearm', 'fw', 'cup'), ('leading_thigh', 'pelvis', 'lh', 'lk'), ('leading_shin', 'leading_thigh', 'lk', 'la'), ('leading_foot', 'leading_shin', 'la', 'lt'), ('rear_thigh', 'pelvis', 'rh', 'rk'), ('rear_shin', 'rear_thigh', 'rk', 'ra'), ('rear_foot', 'rear_shin', 'ra', 'rt'), ('weapon', 'weapon_hand', 'grip', 'tip'), ('cape', 'chest', 'neck', 'cape'), ('scarf', 'head', 'head', 'scarf'), ('cup', 'free_hand', 'cup', None)]

def world_points(frame, scale):
    points = dict(frame['points'])
    points['cup'] = frame.get('cup', points['fw'])
    origin = points['pelvis'][0]
    return {k: np.array([(v[0]-origin)*scale + frame.get('motion', 0),
                         (frame['ground']-v[1])*scale], dtype=float)
            for k, v in points.items()}


def smoothstep(f):
    f = min(1., max(0., f))
    return f*f*(3-2*f)

