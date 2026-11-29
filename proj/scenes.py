from core import *
from things import *

# ------------------------------------------------------------------ travel distance (integrated speed)
SPEED = [(0, 100), (T(36), 100), (T(40), 160), (T(51), 260), (T(57), 30), (T(60) - 0.2, 20), (T(60) + 0.4, 700),
         (T(63), 1000), (T(78), 1100), (T(96), 1150), (T(97.5), 330), (T(110), 300), (T(113), 520), (T(122), 1100), (T(123), 1900), (T(134), 1900),
         (T(136), 280), (T(149), 260), (T(152), 900), (T(162), 1500), (T(165), 600), (T(176), 300), (T(190), 100)]
_dist = np.zeros(NF + 1)
for _i in range(1, NF + 1):
    _t = _i / FPS
    _dist[_i] = _dist[_i - 1] + kf(_t, SPEED) / FPS * (0.85 + 0.3 * aud('rms', _t, 2))
DIST_OFF = [0.0]   # v2: scenery offset for cutaway shots
GATES_OFF = [False]   # v3: disable the built-in beat gates of the wormhole (v3 draws its own obstacles)
def DIST(t): return float(np.interp(t * FPS, np.arange(NF + 1), _dist)) + DIST_OFF[0]
def SPD(t): return kf(t, SPEED)

# ------------------------------------------------------------------ race model
HX, HY = 500, 392
LANES = {'krag': -190, 'jelly': -70, 'bug': 118, 'zorp': 170}
GAPS = {
    'krag': [(T(60), 0), (T(62), 120), (T(66), 330), (T(72), 480), (T(84), 540), (T(96), 600), (T(104), 640), (T(111), 650), (T(117), 470), (T(123), 300),
             (T(127), 140), (T(131), 110), (T(134), 110), (T(136), 140), (T(142), 130), (T(148), 120), (T(151), 100), (T(153), 60), (T(155), -40), (T(158), -200), (T(162), -420)],
    'bug': [(T(60), 0), (T(62), 90), (T(66), 240), (T(72), 330), (T(78), 300), (T(82), 140), (T(86), -30), (T(92), -300), (T(97), -900)],
    'jelly': [(T(60), 0), (T(62), 60), (T(66), 170), (T(72), 250), (T(78), 230), (T(90), 190), (T(97), 150), (T(101), 110), (T(105), 55), (T(108), -25),
              (T(112), -150), (T(116), -450), (T(119), -950)],
    'zorp': [(T(60), 0), (T(62), 40), (T(66), 110), (T(72), 100), (T(77), 30), (T(80), -60), (T(84), -250), (T(90), -700), (T(94), -1200)],
}
def rival_pos(name, t):
    g = kf(t, GAPS[name]) if t > GAPS[name][0][0] else 0
    return g
def rank_of_hero(t):
    return 1 + sum(1 for n in GAPS if kf(t, GAPS[n]) > 0)

def race_actors(t, cam_zoom=1.0, lane_k=1.0, hero_y=HY, quiet=False):
    """returns hero dict + list of rival dicts in world(=zoom-1 screen) coordinates"""
    k = kick(t, 4)
    bob = math.sin(t * 2.1) * 7 + math.sin(t * 3.7) * 3
    hang = -0.07 + 0.035 * math.sin(t * 1.7) - 0.03 * kick(t, 3) * (0 if quiet else 1)
    ac = aud('rms', t, 3)
    hero = dict(x=HX, y=hero_y + bob, ang=hang, boost=0.35 + 0.7 * ac)
    riv = []
    for n in GAPS:
        g = kf(t, GAPS[n])
        if g < -1100: continue
        far = max(0, g) / 1700.0
        s = lerp(1.0, 0.55, min(1, far))
        ly = LANES[n] * lane_k * (1 - 0.55 * min(1, far))
        ph = {'krag': 0.0, 'jelly': 1.3, 'bug': 2.6, 'zorp': 4.1}[n]
        wob = math.sin(t * 1.6 + ph) * 12 + math.sin(t * 3.1 + ph * 2) * 5
        riv.append(dict(n=n, x=HX + g, y=hero_y + ly + wob + bob * 0.3, s=s, ang=-0.05 + 0.04 * math.sin(t * 1.3 + ph), boost=0.3 + 0.6 * ac))
    return hero, riv

def draw_actors(cv, t, hero, riv, hs=1.0, rs=1.0, under=None):
    items = [('r', r) for r in riv] + [('h', hero)]
    items.sort(key=lambda it: it[1]['y'])
    for kind, a in items:
        if kind == 'r':
            x, y = S(a['x'], a['y'])
            if -300 < x < W + 300:
                RIVALS[a['n']](cv, x, y, 1.05 * a['s'] * rs * Z(), t, a['ang'], a['boost'])
        else:
            x, y = S(a['x'], a['y'])
            draw_hero(cv, x, y, 0.85 * hs * Z(), t, a['ang'], a['boost'])

# ------------------------------------------------------------------ shared pieces
def speed_lines(cv, t, d, col, n=26, alpha=0.5, ylo=0, yhi=H, seed=3, lmin=60, lmax=260, spdmul=1.0):
    rs = np.random.RandomState(seed)
    ys = ylo + rs.rand(n) * (yhi - ylo); ls = lmin + rs.rand(n) * (lmax - lmin); sp = 0.6 + rs.rand(n) * 0.8; x0 = rs.rand(n) * (W + 600)
    for i in range(n):
        x = (x0[i] - d * sp[i] * spdmul) % (W + 600) - 300
        line(cv, (x, ys[i]), (x + ls[i], ys[i]), dim(col, alpha * (0.4 + 0.6 * sp[i] / 1.4)), 1)

