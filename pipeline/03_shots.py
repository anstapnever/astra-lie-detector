# Step 3. Find the hard cuts inside every used video piece and save the first frame of each shot
# with a pixel grid, so you can read eye and mouth coordinates for project.json -> "shots".
#   python 03_shots.py <project>
# Writes shots/<video>_<src>.jpg (grid every 100 px, labelled) and shots/shots.json (suggested shot list).
import cv2, json, os, numpy as np
from config import load

P = load()
os.makedirs(P.path('shots'), exist_ok=True)

# merge pieces of the same video that touch, so one shot list covers them
spans = []
for f in P.frags:
    for pc in f['pieces']:
        if pc.get('freeze'):
            continue
        a = pc['src']
        b = pc['src'] + (pc['t1'] - pc['t0'])
        spans.append([pc['video'], a, b])
spans.sort()
merged = []
for v, a, b in spans:
    if merged and merged[-1][0] == v and a <= merged[-1][2] + 0.5:
        merged[-1][2] = max(merged[-1][2], b)
    else:
        merged.append([v, a, b])

out = []
for v, a, b in merged:
    cap = cv2.VideoCapture(P.vfile(v))
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0, a - 0.05) * 1000)
    prev = None
    starts = []
    t = a
    while t < b + 0.3:
        ok, fr = cap.read()
        if not ok:
            break
        t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
        s = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (64, 36)).astype(float)
        if prev is None or np.abs(s - prev).mean() > 18:
            starts.append(round(t, 2))
            g = fr.copy()
            h, w = g.shape[:2]
            for x in range(0, w, 100):
                cv2.line(g, (x, 0), (x, h), (0, 255, 255), 1)
                cv2.putText(g, str(x), (x + 2, 14), 0, .45, (0, 255, 255), 1)
            for y in range(0, h, 100):
                cv2.line(g, (0, y), (w, y), (0, 255, 255), 1)
                cv2.putText(g, str(y), (2, y + 14), 0, .45, (0, 255, 255), 1)
            cv2.imwrite(P.path('shots', f'{v}_{t:08.2f}.jpg'), g)
        prev = s
    for i, s0 in enumerate(starts):
        s1 = starts[i + 1] if i + 1 < len(starts) else round(t, 2)
        out.append({'video': v, 'src0': s0, 'src1': s1, 'eyeL': None, 'eyeR': None, 'mouth': None,
                    'image': f'shots/{v}_{s0:08.2f}.jpg'})
json.dump(out, open(P.path('shots', 'shots.json'), 'w'), indent=1)
print(f'{len(out)} shots. Open each image in shots/, read the pixel position of the subject\'s left eye, right eye')
print('(as seen on screen) and mouth centre, and copy the list into project.json -> "shots" with those values.')
