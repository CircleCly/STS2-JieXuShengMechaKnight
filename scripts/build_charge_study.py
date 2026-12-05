"""Pack the charge frames and its viewport motion for the preview and mod."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from build_flipbook_3d import read_frames
from build_flipbook_60fps import ANCHOR, FPS, HEIGHT, WIDTH, pack_clip


STAGE_WIDTH = 1600
ACTOR_SCALE = 1.25


def build(frames_dir, motion_file, output):
    motion = json.loads(motion_file.read_text(encoding="utf-8"))
    count = motion["prototype_frames"]
    frames = read_frames(frames_dir, count)
    samples = motion["frames"]
    phases = motion["phase_samples"]
    contact = samples[phases["contact"] - 1]
    start_x = motion["preview_start_x"]
    target_x = motion["player_target"][0]
    tip_x = (contact["screen_tip"][0] - start_x) / ACTOR_SCALE - contact["offset_px"]
    if len(samples) != count or motion["fps"] != FPS or not np.array_equal(frames[0], frames[-1]):
        raise ValueError("The charge frames, motion samples and idle poses must match")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".charge-", dir=output.parent) as temporary:
        staging = Path(temporary) / "pack"
        staging.mkdir()
        atlas = []
        entries, _ = pack_clip("wrap", frames, staging, atlas, {})
        for entry, sample in zip(entries, samples, strict=True):
            entry["travel_x"] = sample["offset_px"]
        report = {
            "label": "冲锋试做", "loop": False, "return_to": "idle_loop",
            "fps": FPS, "canvas": [WIDTH, HEIGHT], "anchor": list(ANCHOR),
            "duration": round(count / FPS, 9), "start_x": start_x, "player_target": motion["player_target"],
            "motion": {"contact_frame": phases["contact"], "exit_frame": phases["exit"],
                       "entry_frame": phases["entry"], "tip_x": round(tip_x, 4),
                       "target_ratio": target_x / STAGE_WIDTH},
            "frames": entries,
        }
        (staging / "charge.atlas").write_text("\n".join(atlas), encoding="utf-8")
        (staging / "frames.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8")
        staging.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path)
    parser.add_argument("motion", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.frames, args.motion, args.output)
