"""Record native Spine/Godot comparisons as review videos."""
from pathlib import Path
import argparse
import subprocess
import sys
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
PREVIEWS = {
    'charge': 'charge_b', 'attack_flame': 'flame_chain', 'wind_up': 'drink_b',
    'attack_cleave': 'jump_cleave_a', 'idle_loop': 'idle_loop', 'hurt': 'hurt',
    'die': 'die', 'hurt_wound': 'hurt_wound', 'idle_loop_wound': 'idle_loop_wound',
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--godot', type=Path, default=ROOT.parent/'tools/godot-spine-4.2-4.5.1/editor/Godot_v4.5.1-stable_win64.exe')
    parser.add_argument('--clip', choices=PREVIEWS, action='append', help='Record this animation; may be repeated')
    parser.add_argument('--output', type=Path, default=ROOT/'mvp/assets/spine/xusheng/previews')
    parser.add_argument('--no-lunge', action='store_true')
    parser.add_argument('--no-speech', action='store_true')
    args = parser.parse_args()
    scratch = ROOT/'.local/spine_preview_movies'
    output = args.output.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    startup = None
    if sys.platform == 'win32':
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    for clip in args.clip or list(PREVIEWS)[:4]:
        filename = PREVIEWS[clip]
        avi = scratch/(filename+'.avi')
        scene_args = ['clip='+clip]
        if args.no_lunge:
            scene_args.append('no-lunge')
        if args.no_speech:
            scene_args.append('no-speech')
        with (scratch/(filename+'.log')).open('w', encoding='utf-8') as log:
            subprocess.run([str(args.godot), '--path', str(ROOT/'mvp'), '--scene', 'res://SpinePreviewer.tscn', '--fixed-fps', '30',
                            '--write-movie', str(avi), '--quit-after', '90', '--', *scene_args],
                           cwd=ROOT, stdout=log, stderr=log, startupinfo=startup, check=True)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
                        '-i', str(avi), '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output/(filename+'.mp4'))],
                       startupinfo=startup, check=True)
        print('Saved', output/(filename+'.mp4'), flush=True)


if __name__ == '__main__':
    main()
