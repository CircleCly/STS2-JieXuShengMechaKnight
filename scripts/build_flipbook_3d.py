"""Pack the Blender study frames with the existing 60 FPS flipbook builder."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from build_flipbook_60fps import ANCHOR, FPS, HEIGHT, WIDTH, pack_clip, save_video
from flipbook_3d.study_clips import CLIPS


def read_frame(path):
    with Image.open(path) as image:
        if image.size != (WIDTH, HEIGHT) or image.mode != "RGBA":
            raise ValueError(f"Expected a {WIDTH} x {HEIGHT} RGBA image at {path}")
        return np.array(image)


def read_frames(folder, count):
    paths = sorted(folder.glob("*.png"))
    expected = [f"{index:04}.png" for index in range(1, count + 1)]
    if [path.name for path in paths] != expected:
        raise ValueError(f"Expected {count} consecutive PNG files in {folder}")

    return [read_frame(path) for path in paths]


def pack_frames(source, output):
    output.mkdir()
    atlas, attachments, animations, clips = [], {}, {}, {}
    guards = {name: read_frame(source / name / "0001.png") for name, clip in CLIPS.items() if clip.loop}
    for name, clip in CLIPS.items():
        images = read_frames(source / name, clip.count)
        if not np.array_equal(images[0], guards[clip.start_guard]):
            raise ValueError(f"The first frame of {name} differs from {clip.start_guard}")
        if clip.end_guard and not np.array_equal(images[-1], guards[clip.end_guard]):
            raise ValueError(f"The last frame of {name} differs from {clip.end_guard}")
        if clip.hold_from and any(not np.array_equal(image, images[clip.hold_from - 1])
                                  for image in images[clip.hold_from:]):
            raise ValueError(f"{name} does not hold its last pose starting at frame {clip.hold_from}")

        entries, distinct = pack_clip(name, images, output, atlas, attachments)
        duration = round(len(entries) / FPS, 9)
        timeline = [{"name": entry["attachment"], "time": entry["time"]} for entry in entries]
        timeline.append({"name": timeline[-1]["name"], "time": duration})
        animations[name] = {"slots": {"actor": {"attachment": timeline}}}
        clips[name] = {
            "label": clip.label,
            "loop": clip.loop,
            "duration": duration,
            "frames": entries,
            "distinct_frames": distinct,
        }
        if clip.return_to:
            clips[name]["return_to"] = clip.return_to
        save_video(name, images, output)
        print(f"{name}: {len(entries)} frames, {distinct} distinct", flush=True)

    skeleton = {
        "skeleton": {
            "spine": "4.2.22", "images": "./", "fps": FPS, "width": WIDTH, "height": HEIGHT,
        },
        "bones": [{"name": "root"}],
        "slots": [{"name": "actor", "bone": "root", "attachment": next(iter(attachments))}],
        "skins": [{"name": "default", "attachments": {"actor": attachments}}],
        "animations": animations,
    }
    report = {
        "fps": FPS,
        "canvas": [WIDTH, HEIGHT],
        "anchor": list(ANCHOR),
        "clip_order": list(CLIPS),
        "total_frames": sum(len(clip["frames"]) for clip in clips.values()),
        "idle_first_frame_sha256_rgba": hashlib.sha256(guards["idle_loop"].tobytes()).hexdigest(),
        "guard_frame_sha256_rgba": {name: hashlib.sha256(image.tobytes()).hexdigest()
                                     for name, image in guards.items()},
        "clips": clips,
    }
    (output / "frames.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    (output / "jie_xusheng.atlas").write_text("\n".join(atlas), encoding="utf-8")
    (output / "jie_xusheng.spjson").write_text(json.dumps(skeleton, separators=(",", ":")) + "\n",
                                              encoding="utf-8")


def write_pack(source, output):
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".pack-", dir=output.parent) as temporary:
        staging = Path(temporary) / "pack"
        pack_frames(source, staging)
        staging.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path, help="Directory with a PNG sequence for each clip")
    parser.add_argument("output", type=Path, help="New directory for the atlas, Spine and videos")
    args = parser.parse_args()
    write_pack(args.frames, args.output)