def ring_gate(cv, cx, cy, rx, ry, col, th=4, part='both', ticks=0, tphase=0.0):
    """vertical-ish ring seen from the side: ellipse; part 'back' = left half (far), 'front' = right half (near)"""
    if part in ('both', 'back'):
        neon(cv, ellipse_pts(cx, cy, rx, ry, 90, 270, 36), dim(col, 0.55), th, False, core=0.2)
    if part in ('both', 'front'):
        neon(cv, ellipse_pts(cx, cy, rx, ry, -90, 90, 36), col, th, False)
    if ticks:
        for k in range(ticks):
            a = math.radians((k / ticks) * 360 + tphase)
            p0 = (cx + rx * math.cos(a), cy + ry * math.sin(a)); p1 = (cx + rx * 1.12 * math.cos(a), cy + ry * 1.12 * math.sin(a))
            front = math.cos(a) > 0
            if (part == 'front' and not front) or (part == 'back' and front): continue
            line(cv, p0, p1, col, 2)

# ------------------------------------------------------------------ ENVIRONMENTS
class Env:
    pass

# --- E1 asteroid belt
E1 = Env()
E1.grad = vgrad(rgb(6, 4, 26), rgb(34, 12, 52))
E1.neb = nebula(11, rgb(255, 120, 40), rgb(150, 60, 255), level=0.42, thr=0.5)
E1.neb2 = nebula(12, rgb(60, 120, 255), rgb(255, 80, 160), level=0.30, thr=0.5)
E1.stars = Stars(21, 320)
rs_ = np.random.RandomState(31)
E1.rocks = [dict(x=rs_.rand() * 3200, y=rs_.rand() * H, d=d, sc=sc, rot=rs_.rand() * 6.28, rv=(rs_.rand() - .5) * 1.4, k=rs_.randint(0, 14))
            for d, sc, n in ((0.22, 0.28, 16), (0.45, 0.5, 14), (1.0, 0.95, 9), (1.9, 1.9, 5)) for _ in range(n)]
E1.big = planet_sprite('e1p', rgb(255, 150, 40), rgb(190, 60, 30), rgb(255, 200, 100), 7, None, 4)
def env_e1(cv, t, hero, riv, k):
    d = DIST(t); spd = SPD(t)
    cv[:] = E1.grad
    cv[:] = cv2.add(cv, hscroll(E1.neb, d * 0.05))
    cv[:] = cv2.add(cv, hscroll(E1.neb2, d * 0.11))
    E1.stars.draw(cv, d * 0.25, t, streak=min(60, spd * 0.045))
    draw_planet(cv, E1.big, 1000 - (d * 0.02) % 40, 640, 210 + 14 * k, 0.95)
    fg = []
    for r in E1.rocks:
        x = (r['x'] - d * r['d'] * 0.8) % 3200 - 400
        if x > W + 300: continue
        sx, sy = S(x, r['y'] + math.sin(t * 0.6 + r['x']) * 8, r['d'] * 0.5)
        spr = ROCKS[r['k']] if r['d'] < 1.5 else ROCKS_BLUE[r['k'] % 10]
        if r['d'] >= 1.5:
            fg.append((sx, sy, r)); continue
        blit(cv, spr, sx, sy, r['sc'] * Z(r['d'] * 0.5), r['rot'] + t * r['rv'], 0.55 + 0.45 * min(1, r['d']))
    speed_lines(cv, t, d, rgb(255, 180, 90), 18, 0.35, seed=4)
    draw_actors(cv, t, hero, riv)
    for sx, sy, r in fg:
        blit(cv, ROCKS_BLUE[r['k'] % 10], sx, sy, r['sc'] * Z(0.9), r['rot'] + t * r['rv'] * 1.5, 0.9)

# --- E2 planet skim (teal)
E2 = Env()
E2.grad = vgrad(rgb(4, 14, 40), rgb(14, 90, 100))
E2.neb = nebula(41, rgb(40, 255, 180), rgb(80, 120, 255), level=0.35, thr=0.5)
E2.stars = Stars(42, 220)
E2.moon = planet_sprite('e2m', rgb(60, 255, 200), rgb(30, 160, 150), rgb(180, 255, 235), 4, None, 7)
E2.moon2 = planet_sprite('e2m2', rgb(255, 170, 60), rgb(200, 90, 40), rgb(255, 220, 140), 6, None, 8)
def ridge(d, base, amp, seed, par, n=130):
    xs = np.linspace(-20, W + 20, n)
    ph = d * par
    y = base - amp * (0.55 * np.sin((xs + ph) / 210 + seed) + 0.3 * np.sin((xs + ph) / 97 + seed * 2.1) + 0.15 * np.sin((xs + ph) / 41 + seed * 3.3))
    return xs, y
def env_e2(cv, t, hero, riv, k):
    d = DIST(t)
    cv[:] = E2.grad
    cv[:] = cv2.add(cv, hscroll(E2.neb, d * 0.04))
    E2.stars.draw(cv, d * 0.1, t, streak=0)
    draw_planet(cv, E2.moon, 330 - (d * 0.01) % 30, 190, 120, 1.0)
    draw_planet(cv, E2.moon2, 930, 110, 46, 1.0)
    layers = [(rgb(10, 50, 70), rgb(30, 200, 190), 470, 80, 1.0, 0.10), (rgb(8, 36, 56), rgb(40, 255, 200), 540, 70, 2.0, 0.22), (rgb(6, 24, 40), rgb(60, 255, 170), 620, 60, 3.0, 0.42)]
    for fill, edge, base, amp, sd, par in layers:
        xs, y = ridge(d, base, amp, sd, par)
        pts = np.vstack([np.stack([xs, y], 1), [(W + 20, H + 10), (-20, H + 10)]])
        pts = S(pts, d=0.3)
        fillp(cv, pts, fill)
        neon(cv, pts[:len(xs)], edge, 2, False, core=0.3)
    # crystal spires foreground
    rs = np.random.RandomState(8)
    for i in range(22):
        x0 = (rs.rand() * 2600 - d * 1.15) % 2600 - 300
        hgt = 40 + rs.rand() * 120; wd = 14 + rs.rand() * 22
        col = [TEAL, rgb(120, 255, 230), CYAN, rgb(160, 255, 120)][i % 4]
        base = 690
        pts = [(x0 - wd, base), (x0 - wd * 0.3, base - hgt), (x0 + wd * 0.2, base - hgt * 1.08), (x0 + wd, base)]
        neon(cv, S(np.array(pts)), col, 2, True, rgb(6, 30, 40), core=0.35)
        line(cv, S(x0, base - hgt * 0.2), S(x0 + wd * 0.1, base - hgt * 0.95), mix(col, WHITE, .5), 1)
    # rock arches
    for i, bar_ in enumerate((81, 86, 91, 94.5)):
        tg = T(bar_)
        ax = HX + (tg - t) * 1150 * 0.95
        if -300 < ax < W + 400:
            ring_gate(cv, ax, 400, 120, 250, rgb(255, 120, 220) if i % 2 else rgb(120, 255, 230), 5, 'back', 0, 0)
    speed_lines(cv, t, d, rgb(160, 255, 235), 16, 0.35, 330, 650, seed=6)
    draw_actors(cv, t, hero, riv)
    for i, bar_ in enumerate((81, 86, 91, 94.5)):
        tg = T(bar_)
        ax = HX + (tg - t) * 1150 * 0.95
        if -300 < ax < W + 400:
            ring_gate(cv, ax, 400, 120, 250, rgb(255, 120, 220) if i % 2 else rgb(120, 255, 230), 5, 'front', 0, 0)

