# Step 2. Transcribe every source with word timestamps -> t<N>.txt (read it) + t<N>.json (used by the build).
#   python 02_transcribe.py <project> [model]        model: small.en (default), medium.en, small (non-English) ...
# Tries CUDA first and falls back to CPU (CPU int8 is slower but always works).
import json, os, sys
from config import load
from faster_whisper import WhisperModel

P = load()
name = sys.argv[2] if len(sys.argv) > 2 else 'small.en'


def model():
    try:
        m = WhisperModel(name, device='cuda', compute_type='float16')
        next(iter(m.transcribe(P.afile(P.videos[0]), word_timestamps=True)[0]), None)  # fails here if cuDNN/cuBLAS are missing
        return m
    except Exception as e:
        print('CUDA not usable, using CPU:', str(e)[:120])
        return WhisperModel(name, device='cpu', compute_type='int8', cpu_threads=max(1, (os.cpu_count() or 4) - 2))


m = model()
for n in P.videos:
    if os.path.exists(P.tfile(n)):
        print(f't{n}: already here')
        continue
    segs, _ = m.transcribe(P.afile(n), word_timestamps=True, vad_filter=False)
    out = []
    with open(P.path(f't{n}.txt'), 'w', encoding='utf-8') as f:
        for s in segs:
            f.write(f'[{s.start:7.2f}-{s.end:7.2f}] {s.text.strip()}\n')
            out.append({'s': s.start, 'e': s.end, 't': s.text.strip(), 'w': [(w.start, w.end, w.word) for w in s.words]})
    json.dump(out, open(P.tfile(n), 'w', encoding='utf-8'))
    print(f't{n}: {len(out)} lines', flush=True)
