"""Align key poses and bake transparent flipbook frames at 60 FPS."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image

from flipbook_rife import Rife, premultiply, remap_rgba, unpremultiply


ROOT = Path(__file__).resolve().parents[1]
SPRITES = ROOT / "mvp/assets/flipbook"
STUDY = SPRITES / "full_set_60fps"
FPS = 60
WIDTH, HEIGHT = 896, 640
ANCHOR = (448, 546)
PAGE_SIZE = 2048
GUTTER = 4


def load_pose(folder, key, legacy_frame=None):
    source = (folder / key.get("image", legacy_frame["sheet"] if legacy_frame else "")).resolve()
    original = legacy_frame["rect"] if legacy_frame else key["rect"]
    x, y, w, h = key.get("rect", original)
    with Image.open(source) as image:
        frame = np.array(image.convert("RGBA").crop((x, y, x + w, y + h)))
    if "right_edge" in key:
        rows, columns = zip(*key["right_edge"])
        right_edge = np.interp(np.arange(h) + y, rows, columns) - x
        frame[np.arange(w)[None, :] >= right_edge[:, None]] = 0
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        (frame[..., 3] > key.get("alpha_cutoff", 70)).astype(np.uint8), connectivity=8
    )
    if count < 2:
        raise ValueError(f"No opaque foreground in {source}")
    sizes = stats[1:, cv2.CC_STAT_AREA]
    selected = [1 + np.argmax(sizes)]
    if "keep_area" in key:
        selected = list(1 + np.flatnonzero(sizes >= key["keep_area"]))
    edge = cv2.dilate(np.isin(labels, selected).astype(np.uint8), np.ones((5, 5), np.uint8))
    frame[edge == 0] = 0

    # Origins use coordinates from the original crop.
    # The extended crop can recover an edge from a neighboring cell.
    pivot_x, pivot_y = key["origin"]
    pivot_x += original[0] - x
    pivot_y += original[1] - y
    scale = key["scale"]
    matrix = np.array([[scale, 0, ANCHOR[0] - pivot_x * scale],
                       [0, scale, ANCHOR[1] - pivot_y * scale]])
    aligned = cv2.warpAffine(premultiply(frame), matrix, (WIDTH, HEIGHT), flags=cv2.INTER_LANCZOS4)
    return unpremultiply(aligned), source


def idle_frames(base, length, settings):
    x, y = np.meshgrid(np.arange(WIDTH, dtype=np.float32), np.arange(HEIGHT, dtype=np.float32))
    side = (x - ANCHOR[0]) / 280
    rise = ANCHOR[1] - y
    # Lock the boots and lower legs at the same coordinates in every frame.
    weight = np.clip((rise - settings["lock"]) / 220, 0, 1)
    weight = weight * weight * (3 - 2 * weight)
    cape = np.clip((side - 0.12) * 1.7, 0, 1) * weight
    scarf = cape * np.clip((rise - 275) / 95, 0, 1)
    chest = np.exp(-((rise - 300) / 115) ** 2 - (side / 0.7) ** 2) * weight
    for i in range(length):
        phase = math.tau * i / length
        breath = math.sin(phase)
        wave = np.sin(phase - side * 2) - np.sin(-side * 2)
        map_x = x + chest * (1.5 * side * breath) + cape * 1.6 * wave
        map_y = y + chest * settings["breath"] * breath + (cape * 3.0 + scarf * 1.6) * wave
        yield remap_rgba(base, map_x.astype(np.float32), map_y.astype(np.float32))


def shift_frame(frame, x, y):
    if x == 0 and y == 0:
        return frame
    matrix = np.array([[1, 0, x], [0, 1, y]], dtype=np.float32)
    shifted = cv2.warpAffine(premultiply(frame), matrix, (WIDTH, HEIGHT), flags=cv2.INTER_LINEAR)
    return unpremultiply(shifted)


def action_frames(keys, length, interpolator, registration):
    for (start, art0, lift0), (end, art1, lift1) in zip(keys, keys[1:]):
        yield shift_frame(art0, 0, -lift0)
        dx, dy = registration.get(str(start), (0, 0))
        # Align the head during motion estimation when the poses differ in height.
        sample = interpolator.pair(
            shift_frame(art0, dx / 2, dy / 2), shift_frame(art1, -dx / 2, -dy / 2)
        )
        for i in range(start + 1, end):
            t = (i - start) / (end - start)
            ease = (t + t * t * (3 - 2 * t)) / 2
            lift = lift0 + (lift1 - lift0) * ease
            offset = ease - 0.5
            yield shift_frame(sample(ease), offset * dx, offset * dy - lift)
    end, final, lift = keys[-1]
    yield from [shift_frame(final, 0, -lift)] * (length - end)


def add_effects(frames, folder, layers, hashes):
    effects = []
    for layer in layers:
        path = (folder / layer["image"]).resolve()
        hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        with Image.open(path) as image:
            pixels = premultiply(np.array(image.convert("RGBA")))
        effects.append((layer, pixels, np.array(layer["keys"], dtype=np.float32).T))

    for index, frame in enumerate(frames):
        actor = Image.fromarray(frame)
        for layer, pixels, tracks in effects:
            times, *values = tracks
            x, y, width, height, opacity = (float(np.interp(index, times, v)) for v in values)
            if opacity <= 0:
                continue
            origin_x, origin_y = layer["pivot"]
            matrix = np.array(
                [[width / pixels.shape[1], 0, x - origin_x * width],
                 [0, height / pixels.shape[0], y - origin_y * height]],
                dtype=np.float32,
            )
            warped = cv2.warpAffine(pixels, matrix, (WIDTH, HEIGHT), flags=cv2.INTER_LINEAR)
            effect = Image.fromarray(unpremultiply(warped * opacity))
            if layer.get("behind"):
                actor = Image.alpha_composite(effect, actor)
            else:
                actor = Image.alpha_composite(actor, effect)
        frames[index] = np.array(actor)


def save_video(name, frames, output):
    path = output / "previews" / f"{name}.mp4"
    path.parent.mkdir(exist_ok=True)
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path),
    ]
    background = Image.new("RGBA", (WIDTH, HEIGHT), (24, 33, 44, 255))
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in frames:
            image = Image.alpha_composite(background, Image.fromarray(frame))
            encoder.stdin.write(image.convert("RGB").tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError(f"FFmpeg could not encode {path}")


def pack_clip(name, frames, output, atlas, attachments):
    pages = output / "pages"
    pages.mkdir(exist_ok=True)
    page = Image.new("RGBA", (PAGE_SIZE, PAGE_SIZE))
    number = 1
    x = y = GUTTER
    row_height = page_right = page_bottom = 0
    regions = []
    entries, distinct = [], {}

    def save_page():
        page_name = f"pages/{name}_{number:02}.png"
        image = page.crop((0, 0, page_right, page_bottom))
        image.save(output / page_name, compress_level=5)
        atlas.extend([
            page_name, f"size: {image.width},{image.height}", "format: RGBA8888",
            "filter: Linear,Linear", "repeat: none", *regions, "",
        ])

    for i, frame in enumerate(frames):
        box = Image.fromarray(frame[..., 3]).getbbox()
        if box is None:
            raise ValueError(f"{name} frame {i + 1} has no visible pixels")
        left, top, right, bottom = box
        if min(left, top, WIDTH - right, HEIGHT - bottom) < GUTTER:
            raise ValueError(f"{name} frame {i + 1} reaches the canvas edge at {box}")
        w, h = right - left, bottom - top
        cropped = frame[top:bottom, left:right]
        signature = (box, hashlib.sha256(cropped.tobytes()).digest())
        entry = distinct.get(signature)
        if entry is None:
            if x + w + GUTTER > PAGE_SIZE:
                x = GUTTER
                y += row_height + GUTTER
                row_height = 0
            if y + h + GUTTER > PAGE_SIZE:
                save_page()
                number += 1
                page = Image.new("RGBA", (PAGE_SIZE, PAGE_SIZE))
                x = y = GUTTER
                row_height = page_right = page_bottom = 0
                regions.clear()
            region = f"{name}_{i + 1:03}"
            entry = {
                "attachment": region, "page": f"pages/{name}_{number:02}.png",
                "rect": [x, y, w, h], "offset": [left, top],
            }
            distinct[signature] = entry
            page.paste(Image.fromarray(cropped), (x, y))
            regions.extend([
                region, "  rotate: false", f"  xy: {x},{y}", f"  size: {w},{h}",
                f"  orig: {WIDTH},{HEIGHT}", f"  offset: {left},{HEIGHT - bottom}", "  index: -1",
            ])
            attachments[region] = {
                "type": "region", "path": region, "x": WIDTH / 2 - ANCHOR[0],
                "y": ANCHOR[1] - HEIGHT / 2, "width": WIDTH, "height": HEIGHT,
            }
            x += w + GUTTER
            row_height = max(row_height, h)
            page_right = max(page_right, x)
            page_bottom = max(page_bottom, y + h + GUTTER)
        entries.append({"frame": i + 1, "time": round(i / FPS, 9), **entry})
    save_page()
    return entries, len(distinct)


def save_index(output, clips):
    cards = []
    for name, clip in clips.items():
        cards.append(
            f'<section><h2>{clip["label"]}</h2>'
            f'<p>{len(clip["frames"])} 帧 · {clip["duration"]:.2f} 秒</p>'
            f'<video controls loop muted playsinline preload="metadata" src="previews/{name}.mp4"></video></section>'
        )
    html = """<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>界徐盛 · 60 FPS 逐帧动画</title>
