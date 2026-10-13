"""Author idle/hurt/die/attack_flame key poses derived from calibrated frames.

All new frames reuse the charge_b concept cells and the charge f0 stance as
the anatomical base, with explicit per-point offsets. No new concept art is
required; review in SpinePreviewer before shipping.
"""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POSES = ROOT / 'mvp/assets/spine/xusheng/poses.json'
SHEET = 'charge_b.png'
SCALE = 1.15
RECT = [0, 48, 768, 464]
GROUND = 487


def base_frame():
    poses = json.loads(POSES.read_text(encoding='utf-8'))
    return poses['clips']['charge']['frames'][0]


def make_frame(base, time, overrides):
    frame = copy.deepcopy(base)
    frame['time'] = time
    frame['rect'] = list(RECT)
    frame['ground'] = GROUND
    frame['motion'] = 0
    for key, (dx, dy) in overrides.items():
        if key == 'cup':
            frame['cup'] = [frame['cup'][0] + dx, frame['cup'][1] + dy]
        else:
            frame['points'][key] = [frame['points'][key][0] + dx,
                                    frame['points'][key][1] + dy]
    return frame


def clip(label, duration, frames):
    return {'sheet': SHEET, 'scale': SCALE, 'label': label,
            'duration': duration, 'frames': frames}


def main():
    poses = json.loads(POSES.read_text(encoding='utf-8'))
    base = base_frame()
    clips = poses['clips']

    breathe = {'pelvis': (0, 8), 'neck': (0, 10), 'head': (0, 12),
               'scarf': (0, 16), 'cape': (8, 14), 'ww': (0, 6), 'fw': (0, 6)}
    clips['idle_loop'] = clip('待机 · 呼吸', 1.2, [
        make_frame(base, 0.0, {}),
        make_frame(base, 0.6, breathe),
        make_frame(base, 1.2, {}),
    ])

    flinch = {'pelvis': (25, -20), 'neck': (35, -28), 'head': (45, -34),
              'ws': (30, -12), 'we': (30, -20), 'ww': (30, -40),
              'fs': (25, -14), 'fe': (25, -22), 'fw': (20, -44),
              'grip': (30, -30), 'tip': (40, -30),
              'cape': (35, -10), 'scarf': (40, -18)}
    clips['hurt'] = clip('受击 · 后仰', 0.35, [
        make_frame(base, 0.0, {}),
        make_frame(base, 0.15, flinch),
        make_frame(base, 0.35, {}),
    ])

    crouch = {'pelvis': (10, 130), 'neck': (15, 115), 'head': (20, 105),
              'ws': (15, 110), 'we': (15, 115), 'ww': (10, 120),
              'fs': (5, 115), 'fe': (5, 120), 'fw': (0, 125),
              'lh': (5, 70), 'lk': (10, 95), 'rh': (15, 70), 'rk': (20, 95),
              'grip': (10, 125), 'tip': (-60, 60),
              'cape': (30, 100), 'scarf': (25, 90)}
    fallen = {'pelvis': (30, 180), 'neck': (40, 165), 'head': (50, 155),
              'ws': (40, 160), 'we': (45, 165), 'ww': (40, 170),
              'fs': (30, 165), 'fe': (30, 170), 'fw': (25, 175),
              'lh': (15, 90), 'lk': (20, 110), 'la': (10, 30), 'lt': (5, 25),
              'rh': (35, 95), 'rk': (40, 110), 'ra': (30, 35), 'rt': (25, 30),
              'grip': (35, 170), 'tip': (-120, 85),
              'cape': (60, 140), 'scarf': (55, 120)}
    clips['die'] = clip('阵亡 · 倒地', 0.9, [
        make_frame(base, 0.0, {}),
        make_frame(base, 0.35, crouch),
        make_frame(base, 0.9, fallen),
    ])

    channel = {'ws': (40, 10), 'we': (55, 5), 'ww': (60, 0),
               'fs': (-30, -50), 'fe': (-45, -70), 'fw': (-60, -90),
               'neck': (-10, -12), 'head': (-15, -15),
               'grip': (55, 5), 'tip': (120, -60),
               'scarf': (-20, -10), 'cape': (30, 10)}
    throw = {'fs': (-60, 10), 'fe': (-120, 25), 'fw': (-165, 40),
             'ws': (50, 30), 'we': (70, 45), 'ww': (80, 55),
             'pelvis': (-15, 10), 'neck': (-20, 0), 'head': (-25, 0),
             'grip': (70, 50), 'tip': (-40, 80),
             'scarf': (40, 20), 'cape': (50, 25)}
    clips['attack_flame'] = clip('铁索 · 掷链', 1.3, [
        make_frame(base, 0.0, {}),
        make_frame(base, 0.45, channel),
        make_frame(base, 0.75, throw),
        make_frame(base, 1.3, {}),
    ])

    poses['selection']['idle_loop'] = 'breath'
    POSES.write_text(json.dumps(poses, ensure_ascii=False, indent=2), encoding='utf-8')
    counts = {k: len(v['frames']) for k, v in clips.items()}
    print('clips:', counts)


if __name__ == '__main__':
    main()
