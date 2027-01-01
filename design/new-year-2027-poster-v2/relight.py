"""Relight the CarePal device cut-out for a night scene.
Outputs a transparent PNG (device + glow + reflection + contact shadow)."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

SRC, OUT = sys.argv[1], sys.argv[2]
S = 2  # work at 2x the source resolution

src = Image.open(SRC).convert("RGBA")
src = src.resize((src.width * S, src.height * S), Image.LANCZOS)
im = np.asarray(src).astype(np.float32) / 255.0
rgb, a = im[..., :3], im[..., 3]
H, W = a.shape

def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

# ---- 1. light bar: mask from the photo, recoloured with the brand spectrum ----
mx, mn = rgb.max(2), rgb.min(2)
sat = mx - mn
yy, xx = np.mgrid[0:H, 0:W]
raw = (sat > 0.18) & (a > 0.5) & (yy < 160 * S)
raw = ndimage.binary_closing(raw, structure=np.ones((1, 31 * S)))
raw = ndimage.binary_opening(raw, structure=np.ones((2, 2)))
ys_, xs_ = np.where(raw)
bx0, bx1 = xs_.min(), xs_.max()
# centre line from a linear fit, thickness tapered like the real bar
cf = np.polyfit(xs_, ys_, 1)
u = np.clip((xx - bx0) / max(bx1 - bx0, 1), 0, 1)
half = (1.5 + 4.0 * np.sin(np.pi * u) ** 0.6) * S
inside = (xx >= bx0) & (xx <= bx1)
dist = np.abs(yy - (cf[0] * xx + cf[1]))
raw = inside & (dist <= half)
bar = ndimage.gaussian_filter(raw.astype(np.float32), 0.9 * S)
stops = ["#FF7A4D", "#FFC23D", "#7ED68A", "#2BC3AE", "#3BB5E6"]
pos = np.clip((xx - bx0) / max(bx1 - bx0, 1), 0, 1) * (len(stops) - 1)
i0 = np.floor(pos).astype(int).clip(0, len(stops) - 2)
f = (pos - i0)[..., None]
cols = np.array([[int(h[j:j + 2], 16) / 255 for j in (1, 3, 5)] for h in stops], np.float32)
spectrum = cols[i0] * (1 - f) + cols[i0 + 1] * f
# hot core: brighter along the bar's centre line
core = ndimage.gaussian_filter(raw.astype(np.float32), 2.5 * S)
bar_rgb_syn = np.clip(spectrum + (core ** 2)[..., None] * 0.35, 0, 1)

# ---- 2. night grade of the white body ------------------------------------
L = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2])
dark, lite = hexc("#021A16"), hexc("#A3BDB6")
t = np.clip(L, 0, 1) ** 3.0
body = dark[None, None] * (1 - t[..., None]) + lite[None, None] * t[..., None]

# the device sits in a dark room: fall off towards the bottom
fall = np.clip(1.0 - (yy - 260 * S) / (700 * S), 0.35, 1.0)
# left side falls into shadow
fall = fall * np.clip(0.55 + (xx - 200 * S) / (520 * S), 0.55, 1.0)
body *= fall[..., None]

# ---- 3. rim light from the firework (upper right) ------------------------
alpha_s = ndimage.gaussian_filter(a, 6 * S)
gy, gx = np.gradient(alpha_s)
nx, ny = -gx, -gy
nrm = np.sqrt(nx ** 2 + ny ** 2) + 1e-6
nx, ny = nx / nrm, ny / nrm
edge = np.clip(np.sqrt(gx ** 2 + gy ** 2) * 60 / S, 0, 1)
ldir = np.array([0.75, -0.66])  # light comes from up-right
facing = np.clip(nx * ldir[0] + ny * ldir[1], 0, 1)
rim = (edge * facing) ** 0.8
# colour the rim with the burst spectrum: warm low, mint/blue high
rim_col_top, rim_col_low = hexc("#9BE3D5"), hexc("#FFC27A")
k = np.clip((yy - 100 * S) / (800 * S), 0, 1)[..., None]
rim_col = rim_col_top * (1 - k) + rim_col_low * k
body = body + rim[..., None] * rim_col * 0.85

# broad soft light on the right-hand side of the body (burst glow)
side = np.clip((xx - 470 * S) / (240 * S), 0, 1) * np.clip(1 - (yy - 150 * S) / (900 * S), 0, 1)
body = body + (side ** 1.4)[..., None] * hexc("#4A6A52") * 0.45

# ---- 4. light bar: keep its real colours, brighter, plus spill ------------
bar_rgb = bar_rgb_syn
out = body * (1 - bar[..., None]) + bar_rgb * bar[..., None]

# colour spill of the bar over the lid (y 80..260)
bar_col = ndimage.gaussian_filter(spectrum * bar[..., None], (14 * S, 14 * S, 0))
bar_w = ndimage.gaussian_filter(bar, 14 * S) + 1e-4
spill_col = bar_col / bar_w[..., None]
spill = np.clip(ndimage.gaussian_filter(bar, 22 * S) * 3.2, 0, 1)
lid = ((yy > 70 * S) & (yy < 270 * S)).astype(np.float32)
out = out + spill[..., None] * lid[..., None] * spill_col * 0.55

# ---- 5. night-mode screen --------------------------------------------------
# screen quad in source px (measured from the blue area), x2
quad = np.array([(254, 262), (491, 285), (492, 822), (262, 786)], np.float32) * S
SW, SH = 480, 1080  # screen canvas (portrait phone ratio of the panel)
scr = Image.new("RGBA", (SW, SH), (6, 31, 27, 255))
d = ImageDraw.Draw(scr)
fb = "/usr/share/fonts/opentype/urw-base35/NimbusSans-Bold.otf"
fr = "/usr/share/fonts/opentype/urw-base35/NimbusSans-Regular.otf"
# time, top left
d.text((40, 120), "00:00", font=ImageFont.truetype(fb, 104), fill=(255, 255, 255, 255))
d.text((44, 250), "Fri 1 January", font=ImageFont.truetype(fr, 34), fill=(169, 200, 193, 255))
# breathing trace, mint
pts = []
for i in range(0, 401):
    x = 40 + i
    y = 640 + 46 * np.sin(i / 400 * 2 * np.pi * 3.2)
    pts.append((x, y))
d.line(pts, fill=(43, 195, 174, 255), width=7, joint="curve")
d.ellipse((40 + 400 - 11, pts[-1][1] - 11, 40 + 400 + 11, pts[-1][1] + 11), fill=(255, 122, 77, 255))
d.text((40, 760), "15", font=ImageFont.truetype(fb, 150), fill=(255, 255, 255, 255))
d.text((44, 925), "breaths a minute", font=ImageFont.truetype(fr, 34), fill=(169, 200, 193, 255))
# camera hole

# rounded mask
m = Image.new("L", (SW, SH), 0)
ImageDraw.Draw(m).rounded_rectangle((0, 0, SW - 1, SH - 1), radius=46, fill=255)
scr.putalpha(m)

def persp_coeffs(dst, srcpts):
    A, B = [], []
    for (x, y), (u, v) in zip(dst, srcpts):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, np.float64), np.array(B, np.float64))

coeffs = persp_coeffs(quad, [(0, 0), (SW, 0), (SW, SH), (0, SH)])
big = scr.resize((SW * 2, SH * 2), Image.LANCZOS)
coeffs2 = persp_coeffs(quad, [(0, 0), (SW * 2, 0), (SW * 2, SH * 2), (0, SH * 2)])
warped = big.transform((W, H), Image.PERSPECTIVE, tuple(coeffs2), Image.BICUBIC)
wa = np.asarray(warped).astype(np.float32) / 255.0
sa = wa[..., 3:4]
out = out * (1 - sa) + wa[..., :3] * sa
# camera dot at the top of the panel (from the photo)
cam = ((xx - 370 * S) ** 2 + (yy - 276 * S) ** 2) < (9 * S) ** 2
out[cam] = hexc("#010807")
# faint glass reflection on the screen (top-right sheen)
sheen = np.clip(1 - np.abs((xx - 420 * S) + (yy - 300 * S) * 0.6) / (90 * S), 0, 1) * sa[..., 0]
out = out + sheen[..., None] * 0.035

# screen glow onto the chin below it
glow_src = ndimage.gaussian_filter(sa[..., 0], 24 * S)
chin = np.clip((yy - 770 * S) / (40 * S), 0, 1) * np.clip((980 * S - yy) / (120 * S), 0, 1) * (1 - sa[..., 0])
out = out + (glow_src * chin)[..., None] * hexc("#2BC3AE") * 0.22

out = np.clip(out, 0, 1)
dev = np.dstack([out, a])

# ---- 6. canvas: glow, contact shadow, reflection --------------------------
# crop to device bbox, then put on a taller canvas
ys, xs = np.where(a > 0.05)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
PADX, PADT, PADB = 120 * S, 120 * S, 260 * S
cw, ch = (x1 - x0) + 2 * PADX, (y1 - y0) + PADT + PADB
canvas = np.zeros((ch, cw, 4), np.float32)

def over(dst, srcrgba, ox, oy):
    h, w = srcrgba.shape[:2]
    reg = dst[oy:oy + h, ox:ox + w]
    sa_ = srcrgba[..., 3:4]
    outa = sa_ + reg[..., 3:4] * (1 - sa_)
    outc = (srcrgba[..., :3] * sa_ + reg[..., :3] * reg[..., 3:4] * (1 - sa_)) / np.maximum(outa, 1e-6)
    dst[oy:oy + h, ox:ox + w] = np.dstack([outc, outa])

devc = dev[y0:y1, x0:x1]
dh, dw = devc.shape[:2]
floor_y = PADT + dh  # canvas y of the device's base

# contact shadow
sh = np.zeros((ch, cw), np.float32)
cx = PADX + dw * 0.52
eh = Image.new("L", (cw, ch), 0)
ImageDraw.Draw(eh).ellipse((cx - dw * 0.62, floor_y - 18 * S, cx + dw * 0.62, floor_y + 22 * S), fill=255)
sh = np.asarray(eh.filter(ImageFilter.GaussianBlur(16 * S))).astype(np.float32) / 255 * 0.75
tight = Image.new("L", (cw, ch), 0)
ImageDraw.Draw(tight).ellipse((cx - dw * 0.47, floor_y - 7 * S, cx + dw * 0.47, floor_y + 6 * S), fill=255)
sh = np.maximum(sh, np.asarray(tight.filter(ImageFilter.GaussianBlur(4 * S))).astype(np.float32) / 255 * 0.9)
canvas[..., :3] = hexc("#01100D")
canvas[..., 3] = sh

# reflection: flipped, fading, slightly blurred
refl = devc[::-1].copy()
fade = np.clip(1 - np.arange(dh) / (190 * S), 0, 1) ** 1.6
refl[..., 3] *= fade[:, None] * 0.22
refl_img = Image.fromarray((np.clip(refl, 0, 1) * 255).astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(1.5 * S))
refl = np.asarray(refl_img).astype(np.float32) / 255
rh = min(dh, ch - floor_y)
over(canvas, refl[:rh], PADX, floor_y)

# light-bar bloom (behind + around the device top)
bloom = np.zeros((ch, cw, 3), np.float32)
barc = (spectrum * bar[..., None])[y0:y1, x0:x1]
bloom[PADT:PADT + dh, PADX:PADX + dw] = barc
bl = np.dstack([ndimage.gaussian_filter(bloom[..., i], 26 * S) for i in range(3)]) * 6.0
bl_a = np.clip(bl.max(2), 0, 0.45)
bl_c = bl / np.maximum(bl.max(2, keepdims=True), 1e-6)
over(canvas, np.dstack([bl_c, bl_a]), 0, 0)

over(canvas, devc, PADX, PADT)

# tight bloom on top of the bar itself
bl2 = np.dstack([ndimage.gaussian_filter(bloom[..., i], 5 * S) for i in range(3)]) * 2.2
bl2_a = np.clip(bl2.max(2), 0, 0.35)
bl2_c = np.clip(bl2 / np.maximum(bl2.max(2, keepdims=True), 1e-6) * 0.85 + 0.15, 0, 1)
over(canvas, np.dstack([bl2_c, bl2_a]), 0, 0)

Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT)
print("canvas", cw, ch, "device", dw, dh, "pad", PADX, PADT, "floor_y", floor_y)
