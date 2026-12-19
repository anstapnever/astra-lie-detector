# Step 6. Build one state per output frame (states.json), the annotated video frames (frames/NNNN.jpg)
# and meta.js (hook, notebook names, summary rows) for page.html.
#   python 06_states.py <project>
import cv2, json, os, numpy as np
from config import load
from common import smooth, noise, words, prob

P = load()
C = P.cfg
FPS = P.fps
VW, VH = 880, 495
os.makedirs(P.path('frames'), exist_ok=True)
TR = {int(v): {int(k): np.float32(p) for k, p in d.items()} for v, d in json.load(open(P.path('tracks.json'))).items()}
F0 = json.load(open(P.path('f0.json')))
CAPS = {v: cv2.VideoCapture(P.vfile(v)) for v in P.used_videos}
VFPS = {v: c.get(5) for v, c in CAPS.items()}
POS = {v: -1 for v in CAPS}
SID = C['subject'].get('id', 'subject')


def read(v, fi):
    c = CAPS[v]
    if POS[v] != fi - 1:
        c.set(cv2.CAP_PROP_POS_FRAMES, fi)
    ok, fr = c.read()
    POS[v] = fi
    if not ok:
        raise SystemExit(f'cannot read frame {fi} of v{v}.mp4: is the piece inside the video?')
    return fr


WORDS = {f['key']: words(P, f) for f in P.frags}


def f0_series(f, t):
    return [[round(tt - f['t0'], 3), p] for tt, p, spk in F0
            if f['t0'] <= tt <= t and p and spk == 'S' and 110 <= p <= 320]


LAST_LM = None


def annotate(fr, v, fi, t, f, p):
    """OpenCV-looking overlay: 68 green points, face box with LIE / TRUTH label, yellow debug text"""
    global LAST_LM
    h, w = fr.shape[:2]
    k = VW / w
    img = cv2.resize(fr, (VW, VH), interpolation=cv2.INTER_AREA)
    d = TR.get(v)
    near = min(d, key=lambda q: abs(q - fi)) if d else None
    if near is not None and abs(near - fi) <= 2:
        Pt = d[near] * k
        c = (Pt.min(0) + Pt.max(0)) / 2
        sz = max(Pt.max(0) - Pt.min(0))
        LAST_LM = [[round(float(x), 3), round(float(y), 3)] for x, y in (Pt - c) / sz]
        for x, y in Pt:
            cv2.circle(img, (int(x), int(y)), 2, (0, 255, 0), -1, cv2.LINE_AA)
        x0, y0 = np.percentile(Pt, 4, axis=0)
        x1, y1 = np.percentile(Pt, 96, axis=0)
        mx, my = (x1 - x0) * .14, (y1 - y0) * .22
        x0, y0, x1, y1 = int(x0 - mx), int(y0 - my * 1.6), int(x1 + mx), int(y1 + my * .5)
        if p is None:
            col, lab = (0, 215, 255), 'subject silent'
        elif p >= 50:
            col, lab = (0, 0, 255), f'LIE {p:.1f}%'
        else:
            col, lab = (0, 170, 0), f'TRUTH {100 - p:.1f}%'
        x0, x1 = max(2, x0), min(VW - 3, x1)
        y1 = min(VH - 3, y1)
        y0 = max(y0, 44)                       # keep the label inside the frame
        sc = 0.62 if (x1 - x0) < 150 else 0.95
        cv2.rectangle(img, (x0, y0), (x1, y1), col, 2)
        (tw, th), _ = cv2.getTextSize(lab, cv2.FONT_HERSHEY_SIMPLEX, sc, 2)
        cv2.rectangle(img, (x0 - 1, y0 - th - 14), (x0 + tw + 10, y0), col, -1)
        cv2.putText(img, lab, (x0 + 5, y0 - 7), cv2.FONT_HERSHEY_SIMPLEX, sc, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.putText(img, f'id=0 {SID} conf={0.97 + 0.01 * noise(t, 9):.2f}', (x0, min(VH - 6, y1 + 16)),
                    cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 255, 0), 1, cv2.LINE_AA)
    ff = f0_series(f, t)
    cur = ff[-1][1] if ff else None
    n, N = int((t - f['t0']) * FPS), int((f['t1'] - f['t0']) * FPS)
    lines = [f'frame {n:04d}/{N:04d}  t={t - f["t0"]:.2f}s  {FPS:.1f}fps', f'f0={cur:.1f}Hz' if cur else 'f0=--', f'src={v}:{fi}']
    for i, s in enumerate(lines):
        cv2.putText(img, s, (10, 22 + i * 20), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 255), 1, cv2.LINE_AA)
    return img


PRE, POST = 'res = astra.detect_deception("', '", debug=True)'
FINAL = 'astra.summary(res_all)'


