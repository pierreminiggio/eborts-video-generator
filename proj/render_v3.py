"""Version 3: v2 shots + (1) real transitions between the race sections (sweep, iris, cloud dissolve,
wormhole warp, flare, whip pan) and (2) obstacles the racers dodge / gates they fly through, so they weave around the screen.
Outside the race (bars < 60 and >= 162) render.py (v1) is used."""
import sys, subprocess, time
from core import *
import scenes as sc
from scenes import HX, HY
from things import RIVAL_COL, ROCKS, ROCKS_BLUE
import render as r1
import render_v2 as v2

v2.PATTERN = ['hero_wide', 'wide_all', 'leader', 'hero_wide', 'duel', 'wide_all', 'hero_close', 'wide_all']
sc.GATES_OFF[0] = True
SECTS = v2.SECT

# ------------------------------------------------------------------ obstacles
OBS = []
def add(sec, t, y, R, kind, v, mode='avoid', pull=0.9, draw=True, k=0):
    OBS.append(dict(sec=sec, t=t, y=y, R=R, kind=kind, v=v, mode=mode, pull=pull, draw=draw, k=k))
_Y1 = [250, 520, 330, 470, 280, 500, 380, 230, 540, 300, 460, 340, 510, 260, 420, 360]
for i in range(16): add(0, T(61.4) + i * BAR, _Y1[i], 70 + (i * 13) % 30, 'boulder', 800, k=i)
for b in (81, 86, 91, 94.5): add(1, T(b), 400, 0, 'arch', 1150 * 0.95, 'attract', 0.7, draw=False)
for b in (79.2, 82.5, 84, 87.3, 89, 92.3): add(1, T(b), 650, 215, 'spire', 1100)
_Y3 = [330, 470, 380, 300, 440, 360, 320]
for i in range(7): add(2, T(97.5) + i * 2 * BAR, _Y3[i], 62, 'ice', 330, k=i)
_Y4 = [280, 500, 360, 450, 300, 520, 340, 480, 260, 430, 380]
for i in range(11): add(3, T(111.7) + i * BAR, _Y4[i], 55, 'orb', 1000, k=i)
_Y5 = [300, 480, 340, 460, 310, 490, 350, 450, 330, 470, 390]
for i in range(11): add(4, T(124.3) + i * BAR, _Y5[i], 0, 'gate', 1710, 'attract', 0.95, k=i)
_Y6 = [230, 500, 260, 470, 300, 520, 240, 480]
for i in range(8): add(5, T(137.3) + i * 1.5 * BAR, _Y6[i], 85, 'blob', 420, k=i)
_Y7 = [300, 470, 330, 480, 350, 450, 310, 490, 400]
for i in range(9): add(6, T(151.2) + i * BAR, _Y7[i], 0, 'slalom', 1350, 'attract', 0.9, k=i)

def dodge(yb, gap, t):
    tot = 0.0
    for o in OBS:
        tp = o['t'] - gap / o['v']; dt = t - tp; w = max(0.25, 280.0 / o['v'])
        if abs(dt) > 3 * w: continue
        b = math.exp(-(dt / w) ** 2)
        if o['mode'] == 'avoid':
            d = yb - o['y']; need = max(0.0, o['R'] + 95 - abs(d)); tot += (need if d >= 0 else -need) * b
        else:
            tot += (o['y'] + 0.5 * (yb - HY) - yb) * o['pull'] * b
    return float(np.clip(tot, -200, 200))
def _dy(yb, gap, tt, ph): return dodge(yb, gap, tt) + 24 * math.sin(tt * 0.8 + ph) + 10 * math.sin(tt * 1.9 + ph * 2)
def dyn(t, h, riv):
    h2 = dict(h); yb = h['y']
    h2['y'] = yb + _dy(yb, 0, t, 0.5)
    vy = (_dy(yb, 0, t + 0.05, 0.5) - _dy(yb, 0, t - 0.05, 0.5)) / 0.1
    h2['ang'] = h['ang'] + float(np.clip(vy * 0.0009, -0.45, 0.45))
    out = []
    for r in riv:
        gap = r['x'] - HX; yb = r['y']; ph = {'krag': 0.0, 'jelly': 1.3, 'bug': 2.6, 'zorp': 4.1}[r['n']] * 2.3
        r2 = dict(r); r2['y'] = yb + _dy(yb, gap, t, ph)
        vy = (_dy(yb, gap, t + 0.05, ph) - _dy(yb, gap, t - 0.05, ph)) / 0.1
        r2['ang'] = r['ang'] + float(np.clip(vy * 0.0009, -0.45, 0.45)); out.append(r2)
    return h2, out

