# Shared timing helpers: smooth steps, deterministic noise, words on the output timeline, the lie curve.
import json, math


def smooth(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def noise(t, s):
    return math.sin(t * 7.1 + s) * .5 + math.sin(t * 12.7 + s * 2) * .3 + math.sin(t * 23.3 + s * 3) * .2


_T = {}


def transcript(P, v):
    if v not in _T:
        _T[v] = json.load(open(P.tfile(v), encoding='utf-8'))
    return _T[v]


def words(P, f):
    """every spoken word of a fragment, output time, with its speaker (S = subject, Q = interviewer)"""
    W = []
    for a in f['audio']:
        s, dur = a['src'], a['t1'] - a['t0']
        for seg in transcript(P, a['video']):
            for ws, we, w in seg['w']:
                if s - 0.05 <= ws < s + dur - 0.05:
                    W.append(dict(t=round(a['t0'] + ws - s, 3), e=round(a['t0'] + we - s, 3), w=w.strip(),
                                  spk=a.get('speaker', 'S'), frag=f['key']))
    return W


def ramp(P, f):
    p0 = f.get('p0', 10 if f['label'] == 'LIE' else 55)
    a, b = f.get('ramp', [P.subject_start(f), f['lock']])
    return p0, a, b


def prob(P, f, t):
    """lie probability shown at output time t (None while the subject has not spoken yet)"""
    if t < P.subject_start(f):
        return None
    if t >= f['lock']:
        return f['p']
    p0, a, b = ramp(P, f)
    x = smooth((t - a) / max(1e-6, b - a))
    p = p0 + (f['p'] - p0) * x + 4.5 * noise(t, 3) * (1 - x)
    return max(0.5, min(99.0, p))


def word_scores(P, f):
    """per-word bars for the live panel, fragment-relative time; interviewer words get None (grey)"""
    out = []
    p0, a, b = ramp(P, f)
    for w in words(P, f):
        base = p0 + (f['p'] - p0) * smooth((w['t'] - a) / max(1e-6, b - a))
        h = (math.sin(len(out) * 12.9898 + len(w['w']) * 78.233) * 43758.5453) % 1
        sc = None if w['spk'] != 'S' else max(2, min(99.5, base + (h - 0.5) * 30))
        out.append({'t': round(w['t'] - f['t0'], 3), 'w': w['w'].strip('.,?!'), 's': None if sc is None else round(sc, 1)})
    return out
