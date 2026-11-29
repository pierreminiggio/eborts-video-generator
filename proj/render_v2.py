"""Version 2 of the video: during the race (bar 60 -> 162) the camera cuts between several shots
(hero, leader, duel, tail, wide shot showing the gaps) + a gap radar HUD + off-screen markers.
Everything outside the race is rendered by render.py (v1) unchanged."""
import sys, subprocess, time
from core import *
import scenes as sc
from scenes import HX, HY
from things import RIVAL_COL
import render as r1

SECT = [(T(60), T(78), sc.env_e1, 'race1', 2), (T(78), T(96), sc.env_e2, 'race2', 2), (T(96), T(111), sc.env_e3, 'calm', 3),
        (T(111), T(123), sc.env_e4, 'storm', 2), (T(123), T(136), sc.env_e5, 'worm', 1), (T(136), T(150), sc.env_e6, 'sun', 3),
        (T(150), T(162), sc.env_e7, 'final', 2)]
PATTERN = ['hero_wide', 'leader', 'wide_all', 'hero_close', 'duel', 'wide_all', 'leader', 'hero_close']

def _crossings():
    out = []
    for n in sc.GAPS:
        prev = None
        for t in np.arange(T(60), T(162), 0.05):
            g = sc.kf(t, sc.GAPS[n])
            if prev is not None and prev > 0 >= g: out.append((t, n))
            prev = g
    return sorted(out)
CROSS = _crossings()

