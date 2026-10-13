"""Build the game-ready mod skeleton from the MVP Spine asset.

The base-game mecha knight drives 9 animation names, 2 attach bones and 1
slot from its scene/script. The MVP only authors 4 clips, so this script
derives a compatible skeleton:
  - attack_flame  = copy of charge tracks (melee lunge reads as the attack)
  - idle_loop_wound / hurt / hurt_wound = copies of idle_loop (static, safe)
  - die           = copy of idle_loop (static standing corpse, TODO v2)
  - bones launch_flame_attach / flame_thrower_attach (zeroed under root)
  - slot engine_flame (hidden, no attachment) for scene compatibility
  - the 6 base-game event names declared (no timelines yet)

Writes mod sources (JSON + atlas + PNGs) for Godot import.
"""
import copy
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'mvp/assets/spine/xusheng'
DEST = ROOT / 'mod/source/animations/monsters/mecha_knight'

BASE_ANIMS = ['charge', 'attack_flame', 'wind_up', 'attack_cleave',
              'idle_loop', 'idle_loop_wound', 'hurt', 'hurt_wound', 'die']
BASE_EVENTS = ['flame_start', 'flame_end', 'engine_start', 'engine_stop',
               'activate_shield', 'deactivate_shield']


def main():
    data = json.loads((SRC / 'xusheng.json').read_text(encoding='utf-8'))
    anims = data['animations']
    assert set(['charge', 'wind_up', 'attack_cleave', 'idle_loop']) <= set(anims), anims.keys()

    anims['attack_flame'] = copy.deepcopy(anims['charge'])
    anims['idle_loop_wound'] = copy.deepcopy(anims['idle_loop'])
    anims['hurt'] = copy.deepcopy(anims['idle_loop'])
    anims['hurt_wound'] = copy.deepcopy(anims['idle_loop'])
    anims['die'] = copy.deepcopy(anims['idle_loop'])
    assert set(anims) == set(BASE_ANIMS), sorted(anims)

    bones = data['bones']
    names = [b['name'] for b in bones]
    for extra in ['launch_flame_attach', 'flame_thrower_attach']:
        assert extra not in names
        bones.append({'name': extra, 'parent': 'root', 'inherit': 'onlyTranslation',
                      'x': 0.0, 'y': 0.0, 'rotation': 0.0, 'length': 1.0})

    slots = data['slots']
    assert 'engine_flame' not in [s['name'] for s in slots]
    slots.append({'name': 'engine_flame', 'bone': 'launch_flame_attach',
                  'color': 'ffffff00'})

    data['events'] = {name: {} for name in BASE_EVENTS}

    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / 'mecha_knight.spine-json').write_text(
        json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    for fname in ['xusheng.atlas', 'parts_sheet.png', 'drink_b.png']:
        shutil.copyfile(SRC / fname, DEST / fname.replace('xusheng.atlas', 'mecha_knight.atlas'))
    report = {'animations': sorted(anims), 'bones': len(bones), 'slots': len(slots),
              'events': BASE_EVENTS,
              'mapping': {'attack_flame': 'copy of charge',
                          'idle_loop_wound/hurt/hurt_wound/die': 'copies of idle_loop (static v1)'}}
    (DEST / 'mod_skeleton_report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Mod skeleton: {len(anims)} anims, {len(bones)} bones, {len(slots)} slots.')


if __name__ == '__main__':
    main()
