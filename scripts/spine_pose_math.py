import numpy as np

BONES = [('pelvis', 'root', 'pelvis', 'neck'), ('chest', 'pelvis', 'neck', 'head'), ('head', 'chest', 'head', None), ('weapon_upper_arm', 'chest', 'ws', 'we'), ('weapon_forearm', 'weapon_upper_arm', 'we', 'ww'), ('weapon_hand', 'weapon_forearm', 'ww', 'grip'), ('free_upper_arm', 'chest', 'fs', 'fe'), ('free_forearm', 'free_upper_arm', 'fe', 'fw'), ('free_hand', 'free_forearm', 'fw', 'cup'), ('leading_thigh', 'pelvis', 'lh', 'lk'), ('leading_shin', 'leading_thigh', 'lk', 'la'), ('leading_foot', 'leading_shin', 'la', 'lt'), ('rear_thigh', 'pelvis', 'rh', 'rk'), ('rear_shin', 'rear_thigh', 'rk', 'ra'), ('rear_foot', 'rear_shin', 'ra', 'rt'), ('weapon', 'weapon_hand', 'grip', 'tip'), ('cape', 'chest', 'neck', 'cape'), ('scarf', 'head', 'head', 'scarf'), ('cup', 'free_hand', 'cup', None)]

def pose_scale(frame, clip_scale):
    return frame.get('scale', clip_scale)


def world_points(frame, scale):
    scale = pose_scale(frame, scale)
    points = dict(frame['points'])
    points['cup'] = frame.get('cup', points['fw'])
    origin = points['pelvis'][0]
    return {k: np.array([(v[0]-origin)*scale + frame.get('motion', 0),
                         (frame['ground']-v[1])*scale], dtype=float)
            for k, v in points.items()}


def solve_limb(points, joints, lengths, bend):
    """Aim a two-segment chain at its target without stretching either segment."""
    start, joint, end = joints
    base = points[start]
    first, second = lengths
    delta = points[end] - base
    distance = float(np.linalg.norm(delta))
    direction = delta / distance if distance > 1e-6 else np.array([0., -1.])
    reach = np.clip(distance, abs(first - second) + .01, first + second - .01)
    along = (first**2 - second**2 + reach**2) / (2 * reach)
    across = np.sqrt(max(0., first**2 - along**2))
    normal = np.array([-direction[1], direction[0]])
    points[joint] = base + direction * along + bend * normal * across
    adjustment = base + direction * reach - points[end]
    points[end] += adjustment
    return adjustment


def constrain_legs(points, chains):
    for joints, toe, lengths, bend in chains:
        points[toe] += solve_limb(points, joints, lengths, bend)


def smoothstep(f):
    f = min(1., max(0., f))
    return f*f*(3-2*f)

