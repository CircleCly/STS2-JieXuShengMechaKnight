"""Build an unrigged full-painting flipbook from generated transparent pages.

No raster edits or limb transforms: source PNGs stay byte-identical. Native atlas
meshes isolate each connected whole figure where neighbouring grid cells spill
over. Every attachment is bound to the single static root; only pictures switch.
"""
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from build_cutout_spine import component_mesh

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'mvp/assets/flipbook/wine_v1'
DURATIONS = [.18, .09, .09, .09, .09, .10, .12, .24, .12, .10, .12, .20]


def main():
    drawings = []
    for sheet in sorted(OUT.glob('sheet_*.png')):
        im = np.array(Image.open(sheet).convert('RGBA'))
        count, labels, stats, centers = cv2.connectedComponentsWithStats((im[:, :, 3]>70).astype(np.uint8), 8)
        components = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA]>20000]
        assert len(components) == 4, f'{sheet}: expected four separate whole figures'
        components.sort(key=lambda i: (int(centers[i][1] >= im.shape[0]/2), centers[i][0]))
        for component in components:
            x, y, w, h = map(int, stats[component, :4])
            mask = (labels[y:y+h, x:x+w] == component).astype(np.uint8)
            yy, xx = np.where(mask)
            sole = xx[yy >= h-max(24, int(h*.065))]
            left, right = float(sole.min()), float(sole.max())
            anchor = [x+(left+right)/2, y+h-1]
            points, triangles = component_mesh(mask)
            drawings.append({'sheet': sheet.name, 'sheet_size': [im.shape[1], im.shape[0]],
                             'rect': [x, y, w, h], 'anchor': anchor, 'foot_span': right-left,
                             'points': points, 'triangles': triangles})
    target_foot_span = float(np.median([d['foot_span'] for d in drawings]))
    # Fixed viewing scale; optional per-frame uniform correction follows the
    # unchanged planted-foot span. This never alters an individual body part.
    viewing_scale = 430./float(np.median([d['rect'][3] for d in drawings]))
    attachments, manifest, atlas = {}, [], []
    last_sheet = None
    clock = 0.
    for index, drawing in enumerate(drawings):
        x, y, w, h = drawing['rect']
        if last_sheet != drawing['sheet']:
            if atlas: atlas.append('')
            sw, sh = drawing['sheet_size']
            atlas += [drawing['sheet'], f'size: {sw},{sh}', 'format: RGBA8888',
                      'filter: Linear,Linear', 'repeat: none']
            last_sheet = drawing['sheet']
        name = f'frame_{index+1:02d}'
        atlas += [name, '  rotate: false', f'  xy: {x},{y}', f'  size: {w},{h}',
                  f'  orig: {w},{h}', '  offset: 0,0', '  index: -1']
        uniform_correction = target_foot_span/drawing['foot_span']
        for stabilized in (False, True):
            scale = viewing_scale*(uniform_correction if stabilized else 1.)
            anchor = drawing['anchor'] if stabilized else [drawing['sheet_size'][0]*(.25 if index%2 == 0 else .75), drawing['sheet_size'][1]*(.47 if index%4 < 2 else .97)]
            vertices, uvs = [], []
            for px, py in drawing['points']:
                vertices.extend([(x+float(px)-anchor[0])*scale, (anchor[1]-y-float(py))*scale])
                uvs.extend([float(px)/w, float(py)/h])
            key = name if stabilized else name+'_raw'
            attachments[key] = {'type': 'mesh', 'path': name, 'uvs': uvs,
                                'triangles': drawing['triangles'], 'vertices': vertices,
                                'hull': 0, 'width': w, 'height': h}
        manifest.append({k: v for k, v in drawing.items() if k not in ('points', 'triangles')})
        manifest[-1].update({'id': index+1, 'time': round(clock, 6), 'duration': DURATIONS[index],
                             'uniform_correction': uniform_correction})
        clock += DURATIONS[index]
    animations = {}
    for suffix in ('', '_raw'):
        timeline = [{'time': f['time'], 'name': f'frame_{i+1:02d}'+suffix} for i, f in enumerate(manifest)]
        timeline.append({'time': round(clock, 6), 'name': 'frame_12'+suffix})
        animations['wind_up'+suffix] = {'slots': {'actor': {'attachment': timeline}},
                                       'events': [{'time': .80, 'name': 'voice_wine'}]}
    skeleton = {'skeleton': {'spine': '4.2.22', 'images': './', 'fps': 30, 'width': 500, 'height': 450},
                'bones': [{'name': 'root'}],
                'slots': [{'name': 'actor', 'bone': 'root', 'attachment': 'frame_01'}],
                'skins': [{'name': 'default', 'attachments': {'actor': attachments}}],
                'events': {'voice_wine': {}}, 'animations': animations}
    assert all('bones' not in a and 'deform' not in a for a in animations.values())
    (OUT/'wine.spjson').write_text(json.dumps(skeleton, separators=(',', ':')), encoding='utf-8')
    (OUT/'wine.atlas').write_text('\n'.join(atlas)+'\n', encoding='utf-8')
    report = {'frames': manifest, 'duration': round(clock, 6), 'viewing_scale': viewing_scale,
              'bones': 1, 'body_slots': 1, 'bone_animation_tracks': 0, 'mesh_deform_tracks': 0,
              'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('sheet_*.png')},
              'uncompressed_rgba_bytes': sum(d['sheet_size'][0]*d['sheet_size'][1]*4 for d in drawings[::4]),
              'limitations': ['12 generated drawings are a feasibility sample, not production-smooth animation.',
                              'Wine card presence, blade ornament and cape details vary between frames.',
                              'Foot anchoring and uniform scale cannot correct semantic or costume drift.']}
    (OUT/'frames.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Flipbook: {len(drawings)} full drawings, {clock:.2f}s, one static root, zero bone/deform tracks.')


if __name__ == '__main__':
    main()
