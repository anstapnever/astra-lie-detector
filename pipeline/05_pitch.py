# Step 5. Real voice pitch (YIN) of every audio piece, on the output timeline -> f0.json
#   python 05_pitch.py <project>
# Prints the median pitch of the subject in every fragment. Put that number in the stats if it is telling.
import json, wave, numpy as np
from config import load

P = load()
SR = 16000


def load_wav(n):
    w = wave.open(P.afile(n))
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


A = {n: load_wav(n) for n in P.audio_videos}


def yin(x, fmin=70, fmax=400, th=0.3):
    W = len(x) // 2
    tmin, tmax = SR // fmax, SR // fmin
    d = np.array([np.sum((x[:W] - x[t:t + W]) ** 2) for t in range(tmax + 1)])
    c = np.cumsum(d[1:])
    dn = np.ones_like(d)
    dn[1:] = d[1:] * np.arange(1, len(d)) / np.maximum(c, 1e-9)
    for t in range(tmin, tmax):
        if dn[t] < th:
            while t + 1 < tmax and dn[t + 1] < dn[t]:
                t += 1
            return SR / t
    return None


out = []
for f in P.frags:
    for a in f['audio']:
        x = A[a['video']]
        s, dur = a['src'], a['t1'] - a['t0']
        r = [np.sqrt((x[int((s + u) * SR):int((s + u) * SR) + 1100] ** 2).mean()) for u in np.arange(0, dur, 0.02)]
        gate = 0.25 * np.percentile(r, 90)       # per piece, so quiet tapes still get a pitch line
        for t in np.arange(a['t0'], a['t1'], 0.02):
            k = int((s + t - a['t0']) * SR)
            seg = x[k:k + 1100]
            if len(seg) < 1100 or np.sqrt((seg ** 2).mean()) < gate:
                out.append([round(t, 3), None, a.get('speaker', 'S')])
                continue
            f0 = yin(seg - seg.mean())
            out.append([round(t, 3), round(f0, 1) if f0 else None, a.get('speaker', 'S')])
json.dump(out, open(P.path('f0.json'), 'w'))
for f in P.frags:
    v = [p for t, p, spk in out if p and spk == 'S' and f['t0'] <= t < f['t1']]
    print(f['key'], 'subject median f0:', round(float(np.median(v)), 1) if v else None, 'Hz from', len(v), 'frames')
