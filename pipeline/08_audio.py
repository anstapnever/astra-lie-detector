# Step 8. The soundtrack: the original speech, a heartbeat that speeds up with the lie probability,
# a low drone, and UI sounds (alarm on LIE, chime on TRUTH, typing, counter ticks, summary hits).
# Everything is synthesised with numpy, no samples.  ->  mix_raw.wav (48 kHz stereo)
#   python 08_audio.py <project>
import json, subprocess, wave, numpy as np
from config import load

P = load()
SR = 48000
DUR = P.dur
N = int(DUR * SR) + SR
L = np.zeros(N)
R = np.zeros(N)
S = json.load(open(P.path('states.json')))
rng = np.random.default_rng(7)
HOLDS = [f['hold_breath'] for f in P.frags if f.get('hold_breath')]


def src_audio(v, a, b):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(b - a), '-i', P.vfile(v), '-ac', '1',
                          '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float64) / 32768


def add(x, t, gl=1.0, gr=None):
    gr = gl if gr is None else gr
    i = int(t * SR)
    x = x[:max(0, N - i)]
    L[i:i + len(x)] += x * gl
    R[i:i + len(x)] += x * gr


def env(n, a=0.002, d=0.1):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


# ---- speech: every piece levelled to the same loudness, short fades so cuts do not click
for f in P.frags:
    for a in f['audio']:
        x = src_audio(a['video'], a['src'], a['src'] + (a['t1'] - a['t0']))
        if not len(x):
            continue
        act = x[np.abs(x) > 0.02]
        x = x * (0.11 / (np.sqrt((act ** 2).mean()) + 1e-9) if len(act) else 1) * a.get('gain', 1.0)
        fi, fo = int(0.02 * SR), int(0.06 * SR)
        x[:fi] *= np.linspace(0, 1, fi)
        x[-fo:] *= np.linspace(1, 0, fo)
        add(x, a['t0'])


# ---- heartbeat: rate and weight follow the lie probability; silent while holding breath before a twist
def thump(f0=58, d=0.16, amp=1.0):
    n = int(d * SR * 2)
    t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 1.2 * np.exp(-t / 0.02))) / SR
    return (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * env(n, 0.003, d) * amp


def st(t):
    return S[min(len(S) - 1, int(t * P.fps))]


t = 0.0
while t < P.summary_t0 + 0.2:
    s = st(t)
    p = s.get('p') if s['mode'] == 'frag' else None
    silent = any(a <= t < b for a, b in HOLDS)
    if s['mode'] == 'frag' and not silent:
        amp = 0.35 if p is None else 0.3 + 0.3 * (p / 100)
        add(thump(58, 0.16, amp), t, .9, .9)
        add(thump(52, 0.2, amp * 0.7), t + 0.13, .9, .9)
    bpm = 72 if p is None else 70 + 60 * (p / 100)
    if s['mode'] == 'frag' and s.get('lock'):
        bpm = 60
    t += 60 / bpm

# ---- low drone, ducked while holding breath
tt = np.arange(N) / SR
dr = 0.035 * (np.sin(2 * np.pi * 36.7 * tt) + 0.5 * np.sin(2 * np.pi * 55 * tt + 1)
              + 0.25 * np.sin(2 * np.pi * 73.4 * tt * (1 + 0.002 * np.sin(tt))))
g = np.ones(N)
for a, b in HOLDS:
    g[int(a * SR):int(b * SR)] = 0.08
g = np.convolve(g, np.ones(2400) / 2400, mode='same') * np.clip(tt / 0.4, 0, 1)
L += dr * g
R += dr * g * 0.95


# ---- UI sounds
def beep(f, d, amp=.18):
    n = int(d * SR)
    s = np.sin(2 * np.pi * f * np.arange(n) / SR)
    return (np.sign(s) * 0.5 + s * .5) * env(n, .002, d) * amp


def click(amp=.12):
    n = int(.012 * SR)
    return rng.normal(0, 1, n) * env(n, .0005, .003) * amp


def boom(amp=.6):
    n = int(1.2 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(45 + 80 * np.exp(-t / .05)) / SR) * env(n, .004, .45) * amp


def chime(amp=.16):
    out = np.zeros(int(1.6 * SR))
    for i, f in enumerate([1046.5, 1318.5, 1568.0, 2093.0]):
        o = int(i * .07 * SR)
        n = len(out) - o
        out[o:] += np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, .003, .5) * amp
    return out


def blip(amp=.08):
    n = int(.06 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(1800 - 9000 * t) / SR) * env(n, .002, .03) * amp


for f in P.frags:
    if f['label'] == 'LIE':
        add(boom(), f['lock'])
        for i, (hz, gl, gr) in enumerate([(880, .8, 1), (660, 1, .8), (880, .8, 1)]):
            add(beep(hz, .11), f['lock'] + .02 + .15 * i, gl, gr)
    else:
        add(chime(), f['lock'])
    c = f.get('counter')
    if c:
        for d in c['src_times']:      # a tick each time the phrase is said
            for pc in f['pieces']:
                if pc['video'] == c['video'] and not pc.get('freeze') and pc['src'] <= d < pc['src'] + pc['t1'] - pc['t0']:
                    add(beep(1200, .05, .07), pc['t0'] + d - pc['src'])
        for k in range(28):           # the counter spinning up
            add(click(.07), c['spin_at'] + c.get('spin_dur', 0.8) * (k / 28) ** 1.6)
prev = None
for n, s in enumerate(S):            # typing in the notebook cell
    c = len(s['code'])
    if prev is not None and c != prev and s['typing']:
        add(click(.1 + .05 * rng.random()), n / P.fps, .8 + .2 * rng.random(), .8 + .2 * rng.random())
    prev = c
for f in P.frags[1:]:
    add(blip(), f['t0'])
add(blip(), P.summary_t0)
step = P.summary.get('row_step', 0.3)
nr = len(P.frags)
for i in range(nr):
    add(click(.16), P.summary_t0 + step * (i + 1))
for j, _ in enumerate(P.summary.get('verdict', [])):
    add(boom(.8 if j == 0 else .5), P.summary_t0 + step * (nr + 2 + 2 * j))
    if j == 0:
        add(beep(440, .25, .12), P.summary_t0 + step * (nr + 2))

M = np.stack([L, R], 1)[:int(DUR * SR)]
fo = int(.5 * SR)
M[-fo:] *= np.linspace(1, 0, fo)[:, None]
M = np.clip(M, -1, 1)
w = wave.open(P.path('mix_raw.wav'), 'wb')
w.setnchannels(2)
w.setsampwidth(2)
w.setframerate(SR)
w.writeframes((M * 32767).astype(np.int16).tobytes())
w.close()
print('mix_raw.wav', DUR, 's')
