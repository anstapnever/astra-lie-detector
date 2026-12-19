# Step 1. Get every source video into the project folder as v<N>.mp4 (H.264) + a<N>.wav (16 kHz mono).
#   python 01_fetch.py <project>
# A video entry in project.json can have "url" (downloaded with yt-dlp) or "file" (a local path).
# Optional "format" is passed to yt-dlp as-is, e.g. "136+234" when the default format gives HTTP 403.
import json, os, shutil, subprocess, sys
from config import load

P = load()
FALLBACKS = ['bestvideo[height<=1080][vcodec^=avc1]+bestaudio[ext=m4a]',
             'bestvideo[height<=1080]+bestaudio', 'best[height<=1080]', 'best']


def run(cmd):
    print('  $', ' '.join(cmd), flush=True)
    return subprocess.run(cmd).returncode == 0


def codec(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=codec_name',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    return r.stdout.strip()


for key, v in sorted(P.cfg['videos'].items(), key=lambda kv: int(kv[0])):
    n = int(key)
    out = P.vfile(n)
    if os.path.exists(out):
        print(f'v{n}: already here')
    else:
        raw = P.path(f'raw_v{n}')
        if v.get('file'):
            src = v['file']
        else:
            ok = False
            for fmt in ([v['format']] if v.get('format') else []) + FALLBACKS:
                if run(['yt-dlp', '-f', fmt, '--merge-output-format', 'mkv', '-o', raw + '.%(ext)s', v['url']]):
                    ok = True
                    break
            if not ok:
                sys.exit(f'v{n}: download failed. Try another "format" (yt-dlp -F {v["url"]}) or put a local "file".')
            src = next(P.path(f) for f in os.listdir(P.dir) if f.startswith(f'raw_v{n}.'))
        if codec(src) == 'h264' and src.endswith('.mp4'):
            shutil.copy(src, out)
        else:  # OpenCV seeks reliably only in H.264
            run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-c:v', 'libx264', '-preset', 'fast', '-crf', '16',
                 '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', out])
        if not v.get('file'):
            os.remove(src)
    wav = P.afile(n)
    if not os.path.exists(wav):
        run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-ac', '1', '-ar', '16000', wav])
    print(f'v{n}: ok ({os.path.getsize(out) / 1e6:.0f} MB)')
