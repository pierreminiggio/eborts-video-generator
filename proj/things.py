from core import *

# ------------------------------------------------------------------ HERO
_hero_img = cv2.imread(os.path.join(HERE, 'hero.png'), cv2.IMREAD_UNCHANGED)
HERO_SPR = Sprite(_hero_img, anchor=(_hero_img.shape[1] * 0.50, _hero_img.shape[0] * 0.62))
HERO_NOZZLE = (_hero_img.shape[1] * 0.075 - HERO_SPR.anchor[0], _hero_img.shape[0] * 0.93 - HERO_SPR.anchor[1])  # relative to anchor (src px)
HERO_LEN = 0.33   # base on-screen scale at zoom 1 (sprite px -> screen px)

def flame(cv, x, y, L, wd, t, seed=0, cols=None, ang=0.0, dirx=-1):
    """exhaust pointing backwards (to -x) from (x,y). L length, wd half-width"""
    cols = cols or (rgb(255, 80, 20), rgb(255, 170, 40), rgb(255, 245, 190))
    fl = 0.82 + 0.18 * math.sin(t * 47 + seed) + 0.1 * math.sin(t * 23 + seed * 2)
    for k, (c, f) in enumerate(zip(cols, (1.0, 0.68, 0.36))):
        l = L * fl * f; w = wd * f
        pts = np.array([[0, -w], [-l * 0.35, -w * 1.05], [-l, 0], [-l * 0.35, w * 1.05], [0, w]])
        p = xf(pts, x, y, 1.0, ang)
        if dirx > 0: p = xf(pts * [-1, 1], x, y, 1.0, ang)
        fillp(cv, p, c)
    for i in range(10):
        age = (t * 2.6 + i / 10 + seed * 0.13) % 1
        px = x - dirx * -1 * 0  # placeholder
        sx = x - age * L * 1.7 * (1 if dirx < 0 else -1) * -1 * -1
        sy = y + math.sin(i * 7.3 + seed) * age * wd * 2.2
        sx = x + (dirx) * age * L * 1.7
        circ(cv, sx, sy, max(0.6, (1 - age) * wd * 0.35), mix(cols[1], cols[0], age))

def draw_hero(cv, x, y, s, t, ang=0.0, boost=0.6, alpha=1.0, trail=True, flip=1):
    """x,y = screen position of the sprite anchor; s = overall scale multiplier"""
    sc = HERO_LEN * s
    c, sn = math.cos(ang), math.sin(ang)
    nx, ny = HERO_NOZZLE[0] * sc * flip, HERO_NOZZLE[1] * sc
    nzx, nzy = x + nx * c - ny * sn, y + nx * sn + ny * c
    flame(cv, nzx, nzy, (60 + 90 * boost) * s, 11 * s, t, 1.0, ang=ang, dirx=-flip)
    blit(cv, HERO_SPR, x, y, sc, ang, alpha, flip=flip)

# ------------------------------------------------------------------ RIVALS
def _R(pts, x, y, s, ang, fl=1): return xf(pts, x, y, s, ang, fl)

def draw_krag(cv, x, y, s, t, ang=0.0, boost=0.6, flip=1):
    col = RED; col2 = rgb(255, 150, 60)
    fill = rgb(40, 8, 14)
    hull = [(120, 8), (70, -6), (10, -14), (-60, -10), (-96, -18), (-102, 10), (-60, 20), (10, 24), (70, 22)]
    fin1 = [(-10, -14), (-72, -58), (-62, -12)]; fin2 = [(-6, 22), (-64, 54), (-52, 20)]
    flame(cv, x - 100 * s * flip, y + (-4) * s, (70 + 100 * boost) * s, 9 * s, t, 3, cols=(rgb(255, 40, 20), rgb(255, 130, 40), rgb(255, 230, 170)), ang=ang, dirx=-flip)
    flame(cv, x - 100 * s * flip, y + 8 * s, (55 + 80 * boost) * s, 7 * s, t, 4, cols=(rgb(255, 40, 20), rgb(255, 130, 40), rgb(255, 230, 170)), ang=ang, dirx=-flip)
    neon(cv, _R(fin1, x, y, s, ang, flip), col2, 2, True, fill)
    neon(cv, _R(fin2, x, y, s, ang, flip), col2, 2, True, fill)
    neon(cv, _R(hull, x, y, s, ang, flip), col, 3, True, fill)
    neon(cv, _R([(20, -4), (-50, -2), (-70, 6)], x, y, s, ang, flip), col2, 2, False)
    # pilot (horned)
    hx, hy = _R([(6, -34)], x, y, s, ang, flip)[0]
    neon(cv, _R(ellipse_pts(6, -32, 18, 17, 0, 360, 24), x, y, s, ang, flip), rgb(255, 120, 90), 2, True, rgb(60, 14, 20))
    neon(cv, _R([(-8, -44), (-18, -62), (-4, -56)], x, y, s, ang, flip), rgb(255, 200, 120), 2, False)
    neon(cv, _R([(20, -44), (30, -62), (14, -54)], x, y, s, ang, flip), rgb(255, 200, 120), 2, False)
    neon(cv, _R([(10, -34), (22, -37)], x, y, s, ang, flip), rgb(255, 245, 160), 3, False, core=0.2)
    neon(cv, _R([(-6, -36), (4, -34)], x, y, s, ang, flip), rgb(255, 245, 160), 3, False, core=0.2)
    neon(cv, _R([(-16, -22), (-2, -12), (26, -14)], x, y, s, ang, flip), rgb(255, 120, 90), 2, False)

