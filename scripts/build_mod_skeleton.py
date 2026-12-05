"""Build the game's full-frame Spine source from the 60 FPS Blender flipbook."""
import copy
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'mvp/assets/flipbook/study_3d/pack'
CHARGE = ROOT / 'mvp/assets/flipbook/charge_study'
LEGACY = ROOT / 'mvp/assets/spine/xusheng/xusheng.spjson'
DEST = ROOT / 'build/mod_source/animations/monsters/mecha_knight'

BASE_ANIMS = ['charge', 'attack_flame', 'wind_up', 'attack_cleave',
              'idle_loop', 'idle_loop_wound', 'hurt', 'hurt_wound', 'die']
BASE_EVENTS = ['flame_start', 'flame_end', 'engine_start', 'engine_stop',
               'activate_shield', 'deactivate_shield']


def atlas_pages(pack, atlas_name, expected):
    atlas = (pack / atlas_name).read_text(encoding='utf-8').strip()
    pages = {}
    for section in atlas.split('\n\n'):
        page, _, body = section.partition('\n')
        path = pack / page
        if page in pages or page != f'pages/{path.name}' or path.suffix != '.png' or not path.is_file():
            raise ValueError(f"Invalid atlas page {page} in {pack / atlas_name}")
        pages[page] = (path, f'{path.name}\n{body}')
    if set(pages) != expected:
        raise ValueError(f"Atlas pages do not match the frame manifest in {pack}")
    return pages


def charge_path(charge):
    frames = charge['frames']
    motion = charge['motion']
    contact = motion['contact_frame'] - 1
    exit_left = motion['exit_frame'] - 1
    enter_right = motion['entry_frame'] - 1
    travel = [frame['travel_x'] for frame in frames]
    if (not 0 < contact < exit_left < enter_right < len(frames) - 1
            or enter_right != exit_left + 1
            or not travel[exit_left] < travel[contact] < 0 < travel[enter_right]
            or travel[0] != 0 or travel[-1] != 0
            or not 0 < motion['target_ratio'] < 1 or motion['tip_x'] >= 0):
        raise ValueError("Invalid charge path or strike target")
    for direction in (travel[:enter_right], travel[enter_right:]):
        if any(a < b for a, b in zip(direction, direction[1:])):
            raise ValueError("The charge must move to the left on both sides of the screen")

    timeline = []
    for index, frame in enumerate(frames):
        x = frame['travel_x']
        if index <= contact:
            progress, phase = x / travel[contact], 0
        elif index <= exit_left:
            progress = (x - travel[contact]) / (travel[exit_left] - travel[contact])
            phase = 1
        else:
            progress, phase = x / travel[enter_right], 2
        timeline.append({'time': frame['time'], 'x': round(progress, 8), 'y': phase, 'curve': 'stepped'})
    timeline.append({'time': charge['duration'], 'x': 0, 'y': 2})
    return timeline


def replace_charge(data, manifest, charge):
    if any(charge[key] != manifest[key] for key in ('fps', 'canvas', 'anchor')):
        raise ValueError("The charge and flipbook must use the same canvas, anchor and frame rate")
    frames = charge['frames']
    if charge['duration'] != round(len(frames) / charge['fps'], 9):
        raise ValueError("The charge duration must match its frame count")
    width, height = charge['canvas']
    anchor_x, anchor_y = charge['anchor']
    for skin in data['skins']:
        actor = skin['attachments']['actor']
        for frame in manifest['clips']['charge']['frames']:
            actor.pop(frame['attachment'], None)
        for frame in frames:
            name = frame['attachment']
            actor[name] = {
                'type': 'region', 'path': name, 'width': width, 'height': height,
                'x': width / 2 - anchor_x, 'y': anchor_y - height / 2,
            }
    data['bones'].extend([
        {'name': 'charge_path', 'parent': 'root'},
        {'name': 'charge_target', 'parent': 'root',
         'x': charge['motion']['tip_x'], 'y': charge['motion']['target_ratio']},
    ])
    attachments = [{'name': frame['attachment'], 'time': frame['time']} for frame in frames]
    attachments.append({'name': frames[-1]['attachment'], 'time': charge['duration']})
    data['animations']['charge'] = {
        'slots': {'actor': {'attachment': attachments}},
        'bones': {'charge_path': {'translate': charge_path(charge)}},
    }


def main():
    data = json.loads((SRC / 'jie_xusheng.spjson').read_text(encoding='utf-8'))
    manifest = json.loads((SRC / 'frames.json').read_text(encoding='utf-8'))
    charge = json.loads((CHARGE / 'frames.json').read_text(encoding='utf-8'))
    legacy = json.loads(LEGACY.read_text(encoding='utf-8'))
    anims = data['animations']
    if set(anims) != set(BASE_ANIMS) or set(anims) != set(manifest['clips']):
        raise ValueError(f"Unexpected animation names: {sorted(anims)}")
    if manifest['fps'] != 60 or data['skeleton']['fps'] != manifest['fps']:
        raise ValueError("The flipbook must use 60 FPS")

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
    pages = atlas_pages(SRC, 'jie_xusheng.atlas', expected_pages)
    for frame in manifest['clips']['charge']['frames']:
        pages.pop(frame['page'], None)
    wrap_pages = atlas_pages(CHARGE, 'charge.atlas', {frame['page'] for frame in charge['frames']})
    if pages.keys() & wrap_pages.keys():
        raise ValueError("The charge atlas must use separate page names")
    pages.update(wrap_pages)
    if len({path.name for path, _ in pages.values()}) != len(pages):
        raise ValueError("All mod atlas page names must be unique")

    replace_charge(data, manifest, charge)
    frame_counts = {}
    for name, animation in anims.items():
        timeline = animation['slots']['actor']['attachment']
        frame_counts[name] = len(timeline) - 1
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

    DEST.mkdir(parents=True, exist_ok=True)
    for path, _ in pages.values():
        shutil.copyfile(path, DEST / path.name)
    (DEST / 'mecha_knight.spine-json').write_text(
        json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (DEST / 'mecha_knight.atlas').write_text(
        '\n\n'.join(section for _, section in pages.values()) + '\n', encoding='utf-8')

    report = {
        'source': (SRC / 'jie_xusheng.spjson').relative_to(ROOT).as_posix(),
        'animations': sorted(anims),
        'fps': manifest['fps'],
        'frame_counts': frame_counts,
        'total_frames': sum(frame_counts.values()),
        'bones': [bone['name'] for bone in bones],
        'slots': [slot['name'] for slot in slots],
        'events': sorted(data.get('events', {})),
        'pages': [path.name for path, _ in pages.values()],
        'full_frame_art': True,
        'bone_animation_tracks': 1,
        'mesh_deform_tracks': 0,
    }
    (DEST / 'mod_skeleton_report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Full-frame mod skeleton: {len(anims)} anims, {len(bones)} bones, "
          f"{len(slots)} slots, {len(pages)} atlas pages.")


if __name__ == '__main__':
    main()