def shot_at(t):
    sec = None
    for s in SECT:
        if s[0] <= t < s[1]: sec = s; break
    si = SECT.index(sec)
    for ct, n in CROSS:
        f = math.floor(barn(ct))
        if T(f - 1) <= t < T(f + 1): return sec, 'duel', T(f - 1), n
        if T(f + 1) <= t < T(f + 2): return sec, 'hero_close', T(f + 1), None
    if t >= T(160): return sec, 'hero_wide', T(160), None
    a, b, fn, kind, bb = sec
    i = int((t - a) // (bb * BAR))
    return sec, PATTERN[(i + si * 3) % len(PATTERN)], a + i * bb * BAR, None

def shot_params(kind, t, t0, hero, riv, target):
    hx, hy = hero['x'], hero['y']; off = 0.0
    lead = max(riv, key=lambda r: r['x']) if riv else None
    if kind == 'leader' and not (lead and lead['x'] > hx + 80): kind = 'hero_close'
    if kind == 'duel':
        cand = [r for r in riv if (target is None or r['n'] == target) and abs(r['x'] - hx) < 520]
        if target is None: cand.sort(key=lambda r: abs(r['x'] - hx))
        if not cand: kind = 'hero_close'
    if kind == 'hero_wide': z, fx, fy = 1.0, W / 2, H / 2 + 10
    elif kind == 'hero_close': z, fx, fy = 1.4, hx + 60, hy - 70
    elif kind == 'leader':
        z, fx, fy = 1.3, lead['x'] - 110, lead['y'] - 10; off = (lead['x'] - hx) * 0.8
    elif kind == 'duel':
        r = cand[0]; dx = abs(hx - r['x']); z = float(np.clip(1000 / (dx + 450), 1.05, 1.6))
        fx, fy = (hx + r['x']) / 2, (hy + r['y']) / 2
    else:  # wide_all : fit hero + everybody ahead (shows the gaps)
        pts = [hero] + [r for r in riv if r['x'] > hx - 600]
        xs = [p['x'] for p in pts]; span = max(xs) - min(xs)
        z = float(np.clip(1050 / (span + 350), 0.55, 1.0)); fx, fy = (max(xs) + min(xs)) / 2, HY - 10
    z *= 1 + 0.06 * sm((t - t0) / (3 * BAR))
    return z, fx, fy, off

def draw_hud(cv, t, riv):
    a = sm((t - T(60)) / 1.0) * (1 - sm((t - T(160)) / BAR))
    if a < 0.02: return
    y = H - 42; x0, x1 = 120, W - 120; hx_ = 470; K = 0.62
    ov = np.zeros_like(cv); cv2.rectangle(ov, (x0 - 40, y - 26), (x1 + 40, y + 26), (30, 18, 12), -1)
    cv[:] = cv2.addWeighted(cv, 1, ov, 0.55 * a, 0)
    line(cv, (x0, y), (x1, y), dim((170, 180, 220), 0.55 * a), 2)
    for g in range(-1600, 1001, 200):
        x = hx_ + g * K
        if x0 <= x <= x1: line(cv, (x, y - 6), (x, y + 6), dim((170, 180, 220), 0.45 * a), 1)
    for r in riv:
        g = sc.kf(t, sc.GAPS[r['n']]); x = hx_ + g * K
        xc = float(np.clip(x, x0, x1))
        add_glowdot(cv, xc, y, 9, dim(RIVAL_COL[r['n']], a * (1.0 if x == xc else 0.55)))
    ph = beatph(t)
    circ(cv, hx_, y, 12 + ph * 12, dim(CYAN, a * (1 - ph)), 2); add_glowdot(cv, hx_, y, 12, dim(CYAN, a))

def draw_markers(cv, t, riv):
    for r in riv:
        sx, sy = S(r['x'], r['y'])
        if -40 < sx < W + 40: continue
        right = sx > W; px = W - 30 if right else 30; py = float(np.clip(sy, 50, H - 110))
        pulse = 1 + 0.25 * kick(t, 5); d = 1 if right else -1
        neon(cv, np.array([(px - d * 14 * pulse, py - 12 * pulse), (px + d * 6, py), (px - d * 14 * pulse, py + 12 * pulse)]), RIVAL_COL[r['n']], 2, True, None, 0.3)

def render_frame_v2(t):
    if t < T(60) or t >= T(162): return r1.render_frame(t)
    sec, kind, t0, target = shot_at(t)
    a, b, fn, skind, bb = sec
    setcam(1.0)
    h0, r0 = sc.race_actors(t)
    z, fx, fy, off = shot_params(kind, t, t0, h0, r0, target)
    z *= 1 + 0.012 * kick(t, 5); rms = aud('rms', t, 2)
    sh = {'storm': 2 + 8 * sm((t - T(111)) / (T(123) - T(111))), 'worm': 5, 'final': 3}.get(skind, 0.8) * (0.5 + rms)
    setcam(z, fx, fy, math.sin(t * 61) * sh * 0.6, math.cos(t * 53) * sh * 0.6)
    hero, riv = sc.race_actors(t, quiet=(skind in ('calm', 'sun')))
    cv = np.zeros((H, W, 3), np.uint8); chroma = 0.0
    sc.DIST_OFF[0] = off
    fn(cv, t, hero, riv, kick(t))
    if skind == 'worm' and t > T(134):
        c2 = np.zeros_like(cv); sc.env_e6(c2, t, hero, riv, 0)
        al = sm((t - T(134)) / (T(136) - T(134))); cv = cv2.addWeighted(cv, 1 - al, c2, al, 0)
    if skind == 'worm': chroma = 2 + 3 * kick(t, 6)
    sc.DIST_OFF[0] = 0.0
    draw_markers(cv, t, riv); draw_hud(cv, t, riv)
    fl = max(r1.flash_at(t), 0.22 * math.exp(-(t - t0) * 16) if t - t0 < 0.3 else 0)
    return post(cv, 0.9, t, fl, 1.0, chroma)

def render_range(t0, t1, out, crf=23):
    n0 = int(round(t0 * FPS)); n1 = int(round(t1 * FPS))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-vf', 'scale=1920:1080:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf), '-pix_fmt', 'yuv420p', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); ts = time.time()
    for n in range(n0, n1):
        p.stdin.write(render_frame_v2(n / FPS).tobytes())
        if (n - n0) % 100 == 0: print(f'{out} {n - n0}/{n1 - n0} {time.time() - ts:.0f}s', flush=True)
    p.stdin.close(); p.wait()
if __name__ == '__main__':
    if sys.argv[1] == 'sheet':
        times = [float(x) for x in sys.argv[3:]]
        ims = [cv2.resize(render_frame_v2(t), (640, 360), interpolation=cv2.INTER_AREA) for t in times]
        cols = 3; rows = (len(ims) + cols - 1) // cols
        s = np.zeros((360 * rows, 640 * cols, 3), np.uint8)
        for i, im in enumerate(ims): s[(i // cols) * 360:(i // cols + 1) * 360, (i % cols) * 640:(i % cols + 1) * 640] = im
        cv2.imwrite(sys.argv[2], s)
    else: render_range(float(sys.argv[1]), float(sys.argv[2]), sys.argv[3])