def draw_zorp(cv, x, y, s, t, ang=0.0, boost=0.6, flip=1):
    col = MAGENTA; fill = rgb(40, 8, 40)
    flame(cv, x - 74 * s * flip, y + 10 * s, (55 + 80 * boost) * s, 9 * s, t, 5, cols=(rgb(220, 40, 200), rgb(255, 110, 230), rgb(255, 235, 255)), ang=ang, dirx=-flip)
    # hover base
    neon(cv, _R(ellipse_pts(0, 14, 74, 20, 0, 360, 40), x, y, s, ang, flip), col, 3, True, fill)
    for lx in (-40, -14, 14, 40):
        a = 0.3 * math.sin(t * 9 + lx)
        neon(cv, _R([(lx, 28), (lx + 6 + 8 * a, 40)], x, y, s, ang, flip), rgb(255, 150, 240), 2, False)
    # claws
    for sgn in (-1, 1):
        cl = [(60, 6 + sgn * 4), (86, 6 + sgn * 14), (96, 6 + sgn * 6 + 4 * math.sin(t * 6))]
        neon(cv, _R(cl, x, y, s, ang, flip), rgb(255, 130, 230), 2, False)
    # dome
    dome = ellipse_pts(0, 6, 46, 46, 180, 360, 30)
    neon(cv, _R(np.vstack([dome, [(46, 6), (-46, 6)]]), x, y, s, ang, flip), rgb(255, 170, 245), 2, True, rgb(30, 10, 40))
    # alien head
    neon(cv, _R(ellipse_pts(2, -12, 15, 17, 0, 360, 24), x, y, s, ang, flip), rgb(255, 150, 240), 2, True, rgb(70, 14, 70))
    for ex, ey in ((-5, -16), (4, -18), (11, -12)):
        e = _R([(ex, ey)], x, y, s, ang, flip)[0]; circ(cv, e[0], e[1], 3.3 * s, rgb(255, 250, 150))
    for k, ax_ in enumerate((-6, 8)):
        w = 5 * math.sin(t * 7 + k * 2)
        neon(cv, _R([(ax_, -27), (ax_ + w, -42), (ax_ + 4 + w * 1.5, -50)], x, y, s, ang, flip), rgb(255, 200, 250), 2, False)
        e = _R([(ax_ + 4 + w * 1.5, -50)], x, y, s, ang, flip)[0]; add_glowdot(cv, e[0], e[1], 3.2 * s, rgb(255, 230, 120))