CUR_SEC = [0]
def draw_obstacles(cv, t, layer):
    z = Z()
    for o in OBS:
        if o['sec'] != CUR_SEC[0] or not o['draw']: continue
        x = HX + (o['t'] - t) * o['v']
        if x < -300 or x > W + 700: continue
        sx, sy = S(x, o['y'])
        if sx < -320 or sx > W + 320: continue
        k = o['kind']; R = o['R'] * z
        if k in ('boulder', 'ice') and layer == 'back':
            spr = (ROCKS if (k == 'boulder' and o['k'] % 2 == 0) else ROCKS_BLUE)[o['k'] % 10]
            blit(cv, spr, sx, sy, o['R'] / 52 * z, t * 0.6 + o['k'], 1.0)
            if k == 'ice':
                for j in range(5): line(cv, (sx + R * (1.1 + j * 0.5), sy + (j - 2) * 6 * z), (sx + R * (1.5 + j * 0.5), sy + (j - 2) * 6 * z), dim(CYAN, 0.5 - j * 0.09), 1)
        elif k in ('orb', 'blob') and layer == 'back':
            c1, c2 = (MAGENTA, rgb(255, 230, 120)) if k == 'orb' else (rgb(255, 130, 30), rgb(255, 240, 160))
            pu = 1 + 0.08 * math.sin(t * 9 + o['k'])
            circ(cv, sx, sy, R * 1.3 * pu, dim(c1, 0.22)); circ(cv, sx, sy, R * pu, dim(c1, 0.55)); circ(cv, sx, sy, R * 0.6 * pu, c2); circ(cv, sx, sy, R * 0.3, WHITE)
            for j in range(6):
                a = t * 2.3 + j * 1.047 + o['k']; pts = [(sx + math.cos(a) * R * 0.8, sy + math.sin(a) * R * 0.8)]
                for q in range(1, 5):
                    aa = a + math.sin(t * 17 + q * 2 + j) * 0.35; pts.append((sx + math.cos(aa) * R * (0.8 + q * 0.3), sy + math.sin(aa) * R * (0.8 + q * 0.3)))
                neon(cv, np.array(pts), c2, 1, False, core=0.2)
        elif k == 'spire' and layer == 'back':
            top = o['y'] - o['R']
            pts = np.array([S(x - 70, H + 40), S(x - 30, top + 50), S(x + 8, top), S(x + 55, top + 70), S(x + 80, H + 40)])
            neon(cv, pts, TEAL, 3, True, rgb(6, 34, 44), 0.35)
            line(cv, S(x - 10, top + 30), S(x + 5, H), mix(TEAL, WHITE, .5), 1)
        elif k == 'gate':
            col = v2_hue(100 + o['k'] * 17)
            sc.ring_gate(cv, sx, sy, 90 * z, 170 * z, col, 6, layer)
        elif k == 'slalom' and layer == 'back':
            col = CYAN if o['k'] % 2 == 0 else MAGENTA
            for (ya, yb_) in ((30, o['y'] - 125), (o['y'] + 125, H - 70)):
                a = S(x, ya); b = S(x, yb_)
                neon(cv, np.array([(a[0] - 9 * z, a[1]), (a[0] + 9 * z, a[1]), (b[0] + 9 * z, b[1]), (b[0] - 9 * z, b[1])]), col, 2, True, dim(col, 0.18), 0.4)
                add_glowdot(cv, b[0], b[1], 7 * z, col) if ya < o['y'] else add_glowdot(cv, a[0], a[1], 7 * z, col)
def v2_hue(h):
    c = cv2.cvtColor(np.uint8([[[int(h % 180), 255, 255]]]), cv2.COLOR_HSV2BGR)[0, 0]; return (int(c[0]), int(c[1]), int(c[2]))