# --- E3 gas-giant rings (calm)
E3 = Env()
E3.grad = vgrad(rgb(10, 6, 40), rgb(60, 24, 90))
E3.neb = nebula(51, rgb(255, 110, 200), rgb(90, 130, 255), level=0.40, thr=0.48)
E3.stars = Stars(52, 260)
E3.giant = planet_sprite('e3g', rgb(130, 100, 255), rgb(255, 120, 190), rgb(200, 190, 255), 9, rgb(230, 190, 255), 12, size=300)
_r3 = np.random.RandomState(53)
E3.dust = [(_r3.rand() * 2800, 380 + _r3.randn() * 90, 0.5 + _r3.rand() * 1.2, _r3.rand()) for _ in range(120)]
def env_e3(cv, t, hero, riv, k):
    d = DIST(t)
    cv[:] = E3.grad
    cv[:] = cv2.add(cv, hscroll(E3.neb, d * 0.07))
    E3.stars.draw(cv, d * 0.2, t, 0)
    gx = 760 - (d * 0.03) % 4000 * 0 - kf(t, [(T(96), 0), (T(111), -260)])
    draw_planet(cv, E3.giant, gx, 610, 400, 1.0, -0.22)
    for x0, y0, sz, ph in E3.dust:
        x = (x0 - d * (0.35 + sz * 0.35)) % 2800 - 300
        y = y0 + (x - 640) * -0.22 * 0.9 + math.sin(t + ph * 6) * 4
        circ(cv, x, y, sz * 1.5, mix(rgb(255, 190, 240), rgb(170, 200, 255), ph))
    draw_actors(cv, t, hero, riv)
    for x0, y0, sz, ph in E3.dust[:30]:
        x = (x0 * 1.3 - d * (1.4 + sz)) % 2800 - 300
        y = y0 + 190 + (x - 640) * -0.22
        circ(cv, x, y, sz * 2.6, rgb(255, 200, 245))

# --- E4 plasma storm
E4 = Env()
E4.grad = vgrad(rgb(10, 2, 24), rgb(40, 6, 52))
E4.neb = nebula(61, rgb(255, 40, 190), rgb(80, 60, 255), level=0.55, thr=0.42, gain=3.0)
E4.neb2 = nebula(62, rgb(255, 200, 60), rgb(255, 60, 120), level=0.35, thr=0.5)
E4.stars = Stars(63, 150)
def bolt(x, y, ang, L, seed, col, th=3):
    rs = np.random.RandomState(seed); pts = [(x, y)]; a = ang
    for i in range(14):
        a += rs.randn() * 0.45; x += math.cos(a) * L / 14; y += math.sin(a) * L / 14; pts.append((x, y))
    neon(_CV[0], pts, col, th, False)
_CV = [None]
def env_e4(cv, t, hero, riv, k):
    _CV[0] = cv
    d = DIST(t); prog = sm((t - T(111)) / (T(123) - T(111)))
    cv[:] = E4.grad
    cv[:] = cv2.add(cv, hscroll(E4.neb, d * 0.09))
    cv[:] = cv2.add(cv, hscroll(E4.neb2, d * 0.2))
    E4.stars.draw(cv, d * 0.3, t, streak=min(90, SPD(t) * 0.06))
    rate = lerp(0.9, 3.6, prog)           # bolts per beat
    bi = int((t - OFF) / BEAT * rate)
    for j in range(3):
        n = bi - j
        age = ((t - OFF) / BEAT * rate) - n
        if age < 0.5 and n % 1 == 0:
            rs = np.random.RandomState(n * 7 + 3)
            x = rs.rand() * W; fl = (1 - age * 2)
            bolt(x, -20, math.pi / 2 + rs.randn() * 0.3, 420 + rs.rand() * 300, n, mix(rgb(255, 120, 230), WHITE, fl), 3)
            if rs.rand() > .5: cv[:] = cv2.add(cv, (int(40 * fl), int(10 * fl), int(30 * fl), 0))
    speed_lines(cv, t, d, rgb(255, 120, 220), 40, 0.5, seed=9, lmin=80, lmax=380, spdmul=1.4)
    draw_actors(cv, t, hero, riv)
    for i in range(14):  # sparks diag
        x = (i * 211 - d * 1.9) % (W + 200) - 100; y = (i * 97 + t * 400) % (H + 100) - 50
        line(cv, (x, y), (x - 26, y - 10), rgb(255, 220, 120), 1)

# --- E5 wormhole
E5 = Env()
def hue(h):
    c = cv2.cvtColor(np.uint8([[[int(h % 180), 255, 255]]]), cv2.COLOR_HSV2BGR)[0, 0]
    return (int(c[0]), int(c[1]), int(c[2]))
