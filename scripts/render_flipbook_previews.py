"""Render short 30 fps review movies for every generated flipbook clip."""
from pathlib import Path
import subprocess
import sys
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
GODOT = ROOT.parent / 'tools/godot-spine-4.2-4.5.1/editor/Godot_v4.5.1-stable_win64.exe'
FPS = 30


def main():
    import json
    report = json.loads((ROOT/'mvp/assets/flipbook/full_set/frames.json').read_text(encoding='utf-8'))
    output = ROOT/'mvp/assets/flipbook/full_set/previews'
    scratch = ROOT/'.local/flipbook_movies'
    output.mkdir(parents=True, exist_ok=True)
    scratch.mkdir(parents=True, exist_ok=True)
    startup = None
    if sys.platform == 'win32':
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    cards = []
    for clip, meta in report['clips'].items():
        seconds = float(meta['duration'])
        if clip in ('charge', 'attack_cleave'):
            seconds = 1.9  # leave time to read the native-style speech bubble
        frames = max(24, round(seconds*FPS))
        avi = scratch/f'{clip}.avi'
        log_path = scratch/f'{clip}.log'
        args = [str(GODOT), '--path', str(ROOT/'mvp'), '--fixed-fps', str(FPS),
                '--write-movie', str(avi), '--quit-after', str(frames), '--', f'clip={clip}']
        with log_path.open('w', encoding='utf-8') as log:
            proc = subprocess.run(args, cwd=ROOT, stdout=log, stderr=log, startupinfo=startup)
        if not avi.exists() or avi.stat().st_size == 0:
            raise RuntimeError(f'Godot did not write {avi}; see {log_path}')
        mp4 = output/f'{clip}.mp4'
        enc = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
                              '-i', str(avi), '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(mp4)],
                             startupinfo=startup)
        if enc.returncode:
            raise RuntimeError(f'ffmpeg failed encoding {mp4}')
        avi.unlink()
        cards.append(f'<section><h2>{meta["label"]}</h2><p>{clip} · {seconds:.2f} s · {len(meta["frames"])} frames</p><video controls loop muted playsinline src="previews/{clip}.mp4"></video></section>')
        print(f'{clip}: {mp4.stat().st_size:,} bytes (Godot exit {proc.returncode})', flush=True)
    html = '''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>界徐盛逐帧动作集</title><style>body{margin:2rem;background:#18212c;color:#e5e9ed;font:16px system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:1.5rem}section{background:#263442;padding:1rem;border-radius:.5rem}h1{margin-top:0}h2{margin:.2rem 0}p{color:#bec9d2}video{width:100%;background:#101820;border-radius:.3rem}</style><h1>界徐盛 · 整帧原画动作</h1><p>研究预览，共九组动画。画面按完整人物原画逐帧切换；尚未接入游戏战斗。</p><main>'''+'\n'.join(cards)+'''</main>'''
    (ROOT/'mvp/assets/flipbook/full_set/index.html').write_text(html, encoding='utf-8')


if __name__ == '__main__':
    main()
