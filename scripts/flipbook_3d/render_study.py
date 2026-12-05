"""Render transparent frames from the study's fixed camera."""

import argparse
import json
from pathlib import Path
import shutil
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from study_clips import CLIPS


def guard_inputs(rig):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = rig.evaluated_get(depsgraph)
    values = []
    for bone in evaluated.pose.bones:
        values.extend(value for row in bone.matrix_basis for value in row)
        values.extend(constraint.influence for constraint in bone.constraints)
    values.extend(evaluated[key] for key in rig.keys() if isinstance(rig[key], float))
    fire = bpy.data.collections.get("Painted fire")
    if fire:
        values.extend(float(obj.evaluated_get(depsgraph).hide_render) for obj in fire.objects)
    return values


def copy_pose(rig, source, pose, frame):
    delta = max(abs(a - b) for a, b in zip(pose, guard_inputs(rig), strict=True))
    if delta > 0.00001:
        raise ValueError(f"{frame} does not match the pose in {source}")
    # Reuse the render so Cycles sampling cannot change the seam pixels.
    shutil.copyfile(source, frame)


def render(output, selected, samples):
    scene = bpy.context.scene
    ranges = json.loads(scene["Clip ranges"])
    if not selected and ranges != {name: [clip.start, clip.count] for name, clip in CLIPS.items()}:
        raise ValueError("The Blender file does not contain the full clip set")
    if unknown := selected.keys() - ranges.keys():
        raise ValueError(f"Unknown clips: {sorted(unknown)}")
    rig = next(obj for obj in scene.objects if obj.type == "ARMATURE")
    if samples:
        scene.cycles.samples = samples

    def render_frame(path):
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)

    guards = {}
    if not selected:
        for name, clip in CLIPS.items():
            if clip.loop:
                scene.frame_set(clip.start)
                path = output / name / "0001.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                render_frame(path)
                guards[name] = (path, guard_inputs(rig))

    for clip, (start, count) in ranges.items():
        if selected and clip not in selected:
            continue
        folder = output / clip
        folder.mkdir(parents=True, exist_ok=True)
        hold = None
        for index in (selected[clip] if selected else range(1, count + 1)):
            if not 1 <= index <= count:
                raise ValueError(f"{clip} frame {index} is out of range")
            scene.frame_set(start + index - 1)
            frame = folder / f"{index:04}.png"
            if selected:
                render_frame(frame)
                continue
            spec = CLIPS[clip]
            if index == 1:
                if not spec.loop:
                    copy_pose(rig, *guards[spec.start_guard], frame)
            elif index == count and spec.end_guard:
                copy_pose(rig, *guards[spec.end_guard], frame)
            elif hold:
                copy_pose(rig, *hold, frame)
            else:
                render_frame(frame)
                if index == spec.hold_from:
                    hold = (frame, guard_inputs(rig))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int)
    parser.add_argument("--clip", action="append", default=[], metavar="NAME:FRAME,FRAME")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    selected = {}
    for entry in args.clip:
        name, frames = entry.split(":")
        selected[name] = [int(frame) for frame in frames.split(",")]
    render(args.output.resolve(), selected, args.samples)
