import numpy as np, cv2, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 720
FPS = 25
A = np.load(os.path.join(HERE, 'audio_feat.npz'))
NF = len(A['rms'])
OFF = float(A['offset']); BEAT = 60 / 130; BAR = BEAT * 4
def T(bar): return OFF + bar * BAR            # bar number -> seconds
def aud(k, t, r=0):
    i = int(np.clip(round(t * FPS), 0, NF - 1))
    if r: return float(A[k][max(0, i - r):i + r + 1].mean())
    return float(A[k][i])
def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def kf(t, pts):
    if t <= pts[0][0]: return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1: return v0 + (v1 - v0) * sm((t - t0) / (t1 - t0))
    return pts[-1][1]
def beatph(t): return ((t - OFF) / BEAT) % 1.0
def kick(t, d=5.0): return math.exp(-d * beatph(t))
def barn(t): return (t - OFF) / BAR
def rgb(r, g, b): return (int(b), int(g), int(r))
def mix(c1, c2, k): return tuple(int(c1[i] * (1 - k) + c2[i] * k) for i in range(3))
def dim(c, k): return tuple(int(v * k) for v in c)

CYAN = rgb(60, 235, 255); ORANGE = rgb(255, 150, 30); MAGENTA = rgb(255, 60, 200)
VIOLET = rgb(150, 100, 255); RED = rgb(255, 70, 60); LIME = rgb(170, 255, 70)
TEAL = rgb(40, 255, 170); GOLD = rgb(255, 210, 70); WHITE = (255, 255, 255); BLUE = rgb(60, 120, 255)

# ---------------------------------------------------------------- camera
CAM = [1.0, W / 2, H / 2, 0.0, 0.0]   # zoom, focus x, focus y, shake x, shake y
def setcam(z=1.0, fx=W / 2, fy=H / 2, sx=0.0, sy=0.0): CAM[:] = [z, fx, fy, sx, sy]
def S(x, y=None, d=1.0):
    """world->screen. d = depth factor (<1 : far, moves less with zoom)"""
    z = CAM[0] ** d
    if y is None:
        a = np.asarray(x, np.float64)
        return np.stack([(a[:, 0] - CAM[1]) * z + W / 2 + CAM[3], (a[:, 1] - CAM[2]) * z + H / 2 + CAM[4]], 1)
    return (x - CAM[1]) * z + W / 2 + CAM[3], (y - CAM[2]) * z + H / 2 + CAM[4]
def Z(d=1.0): return CAM[0] ** d

# ---------------------------------------------------------------- drawing
def P16(p): return np.round(np.asarray(p, np.float64) * 16).astype(np.int32).reshape(-1, 1, 2)
def neon(cv, pts, col, th=2, closed=False, fill=None, core=0.55):
    p = P16(pts)
    if fill is not None: cv2.fillPoly(cv, [p], fill, cv2.LINE_AA, 4)
    th = max(1, int(round(th)))
    cv2.polylines(cv, [p], closed, col, th + 1, cv2.LINE_AA, 4)
    if core: cv2.polylines(cv, [p], closed, mix(col, WHITE, core), max(1, th - 1), cv2.LINE_AA, 4)
def fillp(cv, pts, col): cv2.fillPoly(cv, [P16(pts)], col, cv2.LINE_AA, 4)
def circ(cv, x, y, r, col, th=-1):
    cv2.circle(cv, (int(round(x * 16)), int(round(y * 16))), int(round(max(0.3, r) * 16)), col, th if th < 0 else max(1, int(th)), cv2.LINE_AA, 4)
def line(cv, a, b, col, th=1): cv2.line(cv, (int(a[0] * 16), int(a[1] * 16)), (int(b[0] * 16), int(b[1] * 16)), col, max(1, int(round(th))), cv2.LINE_AA, 4)
def ellipse_pts(cx, cy, rx, ry, a0=0, a1=360, n=40, rot=0):
    a = np.radians(np.linspace(a0, a1, n)); c, s = math.cos(rot), math.sin(rot)
    x = rx * np.cos(a); y = ry * np.sin(a)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)