_orig_draw_actors = sc.draw_actors
def _wrapped(cv, t, hero, riv, *a, **k):
    draw_obstacles(cv, t, 'back'); _orig_draw_actors(cv, t, hero, riv, *a, **k); draw_obstacles(cv, t, 'front')
sc.draw_actors = _wrapped

# ------------------------------------------------------------------ transitions
_xs = np.arange(W, dtype=np.float32); _ys = np.arange(H, dtype=np.float32)
_ST = sc.E4.neb[:, :W].max(axis=2).astype(np.float32); _ST /= _ST.max() + 1e-6
def _zoom(img, s, c):
    M = np.array([[s, 0, c[0] - c[0] * s], [0, s, c[1] - c[1] * s]], np.float64)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
def tr_sweep(A, B, u, t, c):
    e = sm(u); xe = lerp(W + 140, -140, e)
    edge = (xe + 70 * np.sin(_ys / 55 + t * 3) + 40 * np.sin(_ys / 23 - t * 2)).astype(np.float32)
    out = np.where((_xs[None, :] > edge[:, None])[..., None], B, A)
    pts = np.stack([edge[::10], _ys[::10]], 1)
    neon(out, pts, CYAN, 4, False); neon(out, pts + [34, 0], dim(MAGENTA, .8), 2, False, core=0.2)
    return out, 0.0, 0.4 * math.sin(math.pi * u)
def tr_iris(A, B, u, t, c):
    e = sm(u); r = lerp(0, 1500, e ** 1.3); cx, cy = c
    d2 = (_xs[None, :] - cx) ** 2 + (_ys[:, None] - cy) ** 2
    out = np.where((d2 < r * r)[..., None], B, A)
    circ(out, cx, cy, r, VIOLET, 7); circ(out, cx, cy, max(1, r - 9), CYAN, 3)
    return out, 0.0, 0.3 * math.sin(math.pi * u)
def tr_storm(A, B, u, t, c):
    e = sm(u); m = 0.6 * _ST + 0.4 * (_xs[None, :] / W)
    al = np.clip((e * 1.5 - (1 - m)) * 7, 0, 1)[..., None]
    out = A.astype(np.float32) * (1 - al) + B.astype(np.float32) * al
    return np.clip(out, 0, 255).astype(np.uint8), 0.35 * max(0.0, 1 - abs(u - 0.5) * 6), 0.2
def tr_warp(A, B, u, t, c):
    cc = (900, 330); e = sm(u)
    imA = _zoom(A, 1 + 3.2 * e ** 1.6, cc).astype(np.float32) * (1 - sm(u / 0.65))
    imB = _zoom(B, 0.3 + 0.7 * sm((u - 0.15) / 0.85), cc).astype(np.float32) * sm((u - 0.25) / 0.6)
    out = np.clip(imA + imB, 0, 255).astype(np.uint8); st = math.sin(math.pi * u)
    if st > 0.1:
        acc = out.astype(np.float32)
        for k in (1, 2, 3): acc += _zoom(out, 1 + 0.035 * k * st, cc).astype(np.float32)
        out = np.clip(acc / 4, 0, 255).astype(np.uint8)
    return out, 0.4 * math.exp(-((u - 0.5) * 5) ** 2), 0.5 * st
def tr_flare(A, B, u, t, c):
    e = sm(u); g = math.sin(math.pi * u) ** 1.5
    out = A.astype(np.float32) * (1 - e) + B.astype(np.float32) * e + g * np.array([90, 170, 255], np.float32) * 0.4
    return np.clip(out, 0, 255).astype(np.uint8), 0.15 * g, 1.2 * g
def tr_whip(A, B, u, t, c):
    e = sm(u); sh = int(e * W); strip = np.ascontiguousarray(np.concatenate([A, B], axis=1)[:, sh:sh + W])
    k = int(1 + 110 * math.sin(math.pi * u) ** 1.2) | 1
    if k > 2: strip = cv2.blur(strip, (k, 1))
    return strip, 0.0, 0.3 * math.sin(math.pi * u)
TRANS = [(T(78), tr_sweep), (T(96), tr_iris), (T(111), tr_storm), (T(123), tr_warp), (T(136), tr_flare), (T(150), tr_whip)]
HW = 0.5 * BAR

