"""Build the full painted-frame set as one Spine attachment-switch animation set.

Each illustration is a complete, un-deformed character. A single static root and
one slot are shared by all clips so game-facing SpineSprite APIs remain usable.
"""
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from build_cutout_spine import component_mesh

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT / 'mvp/assets/flipbook'
OUT = ASSET / 'full_set'
CLIPS = {
    'idle_loop': ('待机', True, 1.2, 'idle'),
    'charge': ('冲刺 B', False, 0.72, 'charge'),
    'attack_flame': ('铁索连环', False, 1.25, 'chain'),
    'wind_up': ('喝酒 B', False, 1.54, 'wine_v1'),
    'attack_cleave': ('跳劈 A', False, 1.45, 'cleave'),
    'hurt': ('受伤', False, 0.58, 'hurt'),
    'hurt_wound': ('受伤（重创）', False, 0.68, 'hurt_wound'),
    'die': ('死亡', False, 1.35, 'die'),
    'idle_loop_wound': ('重创待机', True, 1.2, 'idle_wound'),
}
FRAME_SECONDS = {
    'wind_up': [.18, .09, .09, .09, .09, .10, .12, .24, .12, .10, .12, .20],
    'idle_loop': [.30, .30, .30, .30],
    'charge': [.18, .12, .18, .24],
    'attack_flame': [.22, .26, .32, .45],
    'attack_cleave': [.18, .28, .34, .65],
    'hurt': [.08, .12, .12, .26],
    'hurt_wound': [.10, .14, .16, .28],
    'die': [.22, .25, .28, .60],
    'idle_loop_wound': [.30, .30, .30, .30],
}
AIRBORNE_LIFT = {'charge': [0, 32, 12, 0], 'attack_cleave': [0, 135, 85, 0]}


def strict_component_mesh(mask):
    """Triangulate alpha while rejecting every triangle that crosses a gap."""
    contours, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    points = []
    for contour in contours:
        points.extend(cv2.approxPolyDP(contour, .6, True)[:, 0].tolist())
    h, w = mask.shape
    for y in range(4, h-2, 8):
        for x in range(4, w-2, 8):
            if mask[y, x]:
                points.append([x, y])
    points = np.unique(np.asarray(points, dtype=np.float64), axis=0)
    valid = cv2.dilate(mask, np.ones((3, 3), np.uint8))
    triangles = []
    from scipy.spatial import Delaunay
    for tri in Delaunay(points).simplices:
        v = points[tri]
        x0, y0 = max(0, int(np.floor(v[:, 0].min()))), max(0, int(np.floor(v[:, 1].min())))
        x1, y1 = min(w-1, int(np.ceil(v[:, 0].max()))), min(h-1, int(np.ceil(v[:, 1].max())))
        local = np.zeros((y1-y0+1, x1-x0+1), dtype=np.uint8)
        polygon = np.round(v-np.array([x0, y0])).astype(np.int32)
        cv2.fillConvexPoly(local, polygon, 1)
        coverage = valid[y0:y1+1, x0:x1+1]
        if np.all(coverage[local != 0]):
            triangles.extend(map(int, tri))
    return points, triangles