def xf(pts, x, y, s=1.0, ang=0.0, flip=1):
    p = np.asarray(pts, np.float64) * [flip, 1]
    c, sn = math.cos(ang), math.sin(ang)
    return np.stack([x + s * (p[:, 0] * c - p[:, 1] * sn), y + s * (p[:, 0] * sn + p[:, 1] * c)], 1)
def add_glowdot(cv, x, y, r, col):
    circ(cv, x, y, r, col); circ(cv, x, y, r * 0.5, mix(col, WHITE, 0.7))

# ---------------------------------------------------------------- sprites
class Sprite:
    def __init__(self, bgra, anchor=None, levels=4):
        a = bgra[:, :, 3:4].astype(np.float32) / 255
        pm = np.dstack([bgra[:, :, :3].astype(np.float32) * a, bgra[:, :, 3:4].astype(np.float32)]).astype(np.uint8)
        self.mips = [pm]
        for i in range(1, levels):
            h, w = self.mips[-1].shape[:2]
            self.mips.append(cv2.resize(self.mips[-1], (max(1, w // 2), max(1, h // 2)), interpolation=cv2.INTER_AREA))
        h, w = pm.shape[:2]
        self.anchor = anchor if anchor else (w / 2, h / 2)
        self.size = (w, h)
def blit(cv, spr, cx, cy, sc, ang=0.0, alpha=1.0, add=False, flip=1):
    if sc <= 0.003 or alpha <= 0.01: return
    lv = 0
    if sc < 1: lv = min(len(spr.mips) - 1, int(math.floor(math.log2(1 / sc))))
    src = spr.mips[lv]; k = 0.5 ** lv; e = sc / k
    ax, ay = spr.anchor[0] * k, spr.anchor[1] * k
    h, w = src.shape[:2]
    c, s = math.cos(ang) * e, math.sin(ang) * e
    corners = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float64) - [ax, ay]
    cx_ = flip * corners[:, 0]; 
    dx = cx + (corners[:, 0] * flip) * c - corners[:, 1] * s
    dy = cy + (corners[:, 0] * flip) * s + corners[:, 1] * c
    x0, x1 = int(max(0, math.floor(dx.min()))), int(min(W, math.ceil(dx.max())))
    y0, y1 = int(max(0, math.floor(dy.min()))), int(min(H, math.ceil(dy.max())))
    if x1 <= x0 or y1 <= y0: return
    M = np.array([[flip * c, -s, cx - x0 - (flip * c * ax - s * ay)], [flip * s, c, cy - y0 - (flip * s * ax + c * ay)]], np.float64)
    roi = cv2.warpAffine(src, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    dst = cv[y0:y1, x0:x1]
    if add:
        cv[y0:y1, x0:x1] = cv2.add(dst, (roi[:, :, :3].astype(np.float32) * alpha).astype(np.uint8))
    else:
        a = roi[:, :, 3:4].astype(np.float32) / 255 * alpha
        out = roi[:, :, :3].astype(np.float32) * alpha + dst.astype(np.float32) * (1 - a)
        cv[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- textures
def _noise(w, h, seed, scales, wts):
    rs = np.random.RandomState(seed); acc = np.zeros((h, w), np.float32)
    for s, wt in zip(scales, wts):
        sm_ = rs.rand(max(2, h // s + 1), max(2, w // s + 1)).astype(np.float32)
        acc += cv2.resize(sm_, (w, h), interpolation=cv2.INTER_CUBIC) * wt
    acc /= sum(wts)
    return acc
def tileable(img):
    w = img.shape[1]; x = np.arange(w, dtype=np.float32) / w
    ww = (np.sin(np.pi * x) ** 2)
    ww = ww[None, :, None] if img.ndim == 3 else ww[None, :]
    return ww * img + (1 - ww) * np.roll(img, w // 2, axis=1)
def nebula(seed, c1, c2, w=2560, h=H, thr=0.46, gain=2.4, level=1.0, scales=(180, 90, 45, 22, 11), wts=(1, .8, .6, .4, .25)):
    n = tileable(_noise(w, h, seed, scales, wts))
    n2 = tileable(_noise(w, h, seed + 99, (300, 150), (1, .6)))
    v = np.clip((n - thr) * gain, 0, 1) ** 1.4
    n2 = np.clip((n2 - .3) * 2.2, 0, 1)[..., None]
    col = np.array(c1, np.float32) * (1 - n2) + np.array(c2, np.float32) * n2
    out = np.clip(v[..., None] * col * level, 0, 255).astype(np.uint8)
    return np.hstack([out, out])
def hscroll(tex2, ox, y0=0, z=1.0):
    w = tex2.shape[1] // 2; ox = int(ox) % w
    win = tex2[:, ox:ox + W] if True else None
    if z != 1.0:
        ch, cw = int(H / z), int(W / z)
        sy = int(np.clip((H - ch) / 2 + y0, 0, H - ch)); sx = (W - cw) // 2
        win = cv2.resize(win[sy:sy + ch, sx:sx + cw], (W, H), interpolation=cv2.INTER_LINEAR)
    return win
def vgrad(top, bot, h=H):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    g = np.array(top, np.float32)[None, :] * (1 - t) + np.array(bot, np.float32)[None, :] * t
    return np.repeat(g[:, None, :], W, axis=1).astype(np.uint8)

class Stars:
    def __init__(self, seed, n=260, span=2600, cols=None, layers=3):
        rs = np.random.RandomState(seed)
        self.x = rs.rand(n) * span; self.y = rs.rand(n) * H; self.span = span
        self.d = rs.choice(np.linspace(0.08, 1.0, layers), n)
        self.b = 0.35 + rs.rand(n) * 0.65; self.ph = rs.rand(n) * 6.28
        cols = cols or [WHITE, rgb(255, 190, 120), rgb(150, 200, 255), rgb(255, 150, 220)]
        self.c = [cols[i] for i in rs.randint(0, len(cols), n)]
    def draw(self, cv, cam, t, streak=0.0, tw=1.0):
        for i in range(len(self.x)):
            d = self.d[i]
            x = (self.x[i] - cam * d) % self.span
            if x >= W + 40: continue
            y = self.y[i]
            b = self.b[i] * (0.75 + 0.25 * math.sin(t * 3 * tw + self.ph[i]))
            col = dim(self.c[i], b)
            sx, sy = S(x, y, d * 0.5)
            if not (0 <= sx < W and 0 <= sy < H): continue
            if streak * d > 2:
                line(cv, (sx, sy), (sx - streak * d, sy), col, 1)
            elif d > 0.6:
                circ(cv, sx, sy, 0.9 + d * 0.8, col)
            else:
                cv[int(sy), int(sx)] = np.maximum(cv[int(sy), int(sx)], col)

# ---------------------------------------------------------------- post
_vig = None
def vignette(k=0.55):
    global _vig
    if _vig is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _vig = np.clip(1 - k * np.clip(r - 0.5, 0, 1) ** 1.6, 0, 1)[..., None]
    return _vig
_grain = np.random.RandomState(5).randint(-6, 7, (H, W, 1)).astype(np.int16)
def post(cv, bloom=0.9, t=0.0, flash=0.0, fade=1.0, chroma=0.0, vig=0.55, thr=45):
    small = cv2.resize(cv, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    small = cv2.subtract(small, (thr, thr, thr, 0))
    b1 = cv2.GaussianBlur(small, (0, 0), 2.2); b2 = cv2.GaussianBlur(small, (0, 0), 6.5)
    g = cv2.addWeighted(b1, 0.55 * bloom, b2, 0.75 * bloom, 0)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    out = cv2.add(cv, g)
    if chroma > 0.3:
        s = int(chroma)
        out[:, s:, 2] = out[:, :-s, 2]; out[:, :-s, 0] = out[:, s:, 0].copy()
    f = out.astype(np.float32) * vignette(vig) * fade
    if flash > 0.01: f = f + flash * 255 * 0.5
    f = f + (_grain[:, :, :1] * 0.5 if True else 0)
    return np.clip(f, 0, 255).astype(np.uint8)
