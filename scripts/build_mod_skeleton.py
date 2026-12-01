"""Build a game-compatible, full-frame Spine source from the painted flipbook.

The character art remains whole in every frame. The Spine skeleton only exposes
the named compatibility bones and slots needed by the game's visuals/scripts;
the nine existing animation names and voice events remain intact.
"""
import copy
import json
import shutil
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'mvp/assets/flipbook/full_set'
LEGACY = ROOT / 'mvp/assets/spine/xusheng/xusheng.spjson'
DEST = ROOT / 'mod/source/animations/monsters/mecha_knight'

BASE_ANIMS = ['charge', 'attack_flame', 'wind_up', 'attack_cleave',
              'idle_loop', 'idle_loop_wound', 'hurt', 'hurt_wound', 'die']
BASE_EVENTS = ['flame_start', 'flame_end', 'engine_start', 'engine_stop',
               'activate_shield', 'deactivate_shield']
VOICE_EVENTS = {'charge', 'attack_flame', 'wind_up', 'attack_cleave', 'die'}


def page_filename(page: str) -> str:
    """Give atlas pages unique flat names for the game's resource folder."""
    path = PurePosixPath(page)
    return f'{path.parent.name}_{path.name}'


def main():
    data = json.loads((SRC / 'jie_xusheng.spjson').read_text(encoding='utf-8'))
    legacy = json.loads(LEGACY.read_text(encoding='utf-8'))
    anims = data['animations']
    assert set(anims) == set(BASE_ANIMS), sorted(anims)

    # Voice is dispatched by the game's creature scripts, so preserve the
    # established event positions while replacing only the artwork timelines.
    for name in VOICE_EVENTS:
        events = copy.deepcopy(legacy['animations'][name].get('events', []))
        if events:
            anims[name]['events'] = events

    bones = data['bones']
    names = {bone['name'] for bone in bones}
    for bone in [
        {'name': 'head', 'parent': 'root', 'inherit': 'onlyTranslation',
         'x': 0.0, 'y': 350.0, 'rotation': 0.0, 'length': 1.0},
        {'name': 'launch_flame_attach', 'parent': 'root', 'inherit': 'onlyTranslation',
         'x': 0.0, 'y': 0.0, 'rotation': 0.0, 'length': 1.0},
        {'name': 'flame_thrower_attach', 'parent': 'root', 'inherit': 'onlyTranslation',
         'x': 0.0, 'y': 0.0, 'rotation': 0.0, 'length': 1.0},
    ]:
        if bone['name'] not in names:
            bones.append(bone)
            names.add(bone['name'])

    slots = data['slots']
    if 'engine_flame' not in {slot['name'] for slot in slots}:
        slots.append({'name': 'engine_flame', 'bone': 'launch_flame_attach',
                      'color': 'ffffff00'})

    data['events'] = {**{name: {} for name in BASE_EVENTS}, **data.get('events', {})}

    # The source atlas uses ../clip/page.png. Flatten those pages beside the
    # game-facing atlas and rewrite each page header to its copied filename.
    atlas_lines = (SRC / 'jie_xusheng.atlas').read_text(encoding='utf-8').splitlines()
    output_lines = []
    pages = []
    for line in atlas_lines:
        if line.startswith('../'):
            relative = PurePosixPath(line)
            source = SRC.joinpath(*relative.parts)
            if not source.is_file():
                raise FileNotFoundError(source)
            filename = page_filename(line[3:])
            pages.append((source, filename))
            output_lines.append(filename)
        else:
            output_lines.append(line)

    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / 'mecha_knight.spine-json').write_text(
        json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (DEST / 'mecha_knight.atlas').write_text('\n'.join(output_lines) + '\n', encoding='utf-8')
    for source, filename in pages:
        shutil.copyfile(source, DEST / filename)

    report = {
        'source': 'mvp/assets/flipbook/full_set/jie_xusheng.spjson',
        'animations': sorted(anims),
        'bones': [bone['name'] for bone in bones],
        'slots': [slot['name'] for slot in slots],
        'events': sorted(data.get('events', {})),
        'pages': [name for _, name in pages],
        'full_frame_art': True,
        'bone_animation_tracks': 0,
        'mesh_deform_tracks': 0,
    }
    (DEST / 'mod_skeleton_report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Full-frame mod skeleton: {len(anims)} anims, {len(bones)} bones, "
          f"{len(slots)} slots, {len(pages)} atlas pages.")


if __name__ == '__main__':
    main()
