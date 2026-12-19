# Step 4. Place the 68-point template on every shot from its three keys and follow it with optical flow.
#   python 04_track.py <project>
# Writes tracks.json (points per source frame) and track_check.jpg (start / middle / end of every shot).
# Open track_check.jpg: the green points must sit on the eyes, brows, nose, lips and jaw in all three columns.
# If a shot drifts, fix its keys in project.json or split it into two shots and run again.
import cv2, json, numpy as np
from config import load
from facemodel import face68, KEYS

P = load()
T = face68()
W = np.full(len(T), 0.2, np.float32)
W[:17] = 0.08     # jaw follows the rigid head more than the flow
W[48:] = 0.4      # lips follow the flow more, so the mouth moves
out = {}
check = []
missing = [i for i, s in enumerate(P.shots) if not (s.get('eyeL') and s.get('eyeR') and s.get('mouth'))]
if missing:
    raise SystemExit(f'shots {missing} have no eyeL / eyeR / mouth yet (see step 3)')
for si, s in enumerate(P.shots):
    v = s['video']
    A = cv2.getAffineTransform(KEYS, np.float32([s['eyeL'], s['eyeR'], s['mouth']]))
    base = cv2.transform(T[None], A)[0]
    cap = cv2.VideoCapture(P.vfile(v))
    fps = cap.get(5)
    f0, f1 = int(round(s['src0'] * fps)), int(round(s['src1'] * fps))
    cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
    prev = None
    pts = base.copy()
    for fi in range(f0, f1):
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        if prev is not None:
            raw, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts.reshape(-1, 1, 2), None, winSize=(31, 31), maxLevel=3)
            raw = raw.reshape(-1, 2)
            st = st.ravel() == 1
            if st.sum() >= 6:
                M, _ = cv2.estimateAffinePartial2D(base[st], raw[st], method=cv2.RANSAC, ransacReprojThreshold=4)
                if M is not None:   # rigid head motion from RANSAC, plus a little of each point's own flow
                    rigid = cv2.transform(base[None], M)[0]
                    mix = rigid.copy()
                    w = W[st][:, None]
                    mix[st] = (1 - w) * rigid[st] + w * raw[st]
                    pts = mix.astype(np.float32)
        prev = g
        out.setdefault(str(v), {})[str(fi)] = [[round(float(x), 1), round(float(y), 1)] for x, y in pts]
        if fi in (f0, (f0 + f1) // 2, f1 - 1):
            c = fr.copy()
            for x, y in pts:
                cv2.circle(c, (int(x), int(y)), 3, (0, 255, 0), -1)
            cv2.putText(c, f'shot {si}  v{v}  frame {fi}', (10, 30), 0, 1, (0, 255, 255), 2)
            check.append(cv2.resize(c, (480, 270)))
    print(f'shot {si}: v{v} {f1 - f0} frames', flush=True)
json.dump(out, open(P.path('tracks.json'), 'w'))
while len(check) % 3:
    check.append(np.zeros_like(check[0]))
cv2.imwrite(P.path('track_check.jpg'), np.vstack([np.hstack(check[i:i + 3]) for i in range(0, len(check), 3)]))
print('wrote tracks.json and track_check.jpg')