<style>
body{margin:clamp(1rem,4vw,3rem);background:#18212c;color:#eaf0f4;font:16px system-ui,sans-serif}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:1rem}
section{padding:1rem;background:#242f3d;border:1px solid #354456;border-radius:.6rem}
h2{font-size:1.15rem;margin:0}
p{color:#c6d1dc;margin:.4rem 0 .7rem}
video{display:block;width:100%;background:#18212c;border-radius:.3rem}
</style>
<h1>界徐盛 · 60 FPS 逐帧动画</h1>
<p>九个动作使用同一画布和脚底锚点。可在 Godot 中逐帧检查。</p>
<main>
""" + "\n".join(cards) + "\n</main>\n</html>\n"
    (output / "index.html").write_text(html, encoding="utf-8")


def build(args):
    output = args.output.resolve()
    source = json.loads((SPRITES / "full_set/frames.json").read_text(encoding="utf-8"))
    legacy_hashes = {path.replace("\\", "/"): digest for path, digest in source["source_sha256"].items()}
    recipes = json.loads(args.poses.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=False)
    atlas, attachments, animations, clips, hashes = [], {}, {}, {}, {}
    interpolator = None
    for name, spec in recipes["clips"].items():
        if args.clip and name not in args.clip:
            continue
        legacy = source["clips"][name]
        folder = SPRITES / spec["folder"]
        length = round(legacy["duration"] * FPS)
        keys = []
        for key in spec["keys"]:
            old = legacy["frames"][key["old"] - 1] if "old" in key else None
            pose, path = load_pose(folder, key, old)
            path_key = path.relative_to(ROOT).as_posix()
            if path_key not in hashes:
                hashes[path_key] = hashlib.sha256(path.read_bytes()).hexdigest()
                if old and legacy_hashes[path_key] != hashes[path_key]:
                    raise ValueError(f"Key pose source changed at {path_key}")
            keys.append((key["at"], pose, key.get("lift", 0)))
        times = [time for time, _, _ in keys]
        if times[0] != 0 or times[-1] >= length or times != sorted(set(times)):
            raise ValueError(f"Invalid key pose times for {name}: {times}")

        lock = spec.get("idle")
        if lock:
            frames = list(idle_frames(keys[0][1], length, lock))
            lock_y = ANCHOR[1] - lock["lock"]
            if any(not np.array_equal(frame[lock_y:], frames[0][lock_y:]) for frame in frames):
                raise ValueError(f"Boot pixels moved in {name}")
        else:
            if interpolator is None:
                interpolator = Rife(args.model_dir, args.device)
            frames = list(action_frames(keys, length, interpolator, spec.get("registration", {})))
        if "effects" in spec:
            add_effects(frames, folder, spec["effects"], hashes)

        entries, distinct = pack_clip(name, frames, output, atlas, attachments)
        duration = round(length / FPS, 9)
        times = [{"name": entry["attachment"], "time": entry["time"]} for entry in entries]
        times.append({"name": times[-1]["name"], "time": duration})
        animations[name] = {"slots": {"actor": {"attachment": times}}}
        clips[name] = {
            "label": spec.get("label", legacy["label"]), "loop": legacy["loop"], "duration": duration,
            "frames": entries, "distinct_frames": distinct, "key_frames": [at + 1 for at, _, _ in keys],
        }
        if lock:
            clips[name]["locked_rows_start_y"] = lock_y
        if "source" in spec:
            clips[name]["source"] = spec["source"]
        save_video(name, frames, output)
        print(f"{name}: {length} frames, {distinct} distinct", flush=True)

    manifest = {
        "fps": FPS, "canvas": [WIDTH, HEIGHT], "anchor": list(ANCHOR), "source": recipes["source"],
        "source_sha256": hashes, "interpolation": "RIFE 4.25 Lite for actions",
        "total_frames": sum(len(clip["frames"]) for clip in clips.values()), "clips": clips,
    }
    skeleton = {
        "skeleton": {"spine": "4.2.22", "images": "./", "fps": FPS, "width": WIDTH, "height": HEIGHT},
        "bones": [{"name": "root"}],
        "slots": [{"name": "actor", "bone": "root", "attachment": next(iter(attachments))}],
        "skins": [{"name": "default", "attachments": {"actor": attachments}}],
        "animations": animations,
    }
    (output / "frames.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "jie_xusheng.atlas").write_text("\n".join(atlas), encoding="utf-8")
    (output / "jie_xusheng.spjson").write_text(json.dumps(skeleton, separators=(",", ":")) + "\n", encoding="utf-8")
    save_index(output, clips)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--poses", type=Path, default=STUDY / "poses.json")
    parser.add_argument("--model-dir", type=Path, default=ROOT / ".work/flipbook_60_study/rife")
    parser.add_argument("--device", choices=("cpu", "mps", "cuda"), default="cpu")
    parser.add_argument("--output", type=Path, required=True, help="New directory for baked files")
    parser.add_argument("--clip", action="append", help="Bake a single clip for review")
    build(parser.parse_args())