def draw_jelly(cv, x, y, s, t, ang=0.0, boost=0.6, flip=1):
    col = VIOLET; col2 = rgb(110, 210, 255)
    pulse = 0.5 + 0.5 * math.sin((t - OFF) / BEAT * math.pi * 2 - 1.2)
    bw = 58 * (1 - 0.10 * pulse); bh = 44 * (1 + 0.12 * pulse)
    # tentacles
    for k in range(6):
        ox = -40 + k * 16
        pts = []
        for j in range(14):
            u = j / 13
            px = ox - u * (95 + 12 * k) * (0.8 + 0.4 * pulse)
            py = 10 + 6 * math.sin(u * 7 - t * 7 + k * 1.3) * (0.3 + u) + u * 6
            pts.append((px, py))
        neon(cv, _R(pts, x, y, s, ang, flip), mix(col, col2, k / 5), 2, False, core=0.3)
        e = _R([pts[-1]], x, y, s, ang, flip)[0]; add_glowdot(cv, e[0], e[1], 2.6 * s, col2)
    bell = ellipse_pts(0, 8, bw, bh, 180, 360, 30)
    neon(cv, _R(np.vstack([bell, [(bw, 8), (-bw, 8)]])[:-0 or None], x, y, s, ang, flip), col, 3, True, rgb(28, 14, 60))
    for k in range(3):
        a = 200 + k * 50
        neon(cv, _R(ellipse_pts(0, 8, bw * (0.35 + 0.2 * k), bh * (0.9 - 0.05 * k), 190, 350, 14), x, y, s, ang, flip), rgb(180, 150, 255), 1, False, core=0.1)
    # rider
    neon(cv, _R(ellipse_pts(4, -8, 11, 11, 0, 360, 18), x, y, s, ang, flip), col2, 2, True, rgb(16, 30, 70))
    neon(cv, _R([(2, 3), (-6, 8), (6, 8)], x, y, s, ang, flip), col2, 2, False)
    e = _R([(9, -9), (1, -9)], x, y, s, ang, flip)
    for q in e: circ(cv, q[0], q[1], 2.0 * s, rgb(255, 250, 170))

def draw_bug(cv, x, y, s, t, ang=0.0, boost=0.6, flip=1):
    col = LIME; col2 = rgb(255, 240, 90); fill = rgb(14, 36, 10)
    fw = math.sin(t * 2 * math.pi * 9)
    # wings
    for k, (wx, wy, wl) in enumerate(((-14, -14, 70), (6, -14, 54))):
        a = -0.9 - 0.55 * fw * (1 if k == 0 else -1) * 0.8
        wp = ellipse_pts(wl / 2, 0, wl / 2, 9, 0, 360, 20, rot=a)
        neon(cv, _R(xf(wp, wx, wy, 1, 0), x, y, s, ang, flip), rgb(200, 255, 140), 1, True, None, core=0.2)
    # legs
    for k in range(6):
        lx = -30 + k * 12; sw = math.sin(t * 8 + k)
        neon(cv, _R([(lx, 16), (lx - 14 - 4 * sw, 30), (lx - 30, 38 + 6 * sw)], x, y, s, ang, flip), col, 2, False, core=0.2)
    # abdomen / thorax / head
    neon(cv, _R(ellipse_pts(-62, 6, 40, 20, 0, 360, 26), x, y, s, ang, flip), col, 3, True, fill)
    for k in range(3):
        bx = -80 + k * 14
        neon(cv, _R([(bx, -10), (bx + 3, 22)], x, y, s, ang, flip), col2, 1, False, core=0.1)
    neon(cv, _R(ellipse_pts(0, 2, 44, 24, 0, 360, 28), x, y, s, ang, flip), col, 3, True, fill)
    neon(cv, _R(ellipse_pts(52, -8, 17, 17, 0, 360, 22), x, y, s, ang, flip), col, 3, True, fill)
    e = _R([(58, -10)], x, y, s, ang, flip)[0]; add_glowdot(cv, e[0], e[1], 7 * s, rgb(255, 120, 60))
    for sg in (-1, 1):
        w = 4 * math.sin(t * 6 + sg)
        neon(cv, _R([(56, -22), (66 + w, -42), (80 + w, -46)], x, y, s, ang, flip), col2, 2, False, core=0.2)
    flame(cv, x - 98 * s * flip, y + 8 * s, (45 + 70 * boost) * s, 8 * s, t, 7, cols=(rgb(120, 255, 40), rgb(200, 255, 90), rgb(250, 255, 220)), ang=ang, dirx=-flip)

RIVALS = {'krag': draw_krag, 'zorp': draw_zorp, 'jelly': draw_jelly, 'bug': draw_bug}
RIVAL_COL = {'krag': RED, 'zorp': MAGENTA, 'jelly': VIOLET, 'bug': LIME}