def load_frames(folder: Path):
    drawings = []
    for sheet in sorted(folder.glob('sheet_*.png')):
        image = np.array(Image.open(sheet).convert('RGBA'))
        cells = []
        if folder.name == 'wine_v1':
            count, labels, stats, centers = cv2.connectedComponentsWithStats((image[:, :, 3] > 70).astype(np.uint8), 8)
            components = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] > 20000]
            if len(components) == 4:
                components.sort(key=lambda i: (int(centers[i][1] >= image.shape[0]/2), centers[i][0]))
                for component in components:
                    x, y, w, h = map(int, stats[component, :4])
                    mask = (labels[y:y+h, x:x+w] == component).astype(np.uint8)
                    cells.append((x, y, w, h, mask, *component_mesh(mask)))
            else:
                mid_y, mid_x = image.shape[0]//2, image.shape[1]//2
                for y0, y1 in ((0, mid_y), (mid_y, image.shape[0])):
                    for x0, x1 in ((0, mid_x), (mid_x, image.shape[1])):
                        mask = (image[y0:y1, x0:x1, 3] > 70).astype(np.uint8)
                        yy, xx = np.where(mask)
                        x, y = int(xx.min()), int(yy.min())
                        w, h = int(xx.max()-x+1), int(yy.max()-y+1)
                        crop = mask[y:y+h, x:x+w]
                        cells.append((x0+x, y0+y, w, h, crop, *component_mesh(crop)))
        else:
            # Explicit 2x2 grid isolation prevents artwork spilling from a
            # neighboring pose. Keep each connected silhouette component as an
            # independent static mesh so triangulation never bridges gaps.
            mid_y, mid_x = image.shape[0]//2, image.shape[1]//2
            for y0, y1 in ((0, mid_y), (mid_y, image.shape[0])):
                for x0, x1 in ((0, mid_x), (mid_x, image.shape[1])):
                    if folder.name == 'charge' and y0 == mid_y and x0 == mid_x:
                        # This sheet cell has an adjacent-pose spill; a clean
                        # standalone recovery drawing is loaded below instead.
                        continue
                    alpha = (image[y0:y1, x0:x1, 3] > 70).astype(np.uint8)
                    n, labels, stats, centers = cv2.connectedComponentsWithStats(alpha, 8)
                    ids = list(range(1, n))
                    if not ids:
                        raise ValueError(f'{sheet}: one 2x2 cell has no character')
                    main = max(ids, key=lambda i: stats[i, cv2.CC_STAT_AREA])
                    center = centers[main]
                    keep = [i for i in ids if i == main or (folder.name != 'charge' and
                        stats[i, cv2.CC_STAT_AREA] >= 1800 and
                        np.linalg.norm(centers[i]-center) <= max(alpha.shape)*.46)]
                    masks = [(labels == i).astype(np.uint8) for i in keep]
                    combined = np.maximum.reduce(masks)
                    yy, xx = np.where(combined)
                    lx, ly = int(xx.min()), int(yy.min())
                    w, h = int(xx.max()-lx+1), int(yy.max()-ly+1)
                    points, triangles = [], []
                    for component in masks:
                        cy, cx = np.where(component)
                        cx0, cy0 = int(cx.min()), int(cy.min())
                        cw, ch = int(cx.max()-cx0+1), int(cy.max()-cy0+1)
                        part_points, part_triangles = strict_component_mesh(component[cy0:cy0+ch, cx0:cx0+cw])
                        offset = len(points)
                        points.extend((part_points+np.array([cx0-lx, cy0-ly])).tolist())
                        triangles.extend((np.asarray(part_triangles, dtype=np.int64)+offset).tolist())
                    cells.append((x0+lx, y0+ly, w, h, combined[ly:ly+h, lx:lx+w],
                                  np.asarray(points), triangles))
        if folder.name == 'charge':
            for standalone in sorted(folder.glob('frame_*.png')):
                page = np.array(Image.open(standalone).convert('RGBA'))
                alpha = (page[:, :, 3] > 70).astype(np.uint8)
                n, labels, stats, centers = cv2.connectedComponentsWithStats(alpha, 8)
                main = max(range(1, n), key=lambda i: stats[i, cv2.CC_STAT_AREA])
                x, y, w, h = map(int, stats[main, :4])
                mask = (labels[y:y+h, x:x+w] == main).astype(np.uint8)
                pts, tris = strict_component_mesh(mask)
                cells.append((x, y, w, h, mask, pts, tris, standalone.name, page.shape[1], page.shape[0]))
        for cell in cells:
            x, y, w, h, mask, points, triangles = cell[:7]
            cell_sheet = cell[7] if len(cell) > 7 else sheet.name
            page_width = cell[8] if len(cell) > 8 else image.shape[1]
            page_height = cell[9] if len(cell) > 9 else image.shape[0]
            yy, xx = np.where(mask)
            sole = xx[yy >= h-max(24, int(h*.065))]
            if len(sole) == 0:
                raise ValueError(f'{sheet}: character has no foot anchor')
            drawings.append({'sheet': cell_sheet, 'size': [page_width, page_height],
                             'rect': [x, y, w, h], 'anchor': [x+(float(sole.min())+float(sole.max()))/2, y+h-1],
                             'foot_span': float(sole.max()-sole.min()), 'points': points,
                             'triangles': triangles})
    if len(drawings) not in (4, 12):
        raise ValueError(f'{folder}: expected one or three four-frame sheets, found {len(drawings)} drawings')
    return drawings


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    all_frames, attachments, atlas, animations, source_hashes = {}, {}, [], {}, {}
    global_index = 0
    for clip, (label, looping, duration, folder_name) in CLIPS.items():
        folder = ASSET / folder_name
        if not folder.exists():
            print(f'PENDING {clip}: {folder.relative_to(ROOT)} not generated')
            continue
        frames = load_frames(folder)
        target_height = float(np.median([f['rect'][3] for f in frames]))
        scale = 430. / target_height
        frame_seconds = FRAME_SECONDS.get(clip, [duration/len(frames)]*len(frames))
        if len(frame_seconds) != len(frames):
            frame_seconds = [duration/len(frames)]*len(frames)
        timeline, manifest, last_sheet = [], [], None
        clock = 0.
        for local_i, frame in enumerate(frames):
            x, y, w, h = frame['rect']
            if last_sheet != frame['sheet']:
                if atlas: atlas.append('')
                sw, sh = frame['size']
                atlas += [f'../{folder_name}/{frame["sheet"]}', f'size: {sw},{sh}', 'format: RGBA8888',
                          'filter: Linear,Linear', 'repeat: none']
                last_sheet = frame['sheet']
                source = folder/frame['sheet']
                source_hashes[str(source.relative_to(ROOT))] = hashlib.sha256(source.read_bytes()).hexdigest()
            name = f'{clip}_{local_i+1:02d}'
            atlas += [name, '  rotate: false', f'  xy: {x},{y}', f'  size: {w},{h}',
                      f'  orig: {w},{h}', '  offset: 0,0', '  index: -1']
            # Pose-driven foot spread varies dramatically in jumps and crouches.
            # Normalize the complete figure height with one uniform scale so a
            # tucked jump never balloons from an unreliable foot-width sample.
            corr = target_height/h
            rise = AIRBORNE_LIFT.get(clip, [0]*len(frames))[local_i]
            adjusted_anchor_y = frame['anchor'][1] + rise/(scale*corr)
            if len(frame['points']) > 0:
                vertices, uvs = [], []
                for px, py in frame['points']:
                    vertices.extend([(x+float(px)-frame['anchor'][0])*scale*corr,
                                     (adjusted_anchor_y-y-float(py))*scale*corr])
                    uvs.extend([float(px)/w, float(py)/h])
                triangles, hull = frame['triangles'], 0
            else:
                left = (x-frame['anchor'][0])*scale*corr
                right = (x+w-frame['anchor'][0])*scale*corr
                top = (adjusted_anchor_y-y)*scale*corr
                bottom = (adjusted_anchor_y-y-h)*scale*corr
                vertices = [left, top, right, top, right, bottom, left, bottom]
                uvs = [0, 0, 1, 0, 1, 1, 0, 1]
                triangles, hull = [0, 1, 2, 2, 3, 0], 4
            attachments[name] = {'type':'mesh', 'path':name, 'uvs':uvs, 'triangles':triangles,
                                 'vertices':vertices, 'hull':hull, 'width':w, 'height':h}
            timeline.append({'time':round(clock, 6), 'name':name})
            manifest.append({'frame':local_i+1, 'attachment':name, 'sheet':frame['sheet'],
                             'rect':frame['rect'], 'foot_span':frame['foot_span'],
                             'uniform_height_correction':corr, 'lift':rise, 'time':round(clock, 6),
                             'duration':frame_seconds[local_i]})
            clock += frame_seconds[local_i]
            global_index += 1
        timeline.append({'time':round(duration, 6), 'name':f'{clip}_{len(frames):02d}'})
        animations[clip] = {'slots': {'actor': {'attachment': timeline}}}
        all_frames[clip] = {'label':label, 'duration':duration, 'loop':looping, 'frames':manifest,
                            'notes':'Complete painted frames; static silhouette mesh used only to crop cell spill. No bone or deform keys.'}
    skeleton = {'skeleton':{'spine':'4.2.22','images':'./','fps':30,'width':500,'height':450},
                'bones':[{'name':'root'}], 'slots':[{'name':'actor','bone':'root','attachment':next(iter(attachments), '')}],
                'skins':[{'name':'default','attachments':{'actor':attachments}}], 'animations':animations}
    (OUT/'jie_xusheng.spjson').write_text(json.dumps(skeleton,separators=(',',':')),encoding='utf-8')
    (OUT/'jie_xusheng.atlas').write_text('\n'.join(atlas)+'\n',encoding='utf-8')
    (OUT/'frames.json').write_text(json.dumps({'clips':all_frames,'source_sha256':source_hashes,
        'total_drawings':sum(len(x['frames']) for x in all_frames.values()),
        'bones':1,'body_slots':1,'bone_animation_tracks':0,'mesh_deform_tracks':0,
        'pending':[c for c,(_,_,_,folder) in CLIPS.items() if c not in all_frames]},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Built {len(animations)} clips, {global_index} full drawings.')


if __name__ == '__main__':
    main()
