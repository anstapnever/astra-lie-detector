# Step 9. Render states.json through page.html frame by frame (headless Chromium) into silent.mp4,
# or save stills to check the layout first.
#   python 09_capture.py <project>                 full render  -> silent.mp4
#   python 09_capture.py <project> 100,400,640     stills       -> still_0100.png ...
import json, os, shutil, subprocess, sys
from pathlib import Path
from config import load, HERE
from playwright.sync_api import sync_playwright

P = load()
for f in ('page.html', 'live.js'):
    shutil.copy(os.path.join(HERE, f), P.path(f))
if not os.path.exists(P.path('DejaVuSans.ttf')):          # the matplotlib font, so the plots look like matplotlib
    import matplotlib
    shutil.copy(os.path.join(matplotlib.get_data_path(), 'fonts', 'ttf', 'DejaVuSans.ttf'), P.path('DejaVuSans.ttf'))
S = json.load(open(P.path('states.json')))
only = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
url = Path(P.path('page.html')).as_uri()
WAIT = '() => Promise.all([...document.images].filter(i=>i.src).map(i=>i.decode().catch(()=>0)))'


def browser(p):
    for ch in ('chrome', 'msedge', None):          # any installed Chromium works
        try:
            return p.chromium.launch(channel=ch) if ch else p.chromium.launch()
        except Exception:
            continue
    raise SystemExit('no Chromium found: run  python -m playwright install chromium')


with sync_playwright() as p:
    b = browser(p)
    pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    pg.goto(url)
    pg.wait_for_timeout(500)
    if only:
        for n in only:
            pg.evaluate('s => render(s)', S[n])
            pg.evaluate(WAIT)
            pg.screenshot(path=P.path(f'still_{n:04d}.png'))
        print('stills:', ', '.join(f'still_{n:04d}.png' for n in only))
    else:
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(P.fps), '-i', '-',
                               '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p',
                               P.path('silent.mp4')], stdin=subprocess.PIPE)
        for n, s in enumerate(S):
            pg.evaluate('s => render(s)', s)
            pg.evaluate(WAIT)
            ff.stdin.write(pg.screenshot(type='jpeg', quality=95))
            if n % 150 == 0:
                print(f'{n}/{len(S)}', flush=True)
        ff.stdin.close()
        ff.wait()
        print('silent.mp4 done')
    b.close()