def code_at(t):
    """the notebook cell: shows the current file, then deletes it and types the next one"""
    for i, f in enumerate(P.frags):
        if t < f['t1']:
            return PRE + f['code_file'] + POST, False
        nxt = P.frags[i + 1] if i + 1 < len(P.frags) else None
        end = nxt['t0'] if nxt else P.summary_t0
        if t < end:
            old = f['code_file']
            u = (t - f['t1']) / max(1e-6, end - f['t1'])
            if nxt is None:
                full = PRE + old + POST
                if u < .35:
                    return full[:max(0, int(len(full) * (1 - u / .35)))], True
                return FINAL[:int(len(FINAL) * min(1, (u - .35) / .5))], True
            new = nxt['code_file']
            if u < .3:
                return PRE + old[:int(len(old) * (1 - u / .3))] + POST, True
            return PRE + new[:int(len(new) * min(1, (u - .3) / .5))] + POST, True
    return FINAL, False


def counter_at(f, t):
    c = f.get('counter')
    if not c:
        return None
    vs = P.video_src(t)
    n = sum(1 for d in c['src_times'] if vs and vs[0] == c['video'] and vs[1] >= d)
    if t >= c['spin_at']:
        n0 = len(c['src_times'])
        n = int(n0 + (c['final'] - n0) * smooth((t - c['spin_at']) / c.get('spin_dur', 0.8)))
    return n


states = []
NF = int(round(P.dur * FPS))
for n in range(NF):
    t = n / FPS
    f = P.frag_at(t)
    code, typing = code_at(t)
    S = dict(t=round(t, 3), code=code, typing=typing)
    if t >= P.summary_t0:
        S.update(mode='summary', u=round(t - P.summary_t0, 3), cell=P.summary.get('cell', 20))
    elif f is None:
        S.update(mode='blank', cell=None)
    else:
        v, src = P.video_src(t)
        fi = int(round(src * VFPS[v]))
        p = prob(P, f, t)
        img = annotate(read(v, fi), v, fi, t, f, p)
        cv2.imwrite(P.path('frames', f'{n:04d}.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        ff = f0_series(f, t)
        cur = ff[-1][1] if ff else None
        spk = 'subject (' + C['subject']['name'].split()[-1] + ')' if t >= P.subject_start(f) else 'interviewer (Q)'
        el = t - f['t0']
        stats = [s.format(f0=(f'{cur:5.1f} Hz' if cur else '  --   '), spk=spk) for s in f.get('stats', [])]
        nshow = len(stats) if f.get('stats_all_at_once') else min(len(stats), int(el / 0.22) + 1)
        # caption = the current line of speech (resets on pauses, speaker changes, 8 words)
        line = []
        for w in WORDS[f['key']]:
            if w['t'] > t + 0.02:
                break
            if line and (w['t'] - line[-1]['e'] > 0.55 or len(line) >= 8 or w['spk'] != line[-1]['spk']):
                line = []
            line.append(w)
        if line and t - line[-1]['e'] > 1.2:
            line = []
        S.update(lm=LAST_LM, mode='frag', key=f['key'], cell=f['cell'], img=f'frames/{n:04d}.jpg', p=p,
                 lock=t >= f['lock'], label=f['label'], fp=f['p'], src=f['src'], stats=stats[:nshow], f0=ff, pp=[],
                 el=round(el, 3), dur=round(f['t1'] - f['t0'], 3), cap=[[w['w'], w['spk']] for w in line],
                 note=f.get('note'), warn=f.get('warn') if el > 2.2 else None, dk=counter_at(f, t))
    states.append(S)

hist = {}
for S in states:              # lie-probability history, for the polygraph pens
    if S['mode'] == 'frag':
        h = hist.setdefault(S['key'], [])
        if S['p'] is not None:
            h.append([S['el'], round(S['p'], 2)])
        S['pp'] = list(h)
json.dump(states, open(P.path('states.json'), 'w'))

# meta.js: everything page.html shows that is not per frame
rows = []
for f in P.frags:
    tt = P.summary.get('thumbs', {}).get(f['key'], f['lock'])
    fn = min(NF - 1, int(round(tt * FPS)))
    while fn > 0 and not os.path.exists(P.path('frames', f'{fn:04d}.jpg')):
        fn -= 1
    rows.append([f'frames/{fn:04d}.jpg', f.get('summary_quote', f['src']), f['label'], f'{f["p"]:.1f}%'])
counters = {f['key']: f['counter'] for f in P.frags if f.get('counter')}
meta = dict(hook=C['hook'], notebook=C['notebook'], rows=rows, verdict=P.summary.get('verdict', []),
            row_step=P.summary.get('row_step', 0.3), counters=counters,
            voice_norm=C['subject'].get('voice_norm', [165, 255]))
open(P.path('meta.js'), 'w', encoding='utf-8').write('window.META = ' + json.dumps(meta) + ';')
print('states:', NF, 'frames,', P.dur, 's')
