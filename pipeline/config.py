# Loads <project>/project.json and gives every script the same view of the edit.
# Usage in a script:  from config import load;  P = load()   (reads the project folder from argv[1])
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


class Project:
    def __init__(self, folder):
        self.dir = os.path.abspath(folder)
        with open(os.path.join(self.dir, 'project.json'), encoding='utf-8') as f:
            self.cfg = json.load(f)
        c = self.cfg
        self.fps = c.get('fps', 30)
        self.frags = c['fragments']
        self.shots = c.get('shots', [])
        self.summary = c['summary']
        self.summary_t0 = self.summary['t0']
        self.dur = round(self.summary_t0 + self.summary['dur'], 3)
        self.videos = sorted({int(k) for k in c['videos']})
        self.used_videos = sorted({p['video'] for f in self.frags for p in f['pieces']})
        self.audio_videos = sorted({a['video'] for f in self.frags for a in f['audio']})
        self.check()

    # paths inside the project folder
    def path(self, *p):
        return os.path.join(self.dir, *p)

    def vfile(self, v):
        return self.path(f'v{v}.mp4')

    def afile(self, v):
        return self.path(f'a{v}.wav')

    def tfile(self, v):
        return self.path(f't{v}.json')

    def video_src(self, t):
        """output time t -> (video, source time) or None"""
        for f in self.frags:
            for pc in f['pieces']:
                if pc['t0'] <= t < pc['t1']:
                    if pc.get('freeze'):
                        return pc['video'], pc['src']
                    return pc['video'], pc['src'] + max(0.0, (t - pc['t0']) - pc.get('freeze_head', 0))
        return None

    def frag_at(self, t):
        for f in self.frags:
            if f['t0'] <= t < f['t1']:
                return f
        return None

    def subject_start(self, f):
        """output time when the subject starts talking in this fragment"""
        s = [a['t0'] for a in f['audio'] if a.get('speaker', 'S') == 'S']
        return min(s) if s else f['t0']

    def check(self):
        errs = []
        prev = -1
        for f in self.frags:
            k = f.get('key', '?')
            for need in ('key', 't0', 't1', 'cell', 'code_file', 'src', 'pieces', 'audio', 'lock', 'label', 'p'):
                if need not in f:
                    errs.append(f'{k}: missing "{need}"')
            if f.get('t0', 0) < prev:
                errs.append(f'{k}: starts before the previous fragment ends')
            prev = f.get('t1', 0)
            if f.get('label') not in ('LIE', 'TRUTH'):
                errs.append(f'{k}: label must be LIE or TRUTH')
            if f.get('label') == 'LIE' and f.get('p', 0) < 50:
                errs.append(f'{k}: a LIE needs p >= 50')
            if f.get('label') == 'TRUTH' and f.get('p', 100) >= 50:
                errs.append(f'{k}: a TRUTH needs p < 50 (p is the lie probability)')
            if not (f.get('t0', 0) <= f.get('lock', -1) <= f.get('t1', 0)):
                errs.append(f'{k}: lock must sit inside the fragment')
            for pc in f.get('pieces', []):
                if not (f['t0'] - 1e-6 <= pc['t0'] < pc['t1'] <= f['t1'] + 1e-6):
                    errs.append(f'{k}: a video piece leaves the fragment window')
            for a in f.get('audio', []):
                if not (f['t0'] - 1e-6 <= a['t0'] < a['t1'] <= f['t1'] + 1e-6):
                    errs.append(f'{k}: an audio piece leaves the fragment window')
        if self.frags and self.summary_t0 < self.frags[-1]['t1']:
            errs.append('summary.t0 must come after the last fragment')
        if errs:
            raise SystemExit('project.json problems:\n  ' + '\n  '.join(errs))


def load(argv=None):
    argv = sys.argv if argv is None else argv
    if len(argv) < 2:
        raise SystemExit(f'usage: python {os.path.basename(argv[0])} <project folder> [options]')
    return Project(argv[1])
