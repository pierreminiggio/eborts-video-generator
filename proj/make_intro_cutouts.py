"""Cuts the animated elements of the intro out of the stills: walking hero + car (garden), car with driver (ramp).
Writes proj/intro_*.png (BGRA)."""
import cv2, numpy as np, os
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, '..', 'assets', 'intro')
ld = lambda n: cv2.resize(cv2.imread(os.path.join(A, n + '.jpg')), (1536, 1024), interpolation=cv2.INTER_AREA)
def silhouette(lines, close=11, hull=False):
    h, w = lines.shape
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close))
    c = cv2.morphologyEx(lines.astype(np.uint8) * 255, cv2.MORPH_CLOSE, k)
    ff = c.copy(); m = np.zeros((h + 2, w + 2), np.uint8); cv2.floodFill(ff, m, (0, 0), 255)
    s = cv2.bitwise_or(c, cv2.bitwise_not(ff))
    if hull:
        ys, xs = np.where(lines)
        hm = np.zeros((h, w), np.uint8); cv2.fillPoly(hm, [cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))], 255); s = cv2.bitwise_or(s, hm)
    return s
def keep_main(mask, dil=15):
    d = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (dil, dil)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(d)
    big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); return mask & (lab == big)
def finish(img, lines, sil, fill, name):
    lm = cv2.GaussianBlur(cv2.dilate(lines.astype(np.uint8), np.ones((3, 3), np.uint8)) * 255, (0, 0), 0.8).astype(np.float32) / 255
    al = cv2.GaussianBlur(sil, (0, 0), 1.0).astype(np.float32) / 255
    rgb = img.astype(np.float32) * lm[..., None] + np.array(fill, np.float32) * (1 - lm[..., None])
    a = np.maximum(al, lm); out = np.dstack([rgb, a * 255]).astype(np.uint8)
    ys, xs = np.where(a > 0.04); out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cv2.imwrite(os.path.join(HERE, name), out); return out, (xs.min(), ys.min())
# hero in the garden (jardin_3)
g3 = ld('jardin_3'); x0, y0, x1, y1 = 690, 585, 850, 905
c = g3[y0:y1, x0:x1]; b, g, r = [c[:, :, i].astype(int) for i in range(3)]
lines = (b > 190) & (g > 170) & (r < 215) & ((g - r) > 20) | ((r > 200) & (g > 150) & (b < 150))
lines = keep_main(lines)
sil = silhouette(lines, 9)
hero, o = finish(c, lines, sil, (70, 34, 14), 'intro_hero.png'); print('hero', hero.shape, o)
# car in the garden
x0, y0, x1, y1 = 940, 640, 1410, 890
c = g3[y0:y1, x0:x1]; b, g, r = [c[:, :, i].astype(int) for i in range(3)]
lines = ((r > 190) & (g > 90) & (b < 170)) | ((b > 170) & (g > 150) & (r < 190))
lines = keep_main(lines, 61); sil = silhouette(lines, 11, hull=True)
car, o = finish(c, lines, sil, (60, 20, 10), 'intro_car_garden.png'); print('car', car.shape, o)
# car + driver + headlight on the ramp (difference with the clean plate)
a = ld('ramp_1').astype(np.int16); bimg = ld('ramp_2').astype(np.int16)
d = np.abs(a - bimg).max(axis=2); x0, y0, x1, y1 = 330, 600, 1130, 960
m = np.zeros(d.shape, np.float32); m[y0:y1, x0:x1] = np.clip((d[y0:y1, x0:x1] - 22) / 50.0, 0, 1)
big = keep_main(m > 0.35, 31)
m = m * cv2.dilate(big.astype(np.uint8), np.ones((9, 9), np.uint8))
m = cv2.GaussianBlur(m, (0, 0), 1.2)
out = np.dstack([ld('ramp_2').astype(np.float32), m * 255]).astype(np.uint8)[y0:y1, x0:x1]
cv2.imwrite(os.path.join(HERE, 'intro_car_ramp.png'), out); print('ramp car', out.shape)
for n in ('intro_hero', 'intro_car_garden', 'intro_car_ramp'):
    im = cv2.imread(os.path.join(HERE, n + '.png'), cv2.IMREAD_UNCHANGED); bg = np.zeros(im.shape[:2] + (3,), np.uint8); bg[:] = (120, 30, 90)
    al = im[:, :, 3:4] / 255.; cv2.imwrite(os.path.join(HERE, 'prev_' + n + '.png'), (im[:, :, :3] * al + bg * (1 - al)).astype(np.uint8))
