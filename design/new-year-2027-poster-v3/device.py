"""CarePal device as a clearly WHITE object, for the night and the light poster.
usage: device.py <cutout.png> <out.png> night|light
Same canvas size as v2's device-night.png, so it drops into the same place."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as nd

SRC, OUT, MODE = sys.argv[1:4]
NIGHT = MODE == "night"
S = 2
G = nd.gaussian_filter
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)

src = Image.open(SRC).convert("RGBA")
src = src.resize((src.width * S, src.height * S), Image.LANCZOS)
im = np.asarray(src).astype(np.float32) / 255
rgb, a0 = im[..., :3], im[..., 3]
H, W = a0.shape
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
ys, xs = np.where(a0 > 0.05)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1

# ---- 1. clean silhouette: drop the leftover studio shadow and white fringe ----
solid = a0 > 0.5
solid &= ~((yy > 700 * S) & (xx > (702 + np.clip((850 * S - yy) / (150 * S), 0, 1) * 6) * S))
ex, ey, eb = 466 * S, 968 * S, 70 * S          # foot of the base, an ellipse
solid &= (yy < ey) | (((xx - ex) / (237 * S)) ** 2 + ((yy - ey) / eb) ** 2 < 1)
solid = nd.binary_erosion(solid, iterations=3)
# straight and gently curved edges are refitted, because the cut-out is stair-stepped
def edge_fit(lo_, hi_, side, deg):
    r_ = np.arange(lo_ * S, hi_ * S)
    e_ = np.array([np.where(solid[q])[0][0 if side < 0 else -1] for q in r_])
    c_ = np.polyfit(r_, e_, deg)
    lim = np.polyval(c_, r_)[:, None]
    solid[r_] = (solid[r_] | (side * (xx[r_] - ex) > 0)) & (side * (xx[r_] - lim) <= 0)
edge_fit(190, 955, -1, 3)
edge_fit(125, 395, 1, 1)
edge_fit(500, 955, 1, 1)
xl, xr = [np.where(solid[950 * S])[0][i] for i in (0, -1)]   # foot joins the fitted sides
mid, rad = (xl + xr) / 2, (xr - xl) / 2
foot = (yy >= 950 * S) & (np.abs(xx - mid) <= rad) & ((yy < ey) | (((xx - mid) / rad) ** 2 + ((yy - ey) / eb) ** 2 < 1))
solid = np.where(yy >= 950 * S, foot, solid)
c_ = np.arange(290 * S, 672 * S)
tp = np.argmax(solid[:, c_], axis=0)
lim = np.polyval(np.polyfit(c_, tp, 2), c_)
solid[:200 * S, c_] = yy[:200 * S, c_] >= lim
soft = G(solid.astype(np.float32), (9 * S, 2.5 * S))   # irons out the stair-steps in the cut-out
top = np.clip((270 * S - yy) / (20 * S), 0, 1) + np.clip((yy - 940 * S) / (20 * S), 0, 1)
soft = soft * (1 - top) + G(solid.astype(np.float32), 4 * S) * top
slope = np.hypot(*np.gradient(soft)) + 1e-4
a = np.clip((soft - 0.5) / slope / 1.6 + 0.5, 0, 1)
solid = a > 0.5
core = nd.binary_erosion(solid, iterations=6)
idx = nd.distance_transform_edt(~core, return_distances=False, return_indices=True)
rgb = rgb[idx[0], idx[1]]                      # edge colour comes from the body

# ---- 2. the white body -------------------------------------------------------
L = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
o = im[..., :3]
# lid under the light bar: remove the old bar and its tinted edges
tint = ((o.max(2) - o.min(2)) > 0.05) & (yy < 190 * S) & core
tint = nd.binary_dilation(tint, iterations=5 * S)
ti = nd.distance_transform_edt(tint, return_distances=False, return_indices=True)
fill = G(L[ti[0], ti[1]], 8 * S)
tw = np.clip(G(tint.astype(np.float32), 3 * S) * 1.5, 0, 1)
L = L * (1 - tw) + fill * tw
# foot of the base: studio shadow baked into the photo, rebuilt from the band above it
band = nd.gaussian_filter1d(L[956 * S:962 * S].mean(0), 5 * S)
fw = np.clip((yy - 960 * S) / (8 * S), 0, 1) * np.clip((np.abs(xx - ex) - 110 * S) / (60 * S), 0, 1)
L = L * (1 - fw) + band[None] * fw
# compression blocks in the flat areas
for sig, tol in ((5 * S, 0.016), (9 * S, 0.010)):
    Lb = G(L, sig)
    w = np.exp(-((L - Lb) / tol) ** 2)
    w = G(w, 1.5 * S)
    L = L * (1 - w) + Lb * w
t = np.clip((L - 0.66) / (0.95 - 0.66), 0, 1)[..., None]
if NIGHT:
    lo, hi = hexc("#8FA9A3"), hexc("#FBFDFC")  # shade carries a little of the night green
    body = lo * (1 - t) + hi * t
    body *= np.clip(1.03 - np.clip((yy - 620 * S) / (420 * S), 0, 1) * 0.13, 0, 1)[..., None]
else:
    lo, hi = hexc("#A9B3B3"), hexc("#F8FAFA")
    body = lo * (1 - t) + hi * t
    # left edge turns away from the light, so white separates from white
    d = nd.distance_transform_edt(solid) / S
    left = np.clip(1 - d / 26, 0, 1) ** 2 * np.clip((400 * S - xx) / (160 * S), 0, 1)
    body *= (1 - 0.13 * left)[..., None]
detail = np.clip(L / 0.66, 0, 1)               # keep seams and speaker holes dark
body *= detail[..., None]

# ---- 3. light bar -------------------------------------------------------------
raw = ((o.max(2) - o.min(2)) > 0.18) & (a0 > 0.5) & (yy < 160 * S)
raw = nd.binary_opening(nd.binary_closing(raw, np.ones((1, 31 * S))), np.ones((2, 2)))
by, bx = np.where(raw)
bx0, bx1 = bx.min(), bx.max()
cf = np.polyfit(bx, by, 1)
u = np.clip((xx - bx0) / (bx1 - bx0), 0, 1)
half = (1.5 + 4.0 * np.sin(np.pi * u) ** 0.6) * S
raw = (xx >= bx0) & (xx <= bx1) & (np.abs(yy - (cf[0] * xx + cf[1])) <= half)
bar = G(raw.astype(np.float32), 0.9 * S)
cols = np.stack([hexc(h) for h in ["#FF7A4D", "#FFC23D", "#7ED68A", "#2BC3AE", "#3BB5E6"]])
pos = u * 4
i0 = np.floor(pos).astype(int).clip(0, 3)
spec = cols[i0] * (1 - (pos - i0)[..., None]) + cols[i0 + 1] * (pos - i0)[..., None]
lid = np.clip((250 * S - yy) / (40 * S), 0, 1)
spill = np.clip(G(bar, 15 * S) * 3.0, 0, 1) * lid * (0.62 if NIGHT else 0.42)
out = body * (1 - spill[..., None]) + body * (0.25 + 0.75 * spec) * spill[..., None]
hot = G(raw.astype(np.float32), 2.5 * S) ** 2
out = out * (1 - bar[..., None]) + np.clip(spec + hot[..., None] * 0.3, 0, 1) * bar[..., None]

# ---- 4. midnight screen (same content as v2) ------------------------------------
K = 2
SW, SH = 480 * K, 1080 * K
scr = Image.new("RGBA", (SW, SH), (6, 31, 27, 255))
d = ImageDraw.Draw(scr)
FD = "/usr/share/fonts/opentype/urw-base35/NimbusSans-"
T = lambda x, y, s, f, z, c: d.text((x * K, y * K), s, font=ImageFont.truetype(FD + f + ".otf", z * K), fill=c)
W_, GR = (255, 255, 255, 255), (169, 200, 193, 255)
T(40, 120, "00:00", "Bold", 104, W_)
T(44, 250, "Fri 1 January", "Regular", 34, GR)
pts = [((40 + i) * K, (640 + 46 * np.sin(i / 400 * 2 * np.pi * 3.2)) * K) for i in range(401)]
d.line(pts, fill=(43, 195, 174, 255), width=7 * K, joint="curve")
px, py = pts[-1]; r = 11 * K
d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 122, 77, 255))
T(40, 760, "15", "Bold", 150, W_)
T(44, 925, "breaths a minute", "Regular", 34, GR)
m = Image.new("L", (SW, SH), 0)
ImageDraw.Draw(m).rounded_rectangle((0, 0, SW - 1, SH - 1), radius=46 * K, fill=255)
scr.putalpha(m)
quad = np.array([(252, 261), (492, 284), (493, 824), (261, 787)], float) * S * 4   # drawn 4x, reduced for clean edges
A, B = [], []
for (x, y), (p, q) in zip(quad, [(0, 0), (SW, 0), (SW, SH), (0, SH)]):
    A += [[x, y, 1, 0, 0, 0, -p * x, -p * y], [0, 0, 0, x, y, 1, -q * x, -q * y]]; B += [p, q]
wa = np.asarray(scr.transform((W * 4, H * 4), Image.PERSPECTIVE, tuple(np.linalg.solve(np.array(A), np.array(B))),
                              Image.BICUBIC).resize((W, H), Image.BOX)).astype(np.float32) / 255
sa = wa[..., 3:4]
out = out * (1 - sa) + wa[..., :3] * sa
cam = np.clip(9 * S + 0.5 - np.hypot(xx - 370 * S, yy - 276 * S), 0, 1)[..., None]
out = out * (1 - cam) + hexc("#010807") * cam
sheen = np.clip(1 - np.abs((xx - 420 * S) + (yy - 300 * S) * 0.6) / (90 * S), 0, 1) * sa[..., 0]
out = np.clip(out + sheen[..., None] * 0.035, 0, 1)

# ---- 5. canvas: shadow, reflection, glow ------------------------------------------
PADX, PADT, PADB = 120 * S, 120 * S, 260 * S
dev = np.dstack([out, a])[y0:y1, x0:x1]
dh, dw = dev.shape[:2]
cw, ch = dw + 2 * PADX, dh + PADT + PADB
floor_y = int(ey + eb - y0) + PADT - 3
canvas = np.zeros((ch, cw, 4), np.float32)

def over(s_, ox=0, oy=0):
    h, w = s_.shape[:2]
    reg = canvas[oy:oy + h, ox:ox + w]
    sa_ = s_[..., 3:4]
    oa = sa_ + reg[..., 3:4] * (1 - sa_)
    reg[..., :3] = (s_[..., :3] * sa_ + reg[..., :3] * reg[..., 3:4] * (1 - sa_)) / np.maximum(oa, 1e-6)
    reg[..., 3:4] = oa

def blob(rx, ry, cy, blur, op, dx=0):
    e = Image.new("L", (cw, ch), 0)
    c = PADX + ex - x0 + dx
    ImageDraw.Draw(e).ellipse((c - rx, cy - ry, c + rx, cy + ry), fill=255)
    return np.asarray(e.filter(ImageFilter.GaussianBlur(blur))).astype(np.float32) / 255 * op

# reflection: each column mirrored about its own foot, fading quickly
ref = np.zeros((ch, dw, 4), np.float32)
R = 120 * S
bottom = dh - 1 - np.argmax(dev[::-1, :, 3] > 0.5, axis=0)
for c in range(dw):
    if dev[bottom[c], c, 3] <= 0.5 or bottom[c] < 850 * S - y0:
        continue
    n = min(R, ch - PADT - bottom[c] - 1)
    ref[PADT + bottom[c] + 1:PADT + bottom[c] + 1 + n, c] = dev[bottom[c] - np.arange(n), c]
    ref[PADT + bottom[c] + 1:PADT + bottom[c] + 1 + n, c, 3] *= (1 - np.arange(n) / R) ** 2 * (0.22 if NIGHT else 0.30)
ra = ref[..., 3].copy()
ref = np.dstack([G(ref[..., i], 2 * S) for i in range(4)])
ref[..., :3] = np.clip(ref[..., :3] / np.maximum(G((ra > 0).astype(np.float32), 2 * S), 0.05)[..., None], 0, 1)
k = 1.0 if NIGHT else 0.42
sh = np.maximum(blob(300 * S, 26 * S, floor_y - 22 * S, 18 * S, 0.75 * k),
                blob(232 * S, 46 * S, floor_y - 42 * S, 5 * S, 0.95 * k))
sh = np.maximum(sh, 0 if NIGHT else blob(250 * S, 30 * S, floor_y - 34 * S, 24 * S, 0.30, 60 * S))
col = np.ones((ch, cw, 3), np.float32) * hexc("#01100D" if NIGHT else "#2A4540")
over(np.dstack([col, sh]))
over(ref, PADX, 0)

glow = np.zeros((ch, cw, 3), np.float32)
glow[PADT:PADT + dh, PADX:PADX + dw] = (spec * bar[..., None])[y0:y1, x0:x1]
def bloom(sig, gain, cap, lift=0.0):
    b = np.dstack([G(glow[..., i], sig) for i in range(3)]) * gain
    mx = b.max(2)
    over(np.dstack([np.clip(b / np.maximum(mx, 1e-6)[..., None] * (1 - lift) + lift, 0, 1), np.clip(mx, 0, cap)]))
if NIGHT:
    bloom(26 * S, 5.0, 0.40)
over(dev, PADX, PADT)
if NIGHT:
    bloom(5 * S, 1.6, 0.28, 0.15)
Image.fromarray((np.clip(canvas, 0, 1) * 255).round().astype(np.uint8), "RGBA").save(OUT)
print("canvas", cw, ch, "floor", floor_y)
