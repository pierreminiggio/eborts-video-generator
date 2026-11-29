import sys, subprocess, time
from core import *
import scenes as sc
from scenes import HX, HY

CUTS = [(T(60), 1.0), (T(78), .5), (T(96), .35), (T(111), .35), (T(123), 1.0), (T(136), .35), (T(150), .55), (T(162), 1.0), (T(36), .8), (T(51), .4)]
def flash_at(t):
    f = 0.0
    for tc, a in CUTS:
        if t >= tc: f = max(f, a * math.exp(-(t - tc) * 7.0))
    # build-up whiteout before drop
    if T(122) <= t < T(123): f = max(f, 0.5 * sm((t - T(122)) / BAR))
    return f
def pick_zoom(t, table, period=2.0, t0bar=60, ease=0.9):
    b = (barn(t) - t0bar) / period
    i = int(math.floor(b)); loc = (b - i) * period * BAR
    cur = table[i % len(table)]; prev = table[(i - 1) % len(table)] if i > 0 else cur
    return lerp(prev, cur, sm(loc / ease))
def cam_for(t, kind):
    k = kick(t, 5); rms = aud('rms', t, 2)
    if kind == 'race1':
        z = pick_zoom(t, [1.0, 1.28, 1.0, 1.55], 2.0, 60)
    elif kind == 'race2':
        z = pick_zoom(t, [1.15, 1.0, 1.45, 1.0], 2.0, 78)
    elif kind == 'calm':
        z = kf(t, [(T(96), 1.0), (T(101), 1.35), (T(104), 1.5), (T(111), 1.1)])
    elif kind == 'storm':
        z = kf(t, [(T(111), 1.0), (T(120), 1.15), (T(123), 1.3)])
    elif kind == 'worm':
        z = pick_zoom(t, [1.05, 1.3], 1.0, 123, 0.35)
    elif kind == 'sun':
        z = kf(t, [(T(136), 1.0), (T(150), 1.5)])
    elif kind == 'final':
        z = kf(t, [(T(150), 1.0), (T(158), 1.2), (T(162), 1.25)])
    else: z = 1.0
    z *= 1 + 0.012 * k
    fx = lerp(W / 2, HX + 60, np.clip((z - 1) / 0.5, 0, 1))
    fy = lerp(H / 2, HY - 20, np.clip((z - 1) / 0.5, 0, 1))
    if kind == 'sun': fx, fy = HX + 90, HY - 60
    sh = {'storm': 2 + 8 * sm((t - T(111)) / (T(123) - T(111))), 'worm': 5, 'final': 3}.get(kind, 0.8) * (0.5 + rms)
    shx = math.sin(t * 61) * sh * 0.6; shy = math.cos(t * 53) * sh * 0.6
    return z, fx, fy, shx, shy
def render_frame(t):
    cv = np.zeros((H, W, 3), np.uint8)
    bloom = 0.9; chroma = 0.0
    if t < T(36):
        setcam(1.0); sc.env_p1(cv, t, 0)
    elif t < T(51):
        setcam(*cam_for(t, 'p2')); hero, _ = sc.race_actors(t); sc.env_p2(cv, t, hero, 0)
    elif t < T(60):
        z = 1.0; fx, fy = W / 2, H / 2
        for b, who in sc.INTRO:
            if T(b) <= t < T(b + 1):
                y = HY + (0 if who == 'hero' else sc.LANES[who])
                e = sm((t - T(b)) / 0.5) * (1 - sm((t - (T(b + 1) - 0.4)) / 0.4)) if False else 1
                z = 1.55; fx, fy = HX + 40, y
        setcam(z, fx, fy, 0, 0); hero, riv = sc.race_actors(t); sc.env_p3(cv, t, hero, riv, 0)
    else:
        env_list = [(T(78), sc.env_e1, 'race1'), (T(96), sc.env_e2, 'race2'), (T(111), sc.env_e3, 'calm'), (T(123), sc.env_e4, 'storm'),
                    (T(136), sc.env_e5, 'worm'), (T(150), sc.env_e6, 'sun'), (T(162), sc.env_e7, 'final')]
        done = False
        for tend, fn, kind in env_list:
            if t < tend:
                setcam(*cam_for(t, kind))
                hero, riv = sc.race_actors(t, lane_k=1.0, quiet=(kind in ('calm', 'sun')))
                fn(cv, t, hero, riv, kick(t))
                if kind == 'worm' and t > T(134):  # cross-dissolve into the sun
                    cv2b = np.zeros_like(cv); setcam(*cam_for(t, 'sun')); h2, r2 = sc.race_actors(t); sc.env_e6(cv2b, t, h2, r2, 0)
                    a = sm((t - T(134)) / (T(136) - T(134))); cv = cv2.addWeighted(cv, 1 - a, cv2b, a, 0)
                if kind == 'worm': chroma = 2 + 3 * kick(t, 6)
                done = True; break
        if not done:
            setcam(1.0 + 0.02 * kick(t, 5), W / 2, H / 2, 0, 0)
            if t < T(176): sc.env_v1(cv, t, 0)
            else: setcam(1.0); sc.env_v2(cv, t, 0)
    fade = 1.0
    if t > T(187): fade = 1 - sm((t - T(187)) / (T(189.4) - T(187)))
    return post(cv, bloom, t, flash_at(t), fade, chroma)

def render_range(t0, t1, out, scale=True):
    n0 = int(round(t0 * FPS)); n1 = int(round(t1 * FPS))
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-vf', 'scale=1920:1080:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_start = time.time()
    for n in range(n0, n1):
        fr = render_frame(n / FPS)
        p.stdin.write(fr.tobytes())
        if (n - n0) % 100 == 0:
            print(f'{out} {n - n0}/{n1 - n0}  {time.time() - t_start:.0f}s', flush=True)
    p.stdin.close(); p.wait()
if __name__ == '__main__':
    if sys.argv[1] == 'sheet':
        times = [float(x) for x in sys.argv[3:]]
        ims = [cv2.resize(render_frame(t), (640, 360), interpolation=cv2.INTER_AREA) for t in times]
        cols = 3; rows = (len(ims) + cols - 1) // cols
        s = np.zeros((360 * rows, 640 * cols, 3), np.uint8)
        for i, im in enumerate(ims): s[(i // cols) * 360:(i // cols + 1) * 360, (i % cols) * 640:(i % cols + 1) * 640] = im
        cv2.imwrite(sys.argv[2], s)
    else:
        render_range(float(sys.argv[1]), float(sys.argv[2]), sys.argv[3])
