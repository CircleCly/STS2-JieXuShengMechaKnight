"""Record the native Spine/Godot preview and encode three small review videos."""
from pathlib import Path
import argparse
import subprocess
import sys
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--godot', type=Path, default=ROOT.parent/'tools/godot-spine-4.2-4.5.1/editor/Godot_v4.5.1-stable_win64.exe')
    args = parser.parse_args()
    scratch = ROOT/'.local/spine_preview_movies'
    output = ROOT/'mvp/assets/spine/xusheng/previews'
    scratch.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    startup = None
    if sys.platform == 'win32':
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    for clip, filename in [('charge', 'charge_b'), ('attack_flame', 'flame_chain'), ('wind_up', 'drink_b'), ('attack_cleave', 'jump_cleave_a')]:
        avi = scratch/(filename+'.avi')
        with (scratch/(filename+'.log')).open('w', encoding='utf-8') as log:
            subprocess.run([str(args.godot), '--path', str(ROOT/'mvp'), '--fixed-fps', '30',
                            '--write-movie', str(avi), '--quit-after', '90', '--', 'clip='+clip],
                           cwd=ROOT, stdout=log, stderr=log, startupinfo=startup, check=True)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
                        '-i', str(avi), '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output/(filename+'.mp4'))],
                       startupinfo=startup, check=True)
        print('Saved', output/(filename+'.mp4'), flush=True)


if __name__ == '__main__':
    main()