# ------------------------------------------------------------------ PLANETS (cached sprites)
_planet_cache = {}
def planet_sprite(key, c1, c2, rim, bands=8, ring=None, seed=1, size=300):
    if key in _planet_cache: return _planet_cache[key]
    rs = np.random.RandomState(seed)
    pad = 1.0 if ring is None else 1.9
    w = int(size * pad); h = size if ring is None else int(size * 1.25)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2, h / 2; r = size / 2 * 0.98
    u = (xx - cx) / r; v = (yy - cy) / r
    rr = u * u + v * v
    inside = rr <= 1
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    L = np.array([-0.55, -0.55, 0.62]); L /= np.linalg.norm(L)
    diff = np.clip(u * L[0] + v * L[1] + z * L[2], 0, 1)
    nz = cv2.resize(rs.rand(6, 6).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    band = 0.5 + 0.5 * np.sin(v * bands * 3.1 + nz * 4.0 + 0.6 * np.sin(u * 3))
    col = np.array(c1, np.float32)[None, None] * (1 - band[..., None]) + np.array(c2, np.float32)[None, None] * band[..., None]
    shade = (0.10 + 0.72 * diff)[..., None]
    img = col * shade
    fres = (1 - z) ** 2.5
    img += fres[..., None] * np.array(rim, np.float32)[None, None] * 0.9
    alpha = np.where(inside, 1.0, 0).astype(np.float32)
    alpha = cv2.GaussianBlur(alpha, (0, 0), 1.0)
    body = np.dstack([np.clip(img, 0, 255), alpha * 255])
    if ring is not None:
        tilt = 0.28; rin, rout = 1.25, 1.85
        e = (u / 1.0) ** 2 + (v / tilt) ** 2
        # ring ellipse in plane: radius metric
        rho = np.sqrt(u * u + (v / tilt) ** 2)
        inring = (rho > rin) & (rho < rout)
        stripe = 0.5 + 0.5 * np.sin(rho * 38)
        rcol = np.array(ring, np.float32)[None, None] * (0.4 + 0.6 * stripe[..., None])
        ra = np.where(inring, 0.85 * (0.5 + 0.5 * stripe), 0).astype(np.float32)
        front = v > 0
        planet_mask = inside
        ring_on_top = front | (~planet_mask)
        ra_top = np.where(ring_on_top, ra, 0)
        ra_back = np.where(~front & planet_mask, 0, ra)
        # composite: back ring (hidden behind planet) -> planet -> front ring
        out = np.zeros((h, w, 4), np.float32)
        a0 = np.where(~front & ~planet_mask, ra, 0)[..., None]
        out[..., :3] = rcol * a0; out[..., 3:] = a0 * 255
        pa = body[..., 3:] / 255
        out[..., :3] = body[..., :3] * pa + out[..., :3] * (1 - pa); out[..., 3:] = np.maximum(out[..., 3:], body[..., 3:])
        a1 = np.where(front, ra, 0)[..., None] * (1 - pa * 0)
        out[..., :3] = rcol * a1 + out[..., :3] * (1 - a1); out[..., 3:] = np.maximum(out[..., 3:], a1 * 255)
        body = out
    spr = Sprite(np.clip(body, 0, 255).astype(np.uint8), levels=5)
    _planet_cache[key] = spr
    return spr

def draw_planet(cv, spr, x, y, r, alpha=1.0, ang=0.0):
    blit(cv, spr, x, y, (r * 2) / 300.0, ang, alpha)

# ------------------------------------------------------------------ ASTEROIDS
def _rock(seed, size=140, warm=True):
    rs = np.random.RandomState(seed)
    n = rs.randint(8, 13); a = np.sort(rs.rand(n) * 2 * np.pi)
    rad = (0.55 + 0.4 * rs.rand(n)) * size * 0.42
    pts = np.stack([size / 2 + rad * np.cos(a), size / 2 + rad * np.sin(a)], 1)
    img = np.zeros((size, size, 4), np.uint8)
    cv2.fillPoly(img, [np.round(pts * 16).astype(np.int32).reshape(-1, 1, 2)], (36, 14, 10, 255), cv2.LINE_AA, 4)
    # facet shading
    for k in range(3):
        c = pts.mean(0) + rs.randn(2) * size * 0.08
        i = rs.randint(0, n); j = (i + rs.randint(1, 3)) % n
        cv2.fillPoly(img, [np.round(np.array([c, pts[i], pts[j]]) * 16).astype(np.int32).reshape(-1, 1, 2)], (52 + k * 8, 24 + k * 6, 14, 255), cv2.LINE_AA, 4)
    edge = (60, 150, 255) if warm else (255, 200, 60)
    sel = rs.rand(n) > 0.35
    for i in range(n):
        if sel[i]:
            p0, p1 = pts[i], pts[(i + 1) % n]
            cv2.line(img, tuple(np.round(p0 * 16).astype(int)), tuple(np.round(p1 * 16).astype(int)), (edge[0], edge[1], edge[2], 255), 2, cv2.LINE_AA, 4)
    return Sprite(img, levels=4)
ROCKS = [_rock(s, 140, warm=(s % 2 == 0)) for s in range(14)]
ROCKS_BLUE = [_rock(100 + s, 140, warm=False) for s in range(10)]