def env_e5(cv, t, hero, riv, k):
    d = DIST(t)
    cv[:] = (14, 4, 20)
    vx, vy = 900, 330 + math.sin(t * 0.7) * 20
    n = 16
    ph = (d * 0.0016) % 1.0
    for i in range(n, -1, -1):
        u = (i + ph) / n  # 0 far .. 1 near
        sc = u ** 2.6
        rx = 40 + sc * 1500; ry = 30 + sc * 900
        cx = vx + (W / 2 - vx) * sc * 0.5
        col = hue(120 + (i * 9 + t * 40 + barn(t) * 20) % 180)
        pulse = 1 + 0.12 * kick(t, 6) * (1 - u)
        neon(cv, ellipse_pts(cx, vy * (1 - sc * .3) + H / 2 * sc * .3, rx * pulse, ry * pulse, 0, 360, 56), dim(col, 0.35 + 0.65 * u), 1 + int(u * 4), True, None, core=0.3)
    # radial streaks
    for i in range(46):
        a = (i / 46) * 6.283 + t * 0.15
        r0 = 80 + ((i * 53 + d * 0.9) % 700); r1 = r0 + 60 + (i % 5) * 40
        line(cv, (vx + math.cos(a) * r0 * 1.7, vy + math.sin(a) * r0), (vx + math.cos(a) * r1 * 1.7, vy + math.sin(a) * r1), hue(100 + i * 4), 1)
    # beat ring gates (racing through)
    gates = []
    for b in range(123, 136):
        tg = T(b) + BAR * 0.0
        ax = HX + (tg - t) * 1900 * 0.9
        if -300 < ax < W + 400: gates.append((ax, b))
    if GATES_OFF[0]: gates = []
    for ax, b in gates: ring_gate(cv, ax, 390, 130, 290, hue(100 + b * 17), 6, 'back')
    draw_actors(cv, t, hero, riv)
    for ax, b in gates: ring_gate(cv, ax, 390, 130, 290, hue(100 + b * 17), 6, 'front')
    speed_lines(cv, t, d, rgb(255, 255, 255), 24, 0.45, seed=12, lmin=120, lmax=480, spdmul=2.0)

# --- E6 sun duel
E6 = Env()
E6.grad = vgrad(rgb(8, 2, 10), rgb(70, 14, 14))
E6.neb = nebula(71, rgb(255, 90, 30), rgb(255, 190, 60), level=0.30, thr=0.5)
E6.stars = Stars(72, 140)
E6.sun = planet_sprite('e6s', rgb(255, 230, 120), rgb(255, 90, 20), rgb(255, 240, 160), 10, None, 21)
def env_e6(cv, t, hero, riv, k):
    d = DIST(t)
    cv[:] = E6.grad
    cv[:] = cv2.add(cv, hscroll(E6.neb, d * 0.08))
    E6.stars.draw(cv, d * 0.1, t, 0, 0.5)
    sx, sy = S(930, 800, 0.4); r = 420 * Z(0.4)
    # corona
    for q, a in ((1.35, 0.10), (1.2, 0.18), (1.1, 0.3)):
        ov = cv.copy(); cv2.circle(ov, (int(sx), int(sy)), int(r * q), (20, 90, 255), -1, cv2.LINE_AA); cv[:] = cv2.addWeighted(ov, a * 0.6, cv, 1 - a * 0.6, 0)
    draw_planet(cv, E6.sun, sx, sy, r, 1.0, t * 0.02)
    # prominences
    for i in range(7):
        ang = math.radians(-168 + i * 25 + 5 * math.sin(t * 0.4 + i))
        pulse = 0.5 + 0.5 * math.sin(t * 0.9 + i * 1.7)
        a0 = (sx + math.cos(ang) * r * 0.97, sy + math.sin(ang) * r * 0.97)
        a1 = (sx + math.cos(ang + 0.2) * r * 0.97, sy + math.sin(ang + 0.2) * r * 0.97)
        top = (sx + math.cos(ang + 0.1) * (r + 130 + 120 * pulse), sy + math.sin(ang + 0.1) * (r + 130 + 120 * pulse))
        pts = []
        for u in np.linspace(0, 1, 18):
            p = ((1 - u) ** 2 * np.array(a0) + 2 * u * (1 - u) * np.array(top) + u ** 2 * np.array(a1)); pts.append(p)
        neon(cv, np.array(pts), rgb(255, 150, 40), 3, False)
    # embers
    for i in range(40):
        x = (i * 173 + math.sin(t * .8 + i) * 30) % W; y = (H - ((t * (30 + i % 7 * 9) + i * 61) % (H + 40)))
        circ(cv, x, y, 1.3 + (i % 3) * .5, rgb(255, 170, 70))
    draw_actors(cv, t, hero, riv)

# --- E7 final straight + finish gate
E7 = Env()
E7.grad = vgrad(rgb(4, 8, 36), rgb(16, 40, 100))
E7.neb = nebula(81, rgb(60, 180, 255), rgb(255, 80, 200), level=0.36, thr=0.5)
E7.stars = Stars(82, 240)
FIN_T = T(162)
def finish_gate_pos(t, tf=FIN_T):
    if t <= tf: return HX + 40 + 1500 * ((tf - t) / (tf - T(150))) ** 1.25
    return HX + 40 - (t - tf) * 1900
def draw_finish(cv, t, part):
    gx = finish_gate_pos(t)
    if not (-300 < gx < W + 600): return
    pul = 1 + 0.04 * kick(t, 6)
    ring_gate(cv, gx, 380, 90 * pul, 330, GOLD, 7, part, 28, t * 40)
    if part == 'front' and t < FIN_T:  # tape
        line(cv, (gx, 60), (gx, 700), WHITE, 3)
        for j in range(18):
            y = 60 + j * 36
            if j % 2 == 0: cv2.rectangle(cv, (int(gx - 6), int(y)), (int(gx + 6), int(y + 36)), (20, 20, 20), -1)
    if part == 'back':
        for j in range(8):  # banners
            yy = 90 + j * 70; pp = [(gx - 90, yy), (gx - 150, yy + 14 + 5 * math.sin(t * 5 + j)), (gx - 90, yy + 28)]
            neon(cv, np.array(pp), hue(100 + j * 22), 2, True, None, core=0.2)
