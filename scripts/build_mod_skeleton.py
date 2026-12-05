"""Build the game's full-frame Spine source from the 60 FPS Blender flipbook."""
import copy
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'mvp/assets/flipbook/study_3d/pack'
LEGACY = ROOT / 'mvp/assets/spine/xusheng/xusheng.spjson'
DEST = ROOT / 'build/mod_source/animations/monsters/mecha_knight'

BASE_ANIMS = ['charge', 'attack_flame', 'wind_up', 'attack_cleave',
              'idle_loop', 'idle_loop_wound', 'hurt', 'hurt_wound', 'die']
BASE_EVENTS = ['flame_start', 'flame_end', 'engine_start', 'engine_stop',
               'activate_shield', 'deactivate_shield']
def main():
    data = json.loads((SRC / 'jie_xusheng.spjson').read_text(encoding='utf-8'))
    manifest = json.loads((SRC / 'frames.json').read_text(encoding='utf-8'))
    legacy = json.loads(LEGACY.read_text(encoding='utf-8'))
    anims = data['animations']
    if set(anims) != set(BASE_ANIMS) or set(anims) != set(manifest['clips']):
        raise ValueError(f"Unexpected animation names: {sorted(anims)}")
    if manifest['fps'] != 60 or data['skeleton']['fps'] != manifest['fps']:
        raise ValueError("The flipbook must use 60 FPS")

    frame_counts = {}
    expected_pages = set()
    for name, animation in anims.items():
        frames = manifest['clips'][name]['frames']
        timeline = animation['slots']['actor']['attachment']
        if not frames or len(timeline) != len(frames) + 1:
            raise ValueError(f"Attachment count does not match the frames for {name}")
        for frame, key in zip(frames, timeline):
            if (key['name'], key['time']) != (frame['attachment'], frame['time']):
                raise ValueError(f"Attachment timeline differs from the frame manifest for {name}")
            expected_pages.add(frame['page'])
        if (timeline[-1]['name'], timeline[-1]['time']) != (frames[-1]['attachment'],
                                                          manifest['clips'][name]['duration']):
            raise ValueError(f"The last attachment does not hold for {name}")
        frame_counts[name] = len(frames)

        # Keep the game's event names and time offsets.
        events = copy.deepcopy(legacy['animations'][name].get('events', []))
        if events:
            if any(event.get('time', 0) > timeline[-1]['time'] for event in events):
                raise ValueError(f"An event falls after the end of {name}")
            animation['events'] = events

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

    # Spine requires a declaration for each event in an animation timeline.
    event_names = {key['name'] for animation in anims.values() for key in animation.get('events', [])}
    data['events'] = {**{name: {} for name in BASE_EVENTS}, **data.get('events', {}),
                      **{name: legacy.get('events', {}).get(name, {}) for name in sorted(event_names)}}

    # The game imports the atlas and its PNG pages into one resource directory.
    atlas_lines = (SRC / 'jie_xusheng.atlas').read_text(encoding='utf-8').splitlines()
    pages = {line: Path(line).name for line in atlas_lines if line.startswith('pages/') and line.endswith('.png')}
    if (not pages or set(pages) != expected_pages or len(set(pages.values())) != len(pages)
            or any(page != f'pages/{filename}' for page, filename in pages.items())):
        raise ValueError("Atlas pages must match the frame manifest and have unique names")
    for page in pages:
        if not (SRC / page).is_file():
            raise FileNotFoundError(SRC / page)

    DEST.mkdir(parents=True, exist_ok=True)
    for page, filename in pages.items():
        shutil.copyfile(SRC / page, DEST / filename)
    (DEST / 'mecha_knight.spine-json').write_text(
        json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (DEST / 'mecha_knight.atlas').write_text(
        '\n'.join(pages.get(line, line) for line in atlas_lines) + '\n', encoding='utf-8')

    report = {
        'source': (SRC / 'jie_xusheng.spjson').relative_to(ROOT).as_posix(),
        'animations': sorted(anims),
        'fps': manifest['fps'],
        'frame_counts': frame_counts,
        'total_frames': sum(frame_counts.values()),
        'bones': [bone['name'] for bone in bones],
        'slots': [slot['name'] for slot in slots],
        'events': sorted(data.get('events', {})),
        'pages': list(pages.values()),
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
