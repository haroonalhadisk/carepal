"""Firework burst + rising trail for the poster, 2x (2160x2700), transparent."""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]
S = 2
W, H = 1080 * S, 1350 * S
CX, CY = 790 * S, 370 * S          # burst centre
MX, MY = 790 * S, 880 * S          # midnight point on the wave
rnd = random.Random(2027)

stops = [(255, 122, 77), (255, 194, 61), (126, 214, 138), (43, 195, 174), (59, 181, 230)]
def spectrum(u):
    u = min(max(u, 0.0), 1.0)
    seq = stops
    p = u * (len(seq) - 1)
    i = int(p); f = p - i
    a, b = seq[i], seq[min(i + 1, len(seq) - 1)]
    return tuple(int(a[k] + (b[k] - a[k]) * f) for k in range(3))

dots = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(dots)

def dot(x, y, r, col, alpha):
    d.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(255 * alpha),))

# --- streaks: ballistic arcs, uneven lengths, drooping under gravity -------
N = 46
for i in range(N):
    ang = (i / N) * 2 * math.pi + rnd.uniform(-0.05, 0.05)
    speed = rnd.uniform(0.72, 1.0)
    reach = 285 * S * speed
    g = 60 * S * rnd.uniform(0.8, 1.2)   # droop at the end of the arc
    col = spectrum(((ang + math.pi / 2) % (2 * math.pi)) / (2 * math.pi))
    steps = int(22 * speed) + 6
    for s in range(1, steps + 1):
        t = s / steps
        # decelerating outward motion
        r = reach * (1 - (1 - t) ** 1.7)
        x = CX + math.cos(ang) * r
        y = CY - math.sin(ang) * r + g * t ** 2.0
        if t < 0.18:
            continue
        size = (1.1 + 2.6 * t ** 2.2) * S
        alpha = 0.18 + 0.82 * t ** 1.6
        dot(x, y, size, col, alpha)
    # a few sparks falling off the tip
    for k in range(rnd.randint(0, 3)):
        x = CX + math.cos(ang) * reach + rnd.uniform(-6, 6) * S
        y = CY - math.sin(ang) * reach + g + rnd.uniform(14, 60) * S
        dot(x, y, rnd.uniform(1.0, 1.8) * S, col, rnd.uniform(0.35, 0.7))

# inner ring of short streaks (second break), dimmer
for i in range(28):
    ang = (i / 28) * 2 * math.pi + 0.11
    reach = 120 * S * rnd.uniform(0.8, 1.05)
    col = spectrum(((ang + math.pi / 2) % (2 * math.pi)) / (2 * math.pi))
    for s in range(4, 11):
        t = s / 10
        r = reach * (1 - (1 - t) ** 1.6)
        x = CX + math.cos(ang) * r
        y = CY - math.sin(ang) * r + 22 * S * t ** 2
        dot(x, y, (0.9 + 1.4 * t) * S, col, 0.15 + 0.5 * t)

# core
dot(CX, CY, 5 * S, (255, 255, 255), 1.0)

# --- rising trail from the midnight point to the burst --------------------
n = 52
for s in range(n):
    t = s / (n - 1)
    y = MY - 14 * S - (MY - 14 * S - (CY + 30 * S)) * t
    x = MX + math.sin(t * 9.0) * 2.2 * S * (1 - t)
    # coral near the chart, fading to white near the burst
    c0, c1 = (255, 122, 77), (255, 236, 214)
    col = tuple(int(c0[k] + (c1[k] - c0[k]) * t) for k in range(3))
    dot(x, y, (1.1 + 1.2 * (1 - t)) * S, col, 0.25 + 0.6 * (1 - abs(t - 0.35)))

# glow: blurred copy underneath
glow = dots.filter(ImageFilter.GaussianBlur(9 * S))
ga = np.asarray(glow).astype(np.float32)
ga[..., 3] *= 0.9
glow = Image.fromarray(ga.clip(0, 255).astype(np.uint8), "RGBA")
# soft light of the burst on the night sky
halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
hd = ImageDraw.Draw(halo)
hd.ellipse((CX - 260 * S, CY - 260 * S, CX + 260 * S, CY + 260 * S), fill=(120, 200, 170, 26))
halo = halo.filter(ImageFilter.GaussianBlur(120 * S))

out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
out.alpha_composite(halo)
out.alpha_composite(glow)
out.alpha_composite(dots)
out.save(OUT)
