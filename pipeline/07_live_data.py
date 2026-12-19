# Step 7. Data for the four live panels under the notebook -> live_data.js + spec_<KEY>.png
#   python 07_live_data.py <project>
# spectrogram strips (magma), loudness for the polygraph, per-word lie scores, 3D face mesh template.
import json, math, wave, numpy as np
from PIL import Image
from matplotlib import cm
from scipy.spatial import Delaunay
from config import load
from common import word_scores
from facemodel import face68, depth

P = load()
SR, HOP = 16000, 1 / 60
A = {}
for n in P.audio_videos:
    w = wave.open(P.afile(n))
    A[n] = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

T = face68()
z = depth(T)
tri = Delaunay(T).simplices
edges = sorted({tuple(sorted((int(a), int(b)))) for t in tri for a, b in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2]))})
edges = [e for e in edges if np.linalg.norm(T[e[0]] - T[e[1]]) < 0.6]

nf = 1024
win = np.hanning(nf)
fbins = np.fft.rfftfreq(nf, 1 / SR)
rows = 90
edgesHz = np.geomspace(70, 5000, rows + 1)
OUT = {'z': [round(float(v), 3) for v in z], 'edges': edges, 'keys': [f['key'] for f in P.frags]}
for f in P.frags:
    dur = f['t1'] - f['t0']
    ncol = int(math.ceil(dur / HOP)) + 1
    spec = np.zeros((rows, ncol))
    rms = np.zeros(ncol)
    for c in range(ncol):
        t = f['t0'] + c * HOP
        for a in f['audio']:
            if a['t0'] <= t < a['t1']:
                k = int((a['src'] + t - a['t0']) * SR)
                seg = A[a['video']][max(0, k - nf // 2):k + nf // 2]
                if len(seg) < nf:
                    break
                X = np.abs(np.fft.rfft(seg * win))
                for r in range(rows):
                    m = (fbins >= edgesHz[r]) & (fbins < edgesHz[r + 1])
                    spec[r, c] = X[m].mean() if m.any() else X[np.argmin(np.abs(fbins - edgesHz[r]))]
                rms[c] = np.sqrt((seg ** 2).mean())
    db = 20 * np.log10(spec + 1e-6)
    top = np.percentile(db[db > -100], 99.5) if (db > -100).any() else 0
    norm = np.clip((db - (top - 60)) / 60, 0, 1)
    Image.fromarray((cm.magma(norm[::-1])[:, :, :3] * 255).astype(np.uint8)).save(P.path(f'spec_{f["key"]}.png'))
    OUT[f['key']] = {'dur': dur, 'hop': HOP, 'rms': [round(float(x), 3) for x in rms / (rms.max() + 1e-9)],
                     'fmin': 70, 'fmax': 5000, 'words': word_scores(P, f)}
open(P.path('live_data.js'), 'w', encoding='utf-8').write('window.LIVE = ' + json.dumps(OUT) + ';')
print('live data:', {f['key']: len(OUT[f['key']]['rms']) for f in P.frags})
