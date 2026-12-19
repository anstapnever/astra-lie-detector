// four live panels under the notebook: spectrogram, polygraph, 3D face mesh, per-word lie score
(function () {
const SPEC = {};
for (const k of window.LIVE.keys) { const im = new Image(); im.src = `spec_${k}.png`; SPEC[k] = im; document.body.appendChild(Object.assign(im, {style: 'display:none'})); }
const PW = 422, PH = 232, L = 44, R = PW - 10, T = 26, B = PH - 30;
function frame(g, title) {
  g.clearRect(0, 0, PW, PH); g.fillStyle = '#fff'; g.fillRect(0, 0, PW, PH);
  g.font = '14px DV'; g.fillStyle = '#000'; g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.fillText(title, (L + R) / 2, 18);
}
function spine(g) { g.strokeStyle = '#000'; g.lineWidth = 1; g.strokeRect(L + .5, T + .5, R - L, B - T); }
function pAt(pp, tt) {
  if (!pp.length) return null; if (tt <= pp[0][0]) return pp[0][1];
  let lo = 0, hi = pp.length - 1; if (tt >= pp[hi][0]) return pp[hi][1];
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (pp[m][0] <= tt) lo = m; else hi = m; }
  const u = (tt - pp[lo][0]) / (pp[hi][0] - pp[lo][0] || 1); return pp[lo][1] + (pp[hi][1] - pp[lo][1]) * u;
}
function h1(x) { const s = Math.sin(x * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }
function vnoise(x) { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return (h1(i) * (1 - u) + h1(i + 1) * u) * 2 - 1; }

function spectrogram(g, S, D) {
  frame(g, 'spectrogram + f0 (Hz)');
  const W = 4, el = S.el, im = SPEC[S.key];
  g.fillStyle = '#000004'; g.fillRect(L, T, R - L, B - T);
  const c1 = el / D.hop, c0 = (el - W) / D.hop;
  const sx = Math.max(0, c0), sw = c1 - sx;
  if (im.complete && sw > 0) {
    const dx = L + (R - L) * (sx - c0) / (c1 - c0), dw = (R - L) * sw / (c1 - c0);
    g.imageSmoothingEnabled = true; g.drawImage(im, sx, 0, sw, im.height, dx, T, dw, B - T);
  }
  const Y = f => B - (B - T) * Math.log(f / D.fmin) / Math.log(D.fmax / D.fmin);
  const X = tt => R - (R - L) * (el - tt) / W;
  g.strokeStyle = '#fff'; g.lineWidth = 2.2; g.beginPath(); let pen = false, last = -9;
  for (const [tt, hz] of S.f0) { if (tt < el - W) continue; if (tt - last > .1) pen = false; const x = X(tt), y = Y(hz); if (!pen) { g.moveTo(x, y); pen = true } else g.lineTo(x, y); last = tt; }
  g.stroke();
  g.strokeStyle = 'rgba(0,255,255,.9)'; g.lineWidth = 1.5; g.setLineDash([4, 3]); g.beginPath(); const vn = (window.META && window.META.voice_norm || [165])[0]; g.moveTo(L, Y(vn)); g.lineTo(R, Y(vn)); g.stroke(); g.setLineDash([]);
  spine(g);
  g.font = '11px DV'; g.fillStyle = '#000'; g.textAlign = 'right'; g.textBaseline = 'middle';
  for (const [f, s] of [[100, '100'], [300, '300'], [1000, '1k'], [3000, '3k']]) { const y = Y(f); g.beginPath(); g.moveTo(L - 4, y); g.lineTo(L, y); g.stroke(); g.fillText(s, L - 6, y); }
  g.textAlign = 'center'; g.textBaseline = 'top';
  for (let k = Math.ceil(el - W); k <= el; k++) { if (k < 0) continue; const x = X(k); g.beginPath(); g.moveTo(x, B); g.lineTo(x, B + 4); g.stroke(); g.fillText(String(k), x, B + 6); }
  g.fillText('t (s)', (L + R) / 2, B + 17);
}

function polygraph(g, S, D) {
  frame(g, 'polygraph, 4 channels');
  const el = S.el, spd = 95;
  g.fillStyle = '#fffaf0'; g.fillRect(L, T, R - L, B - T);
  g.save(); g.beginPath(); g.rect(L, T, R - L, B - T); g.clip();
  g.strokeStyle = 'rgba(220,60,60,.18)'; g.lineWidth = 1;
  const off = (el * spd) % 12;
  for (let x = R - off; x > L; x -= 12) { g.beginPath(); g.moveTo(x, T); g.lineTo(x, B); g.stroke(); }
  for (let y = T; y < B; y += 12) { g.beginPath(); g.moveTo(L, y); g.lineTo(R, y); g.stroke(); }
  const lanes = 4, lh = (B - T) / lanes;
  const rmsAt = tt => { const i = Math.round(tt / D.hop); return (i >= 0 && i < D.rms.length) ? D.rms[i] : 0; };
  const ch = [
    tt => { const r = rmsAt(tt); return r * (0.85 * Math.sin(tt * 61) + 0.5 * vnoise(tt * 40)); },
    tt => { const p = pAt(S.pp, tt) ?? 30; const bpm = 70 + 60 * p / 100; const ph = (tt * bpm / 60) % 1; return Math.exp(-((ph - .1) ** 2) / .0009) * .95 - Math.exp(-((ph - .16) ** 2) / .0012) * .35 + .12 * Math.exp(-((ph - .45) ** 2) / .006); },
    tt => { const p = pAt(S.pp, tt) ?? 30; return -0.8 + 1.5 * p / 100 + .12 * vnoise(tt * 1.3); },
    tt => { const p = pAt(S.pp, tt) ?? 30; const a = .15 + .85 * p / 100; return a * (vnoise(tt * 22) * .6 + (h1(Math.floor(tt * 9)) > .82 ? (h1(Math.floor(tt * 9) + 7) - .5) * 1.6 : 0)); },
  ];
  const names = ['voice', 'pulse', 'skin', 'u-expr'];
  const pNow = S.p ?? 30, hot = pNow >= 50;
  for (let c = 0; c < lanes; c++) {
    const cy = T + lh * (c + .5);
    g.strokeStyle = c === 1 && hot ? '#d62728' : (c === 3 && hot ? '#d62728' : '#1f2f6f'); g.lineWidth = 1.5; g.beginPath();
    let ly = cy;
    for (let x = L; x <= R - 18; x += 1.5) { const tt = el - (R - 18 - x) / spd; const y = cy - ch[c](tt) * lh * .42; if (x === L) g.moveTo(x, y); else g.lineTo(x, y); ly = y; }
    g.stroke();
    g.strokeStyle = '#555'; g.lineWidth = 1; g.beginPath(); g.moveTo(R - 18, ly); g.lineTo(R - 2, cy - (cy - ly) * .3); g.stroke();
    g.fillStyle = '#111'; g.beginPath(); g.arc(R - 18, ly, 2.6, 0, 7); g.fill();
    g.font = '10px DV'; g.fillStyle = '#444'; g.textAlign = 'left'; g.textBaseline = 'top'; g.fillText(names[c], L + 4, T + lh * c + 3);
  }
  g.restore(); spine(g);
  g.font = '11px DV'; g.fillStyle = '#000'; g.textAlign = 'center'; g.textBaseline = 'top'; g.fillText('paper speed 25 mm/s', (L + R) / 2, B + 9);
}

function viridis(u) {
  const st = [[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]];
  u = Math.min(.999, Math.max(0, u)) * 4; const i = Math.floor(u), f = u - i, a = st[i], b = st[i + 1];
  return `rgb(${a[0] + (b[0] - a[0]) * f | 0},${a[1] + (b[1] - a[1]) * f | 0},${a[2] + (b[2] - a[2]) * f | 0})`;
}
function mesh(g, S, D) {
  frame(g, 'face mesh 3d (68 pts)');
  const el = S.el, lm = S.lm; if (!lm) { spine(g); return; }
  const az = 0.6 * Math.sin(S.t * 1.25), elv = 0.16 + 0.08 * Math.sin(S.t * .7);
  const cx = (L + R) / 2, cy = (T + B) / 2 - 6, sc = 150;
  const ca = Math.cos(az), sa = Math.sin(az), ce = Math.cos(elv), se = Math.sin(elv);
  const P = (x, y, z) => { const X1 = x * ca + z * sa, Z1 = -x * sa + z * ca; const Y1 = y * ce - Z1 * se, Z2 = y * se + Z1 * ce; return [cx + X1 * sc, cy + Y1 * sc, Z2]; };
  g.save(); g.beginPath(); g.rect(L, T, R - L, B - T); g.clip();
  // matplotlib-like 3d panes + floor grid
  g.strokeStyle = 'rgba(0,0,0,.12)'; g.lineWidth = 1;
  for (let k = -3; k <= 3; k++) {
    let a = P(k * .15, .56, -.45), b = P(k * .15, .56, .45); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
    a = P(-.45, .56, k * .15); b = P(.45, .56, k * .15); g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
  }
  const pts = lm.map((q, i) => P(q[0], q[1], -D.z[i] * 0.55));
  const scan = ((S.t * .9) % 1) * 1.0 - .5;
  g.lineWidth = .8;
  for (const [a, b] of D.edges) { const A = pts[a], Bp = pts[b]; g.strokeStyle = `rgba(31,119,180,${.25 + .25 * ((A[2] + Bp[2]) / 2 + .5)})`; g.beginPath(); g.moveTo(A[0], A[1]); g.lineTo(Bp[0], Bp[1]); g.stroke(); }
  const hot = (S.p ?? 0) >= 50;
  pts.forEach((q, i) => {
    const near = Math.abs(lm[i][1] - scan) < .07;
    g.fillStyle = near ? (hot ? '#d62728' : '#2ca02c') : viridis(.5 + q[2] * 1.2);
    g.beginPath(); g.arc(q[0], q[1], near ? 4 : 2.6, 0, 7); g.fill();
  });
  const sy = P(0, scan, 0)[1]; g.strokeStyle = hot ? 'rgba(214,39,40,.55)' : 'rgba(44,160,44,.55)'; g.lineWidth = 1; g.beginPath(); g.moveTo(L + 4, sy); g.lineTo(R - 4, sy); g.stroke();
  g.restore(); spine(g);
  g.font = '11px DV'; g.fillStyle = '#000'; g.textAlign = 'center'; g.textBaseline = 'top';
  g.fillText(`azim=${(az * 57.3).toFixed(0)}\u00b0  elev=${(elv * 57.3).toFixed(0)}\u00b0`, (L + R) / 2, B + 9);
}

function words(g, S, D) {
  frame(g, 'lie score per word (%)');
  const el = S.el, Y = v => B - (B - T) * v / 100;
  g.strokeStyle = 'rgba(176,176,176,.45)'; g.lineWidth = 1;
  for (const v of [25, 50, 75]) { g.beginPath(); g.moveTo(L, Y(v)); g.lineTo(R, Y(v)); g.stroke(); }
  g.strokeStyle = '#000'; g.setLineDash([2, 3]); g.beginPath(); g.moveTo(L, Y(50)); g.lineTo(R, Y(50)); g.stroke(); g.setLineDash([]);
  const said = D.words.filter(w => w.t <= el);
  const bw = 15, gap = 5, n = Math.floor((R - L - 8) / (bw + gap));
  const vis = said.slice(-n);
  g.save(); g.beginPath(); g.rect(L, T - 20, R - L, PH); g.clip();
  vis.forEach((w, i) => {
    const x = R - 6 - (vis.length - i) * (bw + gap) + gap;
    const age = el - w.t, u = Math.min(1, age / .22), e = 1 + 2.7 * Math.pow(u - 1, 3) + 1.7 * Math.pow(u - 1, 2);
    if (w.s === null) { g.fillStyle = '#bbb'; const h = 8 * e; g.fillRect(x, B - h, bw, h); }
    else {
      const v = w.s * e, c = w.s >= 50 ? `rgb(214,${Math.round(39 + (100 - w.s) * 2.4)},40)` : `rgb(${Math.round(44 + w.s * 3)},160,44)`;
      g.fillStyle = c; g.fillRect(x, Y(v), bw, B - Y(v));
      if (age < .5) { g.fillStyle = `rgba(255,255,255,${.7 * (1 - age / .5)})`; g.fillRect(x, Y(v), bw, B - Y(v)); }
    }
  });
  g.restore();
  spine(g);
  g.font = '11px DV'; g.fillStyle = '#000'; g.textAlign = 'right'; g.textBaseline = 'middle';
  for (const v of [0, 50, 100]) { g.beginPath(); g.moveTo(L - 4, Y(v)); g.lineTo(L, Y(v)); g.stroke(); g.fillText(String(v), L - 6, Y(v)); }
  const last = vis[vis.length - 1];
  g.textAlign = 'center'; g.textBaseline = 'top'; g.font = '12px DV';
  g.fillText(last ? `"${last.w}"${last.s === null ? '  (interviewer)' : '  ' + last.s.toFixed(0) + '%'}` : 'waiting for speech', (L + R) / 2, B + 9);
}
window.renderLive = function (S) {
  const D = Object.assign({z: window.LIVE.z, edges: window.LIVE.edges}, window.LIVE[S.key]);
  spectrogram(document.getElementById('p1').getContext('2d'), S, D);
  polygraph(document.getElementById('p2').getContext('2d'), S, D);
  mesh(document.getElementById('p3').getContext('2d'), S, D);
  words(document.getElementById('p4').getContext('2d'), S, D);
};
})();