def _env(sec, t, hero, riv, off):
    cv = np.zeros((H, W, 3), np.uint8); CUR_SEC[0] = SECTS.index(sec); sc.DIST_OFF[0] = off
    sec[2](cv, t, hero, riv, kick(t)); sc.DIST_OFF[0] = 0.0
    return cv

def render_frame_v3(t):
    if t < T(60) or t >= T(162): return r1.render_frame(t)
    tr = None
    for tb, fn in TRANS:
        if tb - HW <= t < tb + HW: tr = (tb, fn); break
    sec, kind, t0, target = v2.shot_at(tr[0] - HW if tr else t)
    skind = sec[3]
    setcam(1.0); h0, r0 = sc.race_actors(t)
    z, fx, fy, off = v2.shot_params(kind, t, t0, h0, r0, target)
    if kind in ('hero_close', 'duel', 'leader'): z = min(z, 1.2); fy = fy + 25
    z *= 1 + 0.012 * kick(t, 5); rms = aud('rms', t, 2)
    sh = {'storm': 2 + 8 * sm((t - T(111)) / (T(123) - T(111))), 'worm': 5, 'final': 3}.get(skind, 0.8) * (0.5 + rms)
    setcam(z, fx, fy, math.sin(t * 61) * sh * 0.6, math.cos(t * 53) * sh * 0.6)
    hero, riv = sc.race_actors(t, quiet=(skind in ('calm', 'sun')))
    hero, riv = dyn(t, hero, riv)
    fl = 0.0; bloom = 0.9; chroma = 0.0
    if tr is None:
        cur = [s for s in SECTS if s[0] <= t < s[1]][0]
        cv = _env(cur, t, hero, riv, off)
        if cur[3] == 'worm': chroma = 2 + 3 * kick(t, 6)
    else:
        tb, fn = tr; A = [s for s in SECTS if abs(s[1] - tb) < 1e-6][0]; B = [s for s in SECTS if abs(s[0] - tb) < 1e-6][0]
        cA = _env(A, t, hero, riv, off); cB = _env(B, t, hero, riv, off)
        u = (t - (tb - HW)) / (2 * HW); hx, hy = S(hero['x'], hero['y'])
        cv, fl, bx = fn(cA, cB, u, t, (hx, hy)); bloom += bx
        if 'worm' in (A[3], B[3]): chroma = 2 + 3 * kick(t, 6)
    v2.draw_markers(cv, t, riv); v2.draw_hud(cv, t, riv)
    if T(122) <= t < T(123): fl = max(fl, 0.3 * sm((t - T(122)) / BAR))
    if t - T(60) < 0.5: fl = max(fl, math.exp(-(t - T(60)) * 7))
    if t - t0 < 0.25 and tr is None: fl = max(fl, 0.12 * math.exp(-(t - t0) * 16))
    return post(cv, bloom, t, fl, 1.0, chroma)

def render_range(t0, t1, out, crf=23):
    n0 = int(round(t0 * FPS)); n1 = int(round(t1 * FPS))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-vf', 'scale=1920:1080:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf), '-pix_fmt', 'yuv420p', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); ts = time.time()
    for n in range(n0, n1):
        p.stdin.write(render_frame_v3(n / FPS).tobytes())
        if (n - n0) % 100 == 0: print(f'{out} {n - n0}/{n1 - n0} {time.time() - ts:.0f}s', flush=True)
    p.stdin.close(); p.wait()
if __name__ == '__main__':
    if sys.argv[1] == 'sheet':
        times = [float(x) for x in sys.argv[3:]]
        ims = [cv2.resize(render_frame_v3(t), (640, 360), interpolation=cv2.INTER_AREA) for t in times]
        cols = 3; rows = (len(ims) + cols - 1) // cols
        s = np.zeros((360 * rows, 640 * cols, 3), np.uint8)
        for i, im in enumerate(ims): s[(i // cols) * 360:(i // cols + 1) * 360, (i % cols) * 640:(i % cols + 1) * 640] = im
        cv2.imwrite(sys.argv[2], s)
    else: render_range(float(sys.argv[1]), float(sys.argv[2]), sys.argv[3])