def env_e7(cv, t, hero, riv, k):
    d = DIST(t); prog = sm((t - T(150)) / (T(162) - T(150)))
    cv[:] = E7.grad
    cv[:] = cv2.add(cv, hscroll(E7.neb, d * 0.09))
    E7.stars.draw(cv, d * 0.3, t, streak=min(110, 20 + prog * 120))
    # track chevrons
    for lane_y, col in ((250, CYAN), (560, MAGENTA)):
        for i in range(16):
            x = (i * 190 - d * 1.2) % 3000 - 300
            if x > W + 100: continue
            pts = np.array([(x, lane_y - 18), (x + 26, lane_y), (x, lane_y + 18)])
            neon(cv, pts, dim(col, 0.5 + 0.3 * math.sin(t * 6 - i)), 3, False, core=0.2)
    speed_lines(cv, t, d, rgb(180, 220, 255), 34, 0.55, seed=14, lmin=100, lmax=420, spdmul=1.8)
    draw_finish(cv, t, 'back')
    draw_actors(cv, t, hero, riv)
    draw_finish(cv, t, 'front')

# =============================================================== P1 : galaxy dive
_last_raw = cv2.imread(os.path.join(HERE, '..', 'last.png'))   # v1-v3 only; v4 replaces sc._last with the galaxies still
_last = cv2.resize(_last_raw, (W, H), interpolation=cv2.INTER_AREA) if _last_raw is not None else np.zeros((H, W, 3), np.uint8)
GAL_C = (0.479 * 1326 / 1456 * W * 1.0 + 55 / 1456 * W * 0 + 0, 0)  # placeholder (overridden below)
GAL_X, GAL_Y = (55 + 0.479 * 1326) / 1456 * W, 0.507 * H
_g = np.random.RandomState(91); _n = 1700
_arm = _g.randint(0, 3, _n); _r = (_g.rand(_n) ** 0.7) * 430 + 8
_th = _arm * 2.094 + _r * 0.011 + _g.randn(_n) * 0.28
GX = _r * np.cos(_th); GY = _r * np.sin(_th) * 0.82
GCOL = np.array([mix(rgb(255, 235, 170), c, min(1, r / 300)) for r, c in zip(_r, [(rgb(255, 90, 170), rgb(255, 150, 50), rgb(80, 170, 255))[a] for a in _arm]) ], np.uint8)
GB = (0.5 + 0.5 * _g.rand(_n))
def draw_galaxy_stars(cv, zlog, rot, alpha, cx, cy):
    L = math.log(9.0)
    ov = np.zeros_like(cv)
    for k in range(3):
        u = ((zlog + k * L / 3) % L) / L
        s = math.exp(u * L)
        a = math.sin(math.pi * u) ** 1.2 * alpha
        c, sn = math.cos(rot * (0.4 + k * 0.3)), math.sin(rot * (0.4 + k * 0.3))
        x = cx + s * (GX * c - GY * sn) * 0.9; y = cy + s * (GX * sn + GY * c) * 0.9
        m = (x >= 2) & (x < W - 2) & (y >= 2) & (y < H - 2)
        xi = x[m].astype(int); yi = y[m].astype(int)
        col = np.clip(GCOL[m].astype(np.float32) * (GB[m] * a * 1.5)[:, None], 0, 255).astype(np.uint8)
        gb = GB[m]
        for xx, yy, cc, g_ in zip(xi, yi, col, gb):
            cv2.circle(ov, (int(xx), int(yy)), 1 + int(g_ * s * 0.45), (int(cc[0]), int(cc[1]), int(cc[2])), -1)
    cv[:] = cv2.add(cv, ov)
    g = np.zeros((H // 4, W // 4, 3), np.uint8); sc_ = min(math.exp(zlog), 2.6)
    for q, f in ((70, 0.45), (34, 0.75), (14, 1.0)):
        cv2.circle(g, (int(cx / 4), int(cy / 4)), max(1, int(q * sc_ / 4)), dim(rgb(255, 190, 120), f * alpha * 0.5), -1, cv2.LINE_AA)
    g = cv2.resize(cv2.GaussianBlur(g, (0, 0), 7), (W, H), interpolation=cv2.INTER_LINEAR)
    cv[:] = cv2.add(cv, g)
P1 = Env(); P1.neb = nebula(95, rgb(255, 120, 60), rgb(120, 80, 255), level=0.45, thr=0.46)
P1_T0 = 55.56
def env_p1(cv, t, k):
    u = (t - P1_T0) / (T(36) - P1_T0)
    zl = sm(u) * 7.2 + u * 0.8              # log-zoom
    zoom = math.exp(zl)
    if zoom < 3.2:   # image dive
        M = np.array([[zoom, 0, GAL_X - GAL_X * zoom], [0, zoom, GAL_Y - GAL_Y * zoom]], np.float64)
        img = cv2.warpAffine(_last, M, (W, H), flags=cv2.INTER_CUBIC)
        a = 1.0 if zoom < 1.8 else 1 - sm((zoom - 1.8) / 1.4)
        cv[:] = (img.astype(np.float32) * a).astype(np.uint8)
    else:
        cv[:] = 0
    # procedural galaxy (fades in), rotating
    pa = sm((zoom - 1.4) / 2.5)
    cv[:] = cv2.add(cv, (hscroll(P1.neb, 200 + zl * 260) * (0.95 * pa)).astype(np.uint8))
    if pa > 0.01:
        draw_galaxy_stars(cv, zl * 1.0 + 0.3, t * 0.12, pa, GAL_X + (W / 2 - GAL_X) * sm((zoom - 3) / 4) , GAL_Y + (H / 2 - GAL_Y) * sm((zoom - 3) / 4))
    # speed streaks radial once deep
    ra = sm((zoom - 6) / 400)
    sa = sm((u - 0.45) / 0.5)
    if sa > 0.02:
        rs = np.random.RandomState(5)
        for i in range(90):
            a = rs.rand() * 6.283; r0 = ((rs.rand() + t * (0.4 + 1.6 * sa)) % 1.0) ** 2.0 * 720
            c, s_ = math.cos(a), math.sin(a)
            line(cv, (W / 2 + c * r0 * 1.7, H / 2 + s_ * r0), (W / 2 + c * (r0 + 14 + r0 * 0.25 * sa) * 1.7, H / 2 + s_ * (r0 + 14 + r0 * 0.25 * sa)), mix(CYAN, WHITE, .5), 1)
    # little hero flying into the central galaxy
    hu = (t - P1_T0) / 3.2
    if 0 <= hu <= 1:
        e = sm(hu)
        hx = lerp(-60, GAL_X - 30, e); hy = lerp(690, GAL_Y + 10, e)
        sc = lerp(0.42, 0.03, e ** 0.8)
        draw_hero(cv, hx, hy, sc / HERO_LEN * 0.33, t, -0.5 * (1 - e) - 0.4, 0.5, alpha=1 - 0.6 * e)

# =============================================================== P2 : calm cruise, comets, stadium emerging
P2 = Env()
P2.grad = vgrad(rgb(6, 6, 30), rgb(30, 12, 70))
P2.neb = nebula(101, rgb(90, 130, 255), rgb(255, 100, 200), level=0.38, thr=0.47)
P2.neb2 = nebula(102, rgb(60, 220, 255), rgb(150, 90, 255), level=0.28, thr=0.5)
P2.stars = Stars(103, 300)
P2.pl = [planet_sprite('p2a', rgb(90, 160, 255), rgb(40, 60, 200), rgb(170, 220, 255), 6, rgb(190, 230, 255), 31, size=300),
         planet_sprite('p2b', rgb(255, 120, 190), rgb(190, 50, 140), rgb(255, 190, 230), 8, None, 32),
         planet_sprite('p2c', rgb(80, 240, 160), rgb(20, 130, 110), rgb(190, 255, 220), 5, None, 33),
         planet_sprite('p2d', rgb(255, 190, 80), rgb(210, 90, 40), rgb(255, 230, 160), 9, rgb(255, 210, 150), 34, size=300)]
# (bar_when_center_at_hero_x, planet idx, y, radius, depth)
P2_PL = [(38, 0, 250, 150, 0.30), (41.5, 1, 520, 90, 0.20), (45, 2, 200, 110, 0.35), (48, 3, 560, 130, 0.30)]
COMETS = [(T(40), 'krag', (-80, 120), (900, 360)), (T(42), 'jelly', (1360, 90), (900, 360)), (T(44), 'bug', (-80, 640), (900, 360)), (T(46), 'zorp', (1360, 660), (900, 360))]
def draw_stadium(cv, cx, cy, sc, t, alpha=1.0, glow=1.0):
    rx, ry = 520 * sc, 300 * sc
    cols = [CYAN, MAGENTA, GOLD]
    for i, (f, col) in enumerate(((1.0, CYAN), (0.86, MAGENTA), (0.72, GOLD))):
        neon(cv, ellipse_pts(cx, cy, rx * f, ry * f, 0, 360, 72), dim(col, alpha), max(1, int(3 * sc * 1.2)), True, None, core=0.3)
    rs = np.random.RandomState(7)
    for i in range(160):  # crowd lights
        a = rs.rand() * 6.283; f = 0.74 + rs.rand() * 0.24
        tw = 0.5 + 0.5 * math.sin(t * (2 + rs.rand() * 4) + rs.rand() * 6)
        circ(cv, cx + rx * f * math.cos(a), cy + ry * f * math.sin(a), max(0.8, 2.2 * sc), dim(hue(rs.randint(0, 180)), alpha * (0.4 + 0.6 * tw)))
    for i in range(36):
        a = i / 36 * 6.283; line(cv, (cx + rx * 0.7 * math.cos(a), cy + ry * 0.7 * math.sin(a)), (cx + rx * math.cos(a), cy + ry * math.sin(a)), dim(CYAN, alpha * 0.35), 1)
    for sgn in (-1, 1):  # towers
        tx = cx + sgn * rx * 1.04
        neon(cv, np.array([(tx - 14 * sc, cy + ry * 0.9), (tx, cy - ry * 1.15), (tx + 14 * sc, cy + ry * 0.9)]), dim(MAGENTA, alpha), max(1, int(3 * sc)), True, None, core=0.3)
        add_glowdot(cv, tx, cy - ry * 1.15, 8 * sc * (1 + .5 * kick(t, 5)), dim(GOLD, alpha))
def env_p2(cv, t, hero, k):
    d = DIST(t)
    cv[:] = P2.grad
    cv[:] = cv2.add(cv, hscroll(P2.neb, d * 0.06))
    cv[:] = cv2.add(cv, hscroll(P2.neb2, d * 0.13))
    P2.stars.draw(cv, d * 0.35, t, streak=0)
    sa = kf(t, [(T(43), 0), (T(51), 1)])
    # stadium emerging at the right
    if t > T(42):
        sc = kf(t, [(T(42), 0.05), (T(48), 0.22), (T(51), 0.55)]); cxs = kf(t, [(T(42), 1050), (T(51), 900)])
        draw_stadium(cv, cxs, 340, sc, t, kf(t, [(T(42), 0.0), (T(45), 0.8)]))
    for bar_, i, y, r, dd in P2_PL:
        tg = T(bar_); x = HX + (tg - t) * 150 * (dd * 3.0) * 1.0
        if -r * 2.3 < x < W + r * 2.3: draw_planet(cv, P2.pl[i], x, y, r, 1.0, -0.2 if i in (0, 3) else 0.0)
    for tc, n, p0, p1 in COMETS:
        u = (t - tc) / 2.6
        if 0 <= u <= 1:
            e = sm(u); x = lerp(p0[0], p1[0], e); y = lerp(p0[1], p1[1], e)
            col = RIVAL_COL[n]; ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
            for j in range(1, 18):
                ee = sm(max(0, u - j * 0.012)); xx = lerp(p0[0], p1[0], ee); yy = lerp(p0[1], p1[1], ee)
                circ(cv, xx, yy, max(0.8, 5 - j * 0.28), dim(col, 1 - j / 19))
            add_glowdot(cv, x, y, 6 * (1 - 0.5 * e), col)
            if u > 0.9: 
                for q in range(12): 
                    a_ = q / 12 * 6.283; line(cv, (p1[0] + math.cos(a_) * 8, p1[1] + math.sin(a_) * 8), (p1[0] + math.cos(a_) * (14 + 40 * (u - 0.9) * 10), p1[1] + math.sin(a_) * (14 + 40 * (u - 0.9) * 10)), col, 1)
    # hero cruising
    bob = math.sin(t * 1.3) * 10
    hx = kf(t, [(T(36), 330), (T(51), 560)]); hy = 400 + bob
    draw_hero(cv, hx, hy, 0.85 * 1.15, t, -0.05 + 0.03 * math.sin(t * 0.9), 0.15 + 0.4 * aud('rms', t, 3))

# =============================================================== P3 : the grid
def spot(cv, x, y, col, a=0.35, wd=110):
    ov = np.zeros_like(cv)
    pts = np.array([(x - 22, -20), (x + 22, -20), (x + wd, y + 120), (x - wd, y + 120)])
    cv2.fillPoly(ov, [np.round(pts).astype(np.int32)], dim(col, 0.5), cv2.LINE_AA)
    cv[:] = cv2.add(cv, (ov * a).astype(np.uint8))
INTRO = [(52, 'zorp'), (53, 'bug'), (54, 'jelly'), (55, 'krag'), (56, 'hero')]
def env_p3(cv, t, hero, riv, k):
    d = DIST(t)
    cv[:] = P2.grad
    cv[:] = cv2.add(cv, hscroll(P2.neb, d * 0.06))
    P2.stars.draw(cv, d * 0.2, t, 0)
    draw_stadium(cv, 690, 330, 1.0 + 0.0 * k, t, 0.95)
    # grid pad
    gx = HX + 70
    neon(cv, np.array([(gx, 90), (gx, 700)]), WHITE, 3, False, core=0.1)
    for j in range(17): cv2.rectangle(cv, (int(gx - 5), 90 + j * 36), (int(gx + 5), 90 + j * 36 + 18), (20, 20, 20), -1)
    lights_on = [kf(t, [(T(58), 0), (T(58) + 0.01, 1)])]
    # countdown lights
    tb = t - T(59)
    n_on = 0 if tb < 0 else (1 if tb < BEAT else 2 if tb < 2 * BEAT else 3 if tb < 3 * BEAT else 3)
    go = t >= T(60)
    for i in range(3):
        x = gx + 100 + i * 70; y = 70
        on = i < n_on
        col = rgb(120, 255, 120) if go else (RED if on else rgb(70, 20, 20))
        if t > T(58):
            circ(cv, x, y, 24, rgb(30, 30, 40)); circ(cv, x, y, 18, col)
            if on or go: circ(cv, x, y, 9, mix(col, WHITE, .6))
    # racers on the grid
    items = [('r', r) for r in riv] + [('h', hero)]
    items.sort(key=lambda it: it[1]['y'])
    for kind, a in items:
        x, y = S(a['x'], a['y'])
        if kind == 'r': RIVALS[a['n']](cv, x, y, 1.05 * a['s'] * Z(), t, a['ang'], 0.1 + 0.9 * (go * 1.0))
        else: draw_hero(cv, x, y, 0.85 * Z(), t, a['ang'], 0.15 + 0.85 * go)
    # intros: spotlights
    for b, who in INTRO:
        if T(b) <= t < T(b + 1):
            if who == 'hero': a_ = hero; col = CYAN
            else: a_ = [r for r in riv if r['n'] == who][0]; col = RIVAL_COL[who]
            x, y = S(a_['x'], a_['y'])
            spot(cv, x, y, col, 0.55)
            ph = beatph(t); rr = 40 + ph * 120
            circ(cv, x, y, rr, dim(col, 1 - ph), 2)

# =============================================================== V1 : victory
V1 = Env()
V1.grad = vgrad(rgb(5, 8, 40), rgb(30, 18, 90))
V1.neb = nebula(111, rgb(255, 120, 200), rgb(80, 200, 255), level=0.38, thr=0.47)
V1.stars = Stars(112, 280)
def fireworks(cv, t, t0, t1):
    n0 = int((t0 - OFF) / BEAT)
    for n in range(int((t - 2.2 - OFF) / BEAT), int((t - OFF) / BEAT) + 1):
        tb = OFF + n * BEAT
        if tb < t0 or tb > t1 or n % 2: continue
        age = t - tb
        if not (0 <= age < 2.2): continue
        rs = np.random.RandomState(n * 13 + 5)
        ox = 140 + rs.rand() * 1000; oy = 90 + rs.rand() * 300
        col = hue(rs.randint(0, 180)); col2 = hue(rs.randint(0, 180))
        np_ = 48
        if age < 0.35:  # rising trail
            e = age / 0.35; circ(cv, ox, lerp(720, oy, e), 3, WHITE); continue
        a = age - 0.35
        for i in range(np_):
            ang = i / np_ * 6.283 + rs.rand() * 0.15; sp = 240 + rs.rand() * 220
            for tr in (0.0, 0.05, 0.1):
                aa = max(0, a - tr)
                px = ox + math.cos(ang) * sp * (1 - math.exp(-aa * 2.2)) / 2.2 * 1.6
                py = oy + math.sin(ang) * sp * (1 - math.exp(-aa * 2.2)) / 2.2 * 1.6 + 60 * aa * aa
                fade = max(0, 1 - a / 1.7)
                circ(cv, px, py, 3.6 - tr * 12, dim(col if i % 2 else col2, fade * (1 - tr * 5)))
def crown(cv, x, y, s, ang, t):
    pts = np.array([(-34, 0), (-38, -40), (-18, -18), (0, -52), (18, -18), (38, -40), (34, 0)])
    neon(cv, xf(pts, x, y, s, ang), GOLD, 3, True, rgb(70, 50, 8), core=0.5)
    for px_, py_ in ((-38, -40), (0, -52), (38, -40)):
        q = xf(np.array([(px_, py_)]), x, y, s, ang)[0]; add_glowdot(cv, q[0], q[1], 4 * s, rgb(255, 245, 160))
RIVAL_PARK = {'krag': (-330, -150, 4.0), 'jelly': (-215, -215, 5.5), 'bug': (-300, 120, 7.0), 'zorp': (-170, 175, 8.5)}
def env_v1(cv, t, k):
    tf = FIN_T; d = DIST(t)
    cv[:] = V1.grad
    cv[:] = cv2.add(cv, hscroll(V1.neb, d * 0.08))
    V1.stars.draw(cv, d * 0.2, t, streak=max(0, 60 * (1 - sm((t - tf) / 3))))
    # finish gate leaving
    draw_finish(cv, t, 'back')
    # aura rings pulsing around hero
    hx, hy = HX + 130, 380 + math.sin(t * 1.4) * 10
    roll = kf(t, [(tf + 0.3, 0), (tf + 2.2, 6.283)])
    for i in range(3):
        ph = (beatph(t) + i / 3) % 1
        circ(cv, hx, hy, 80 + ph * 220, dim(GOLD, (1 - ph) * 0.8), 2)
    fireworks(cv, t, tf - 0.5, T(176))
    # rivals arrive
    for n, (dx, dy, delay) in RIVAL_PARK.items():
        u = (t - (tf + delay - 2.2)) / 2.4
        if u <= 0: continue
        e = sm(min(1, u)); x = lerp(-260, HX + dx + 130, e); y = HY + dy + math.sin(t * 1.5 + delay) * 8
        RIVALS[n](cv, x, y, 0.82, t, -0.04, 0.5 * (1 - e) + 0.15)
    for i in range(46):   # confetti
        rs = np.random.RandomState(i + 40)
        x = (rs.rand() * W + math.sin(t * 1.2 + i) * 30); y = ((rs.rand() * H + (t - tf) * (70 + rs.rand() * 90)) % (H + 40)) - 20
        if t > tf:
            a_ = t * 3 + i; c = hue(rs.randint(0, 180)); line(cv, (x, y), (x + 7 * math.cos(a_), y + 7 * math.sin(a_)), c, 2)
    draw_hero(cv, hx, hy, 1.0 * (1 + 0.06 * kick(t, 5)), t, -0.07 + roll, 0.5)
    cx_, cy_ = hx + 4 * math.cos(-0.07 + roll) * 0 - 101 * HERO_LEN * 1.0 * math.cos(-0.07 + roll) + 422 * HERO_LEN * math.sin(-0.07 + roll), hy - 101 * HERO_LEN * math.sin(-0.07 + roll) - 505 * HERO_LEN * math.cos(-0.07 + roll)
    if t > tf + 0.2: crown(cv, cx_, cy_, 1.0 * (min(1, (t - tf - 0.2) / 0.4)) * 0.9, -0.07 + roll, t)
    # tape-break burst
    if tf - 0.05 <= t < tf + 1.0:
        a = (t - tf) / 1.0
        for i in range(44):
            ang = i / 44 * 6.283; r0 = a * 520
            line(cv, (finish_gate_pos(tf) + math.cos(ang) * r0 * 0.5, 380 + math.sin(ang) * r0), (finish_gate_pos(tf) + math.cos(ang) * (r0 + 40), 380 + math.sin(ang) * (r0 + 60)), dim(GOLD, 1 - a), 2)

# =============================================================== V2 : home
_garden = cv2.imread(os.path.join(HERE, '..', 'assets', '2_Jardin', '2.png'))
_garden = cv2.resize(_garden, (1408, 939), interpolation=cv2.INTER_CUBIC)
def env_v2(cv, t, k):
    a = sm((t - T(175)) / (T(179) - T(175)))
    z = lerp(1.0, 1.14, sm((t - T(176)) / (T(189.5) - T(176))))
    M = np.array([[z, 0, -(1408 - W) / 2 * z - (z - 1) * W / 2], [0, z, -(939 - H) * 0.85 * z - (z - 1) * H / 2 + 30]], np.float64)
    g = cv2.warpAffine(_garden, M, (W, H), flags=cv2.INTER_LINEAR)
    space = V1.grad.copy(); V1.stars.draw(space, DIST(t) * 0.2, t, 0)
    cv[:] = cv2.addWeighted(space, 1 - a, g, a, 0)
    # twinkles
    for i in range(30):
        rs = np.random.RandomState(i + 200); x = rs.rand() * W; y = rs.rand() * 340
        tw = 0.5 + 0.5 * math.sin(t * (1 + rs.rand() * 2) + i)
        if t > T(176): circ(cv, x, y, 1.2, dim(rgb(255, 240, 200), tw * a))
    # hero descends & lands
    u = sm((t - T(176)) / (T(184) - T(176)))
    hx = lerp(HX + 200, 400, u); hy = lerp(120, 590 + 6 * math.sin(t * 2), u)
    sc = lerp(1.0, 0.75, u)
    ang = lerp(0.35, -0.03, u)
    if t < T(178.5):   # still in space: fade crown & friends away
        pass
    draw_hero(cv, hx, hy, sc, t, ang, 0.65 * (1 - u) + 0.05, alpha=1.0)
    for i in range(14):   # fireflies near the house
        rs = np.random.RandomState(i + 300); x = 200 + rs.rand() * 900 + math.sin(t * .7 + i) * 24; y = 330 + rs.rand() * 260 + math.cos(t * .9 + i) * 14
        circ(cv, x, y, 1.6, dim(rgb(255, 230, 120), a * (0.4 + 0.6 * math.sin(t * 2 + i) ** 2)))
