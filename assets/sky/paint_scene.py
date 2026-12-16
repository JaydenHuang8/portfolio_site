"""Procedurally painted city-sky backgrounds (original art).
Same geometry for every time of day so they crossfade cleanly.
Usage: python3 paint_scene.py <day|golden|sunset|night> out.png
"""
import sys, math
import numpy as np
import cairocffi as cairo
import cv2

W, H = 1920, 1080
SCENE, OUT = sys.argv[1], sys.argv[2]
geo = np.random.default_rng(42)          # shared geometry
rng = np.random.default_rng({"day": 1, "golden": 2, "sunset": 3, "night": 4}[SCENE])  # brush jitter

S = {
    "day": dict(
        sky=[(0, (30, 78, 166)), (.35, (58, 128, 210)), (.66, (134, 190, 236)), (.84, (206, 226, 240)), (1, (240, 230, 214))],
        sun=(1820, -60), below=False,
        cloud=[(0, (112, 128, 178)), (.32, (168, 182, 218)), (.6, (226, 232, 246)), (.85, (248, 248, 244)), (1, (255, 240, 214))],
        rim=(255, 252, 240), far=(126, 152, 190), near=(44, 62, 100), edge=(150, 176, 214),
        win=(170, 200, 235), win_a=.22, lit=0.0, pole=(24, 32, 56), glow=(255, 248, 235), glow_r=520, glow_k=.30, stars=0, moon=None,
    ),
    "golden": dict(
        sky=[(0, (46, 86, 160)), (.3, (92, 136, 196)), (.58, (190, 186, 190)), (.8, (246, 196, 140)), (1, (255, 178, 104))],
        sun=(1560, 820), below=False,
        cloud=[(0, (104, 98, 140)), (.3, (168, 146, 168)), (.58, (232, 186, 164)), (.82, (255, 214, 160)), (1, (255, 238, 196))],
        rim=(255, 226, 160), far=(150, 130, 150), near=(58, 50, 82), edge=(255, 186, 120),
        win=(255, 196, 120), win_a=.5, lit=.06, pole=(36, 28, 44), glow=(255, 214, 150), glow_r=640, glow_k=.40, stars=0, moon=None,
    ),
    "sunset": dict(
        sky=[(0, (34, 34, 92)), (.3, (88, 58, 132)), (.55, (178, 86, 136)), (.76, (240, 120, 112)), (.9, (255, 162, 98)), (1, (255, 204, 130))],
        sun=(980, 1200), below=True,
        cloud=[(0, (64, 44, 96)), (.3, (120, 64, 124)), (.58, (214, 100, 126)), (.82, (255, 152, 116)), (1, (255, 212, 150))],
        rim=(255, 206, 150), far=(110, 72, 122), near=(34, 24, 56), edge=(240, 130, 110),
        win=(255, 206, 120), win_a=.9, lit=.25, pole=(18, 12, 30), glow=(255, 170, 120), glow_r=700, glow_k=.35, stars=60, moon=None,
    ),
    "night": dict(
        sky=[(0, (6, 8, 26)), (.35, (14, 20, 56)), (.7, (30, 34, 84)), (.9, (58, 50, 108)), (1, (92, 70, 120))],
        sun=(380, 160), below=False,
        cloud=[(0, (16, 18, 42)), (.35, (30, 34, 70)), (.65, (56, 62, 112)), (.88, (84, 94, 148)), (1, (130, 142, 194))],
        rim=(176, 188, 230), far=(36, 36, 76), near=(12, 12, 32), edge=None,
        win=(255, 206, 120), win_a=.95, lit=.5, pole=(4, 4, 14), glow=(150, 170, 230), glow_r=300, glow_k=.22, stars=420, moon=(380, 160, 34),
    ),
}[SCENE]


def ramp(stops, t):
    t = min(max(t, 0.0), 1.0)
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0 + 1e-9)
            return tuple(c0[i] + (c1[i] - c0[i]) * u for i in range(3))
    return stops[-1][1]


def jit(c, s):
    return tuple(min(255, max(0, v + rng.normal(0, s))) for v in c)


surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
ctx.set_line_cap(cairo.LINE_CAP_ROUND)


def rgb(c, a=None):
    if a is None:
        ctx.set_source_rgb(*(v / 255 for v in c))
    else:
        ctx.set_source_rgba(*(v / 255 for v in c), a)


def stroke(x, y, ang, length, width, col, a, bend=0.0):
    dx, dy = math.cos(ang) * length / 2, math.sin(ang) * length / 2
    nx, ny = -math.sin(ang), math.cos(ang)
    rgb(col, a)
    ctx.set_line_width(width)
    ctx.move_to(x - dx, y - dy)
    ctx.curve_to(x - dx / 3 + nx * bend, y - dy / 3 + ny * bend, x + dx / 3 + nx * bend, y + dy / 3 + ny * bend, x + dx, y + dy)
    ctx.stroke()


# ---------- shared geometry ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
noise = cv2.resize(cv2.GaussianBlur(geo.random((H // 8, W // 8)).astype(np.float32), (0, 0), 2), (W, H))
noise = (noise - noise.mean()) / (noise.std() + 1e-6)


def cumulus(cx, base_y, width, height):
    puffs = []
    for l in range(7):
        t = l / 6
        y = base_y - t * height
        w = width * (1 - 0.52 * t) * (0.85 + 0.25 * geo.random())
        n = max(2, int(7 * (1 - t)) + 2)
        for k in range(n):
            puffs.append((cx + (k / (n - 1) - 0.5) * w + geo.normal(0, w * 0.05), y,
                          width * 0.12 * (1 - 0.35 * t) * (0.7 + 0.6 * geo.random())))
    return puffs


def stratus(cx, cy, width, thick):
    n = int(width / (thick * 0.9)) + 2
    out = []
    for k in range(n):
        t = k / (n - 1)
        taper = math.sin(math.pi * t) ** 0.6
        out.append((cx + (t - 0.5) * width, cy + geo.normal(0, thick * 0.25) - taper * thick * 0.4,
                    thick * (0.45 + 0.8 * taper) * geo.uniform(0.8, 1.15)))
    return out


CLOUDS = [  # (puffs, base_y, flat, density)
    (cumulus(1380, 650, 720, 420), 650, .35, 1.3),
    (cumulus(420, 520, 330, 150), 520, .35, 1.2),
    (stratus(600, 290, 600, 26), 306, .9, 1.1),
    (cumulus(800, 760, 420, 90), 760, .35, 1.1),
    (stratus(960, 820, 1900, 22), 834, .9, 1.0),
]
CLOUD_MASKS = []
for puffs, base_y, flat, dens in CLOUDS:
    m = np.zeros((H, W), np.float32)
    for (x, y, r) in puffs:
        m = np.maximum(m, (np.sqrt((xx - x) ** 2 + (yy - y) ** 2) < r * (1 + 0.07 * noise)).astype(np.float32))
    m[yy > base_y + flat * 30] = 0
    small = cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    blur = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (W, H))
    CLOUD_MASKS.append((m, blur, base_y, dens))

STAR_GEO = [(geo.uniform(0, W), geo.beta(1.2, 3.2) * H * 0.62, geo.choice([.7, 1., 1.4, 2.], p=[.5, .3, .15, .05]), geo.uniform(.3, 1)) for _ in range(420)]


def make_buildings(base, hmin, hmax, wr, detail):
    out, x = [], -20
    while x < W + 20:
        w, h = geo.uniform(*wr), geo.uniform(hmin, hmax)
        b = dict(x=x, w=w, h=h, base=base)
        if detail:
            b["setback"] = geo.random() < .35 and w > 60
            b["tank"] = geo.random() < .3
            b["antenna"] = geo.random() < .35
            b["ac"] = [(geo.uniform(0, max(w - 12, 1)), geo.uniform(5, 10)) for _ in range(geo.integers(0, 3))]
            cols, rows = max(1, int((w - 8) / 11)), max(1, int((h - 14) / 15))
            b["win"] = [(c, r, geo.random()) for c in range(cols) for r in range(rows) if geo.random() < .8]
        out.append(b)
        x += w + geo.uniform(-6, 4)
    return out


FAR = make_buildings(H - 110, 80, 190, (40, 120), False)
NEAR = make_buildings(H - 24, 60, 290, (36, 110), True)

# ---------- paint ----------
g = cairo.LinearGradient(0, 0, 0, H)
for t, c in S["sky"]:
    g.add_color_stop_rgb(t, *(v / 255 for v in c))
ctx.set_source(g)
ctx.paint()

for _ in range(23000):
    x, y = rng.uniform(-40, W + 40), rng.uniform(-20, H)
    stroke(x, y, rng.normal(0, .1), rng.uniform(36, 130), rng.uniform(5, 18), jit(ramp(S["sky"], y / H), 6), rng.uniform(.15, .32), rng.normal(0, 4))

for i, (x, y, r, a) in enumerate(STAR_GEO[:S["stars"]]):
    rgb((255, 248, 236), a)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()

if S["moon"]:
    mx, my, mr = S["moon"]
    rg = cairo.RadialGradient(mx, my, mr, mx, my, mr * 6)
    rg.add_color_stop_rgba(0, 200 / 255, 212 / 255, 245 / 255, .35)
    rg.add_color_stop_rgba(1, 200 / 255, 212 / 255, 245 / 255, 0)
    ctx.set_source(rg); ctx.arc(mx, my, mr * 6, 0, 2 * math.pi); ctx.fill()
    rgb((246, 242, 226))
    ctx.arc(mx, my, mr, 0, 2 * math.pi)
    ctx.fill()
    for _ in range(120):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(0, mr * .8)
        stroke(mx + math.cos(a) * d, my + math.sin(a) * d, rng.uniform(0, 3), rng.uniform(4, 10), rng.uniform(2, 5), jit((222, 220, 210), 8), .35)

sx, sy = S["sun"]
for m, blur, base_y, dens in CLOUD_MASKS:
    gy, gx = np.gradient(blur)
    ys, xs = np.nonzero(m)
    top_y = ys.min()
    samples = []
    for i in rng.integers(0, len(xs), int(len(xs) / 20 * dens)):
        x, y = xs[i] + rng.uniform(-2, 2), ys[i] + rng.uniform(-2, 2)
        ix, iy = int(x) % W, int(y) % H
        nx, ny = -gx[iy, ix], -gy[iy, ix]
        nl = math.hypot(nx, ny) + 1e-6
        nx, ny = nx / nl, ny / nl
        lx, ly = sx - x, sy - y
        ll = math.hypot(lx, ly)
        lit = (nx * lx + ny * ly) / ll
        vert = (base_y - y) / max(base_y - top_y, 1)
        if S["below"]:
            vert = 1 - vert
        edge = blur[iy, ix]
        v = .30 + .30 * lit + .36 * vert + rng.normal(0, .05)
        samples.append((v, x, y, nx, ny, edge, lit))
    samples.sort(key=lambda s: s[0])
    for v, x, y, nx, ny, edge, lit in samples:
        ang = math.atan2(nx, -ny) + rng.normal(0, .35)
        ln = rng.uniform(6, 14) if edge < .5 else rng.uniform(10, 26)
        stroke(x, y, ang, ln, rng.uniform(3, 8), jit(ramp(S["cloud"], v), 5), min(.95, .65 * min(1, .25 + edge * 1.6)), rng.normal(0, 3))
    # crisp rim light on the lit side
    for v, x, y, nx, ny, edge, lit in samples[::3]:
        if .15 < edge < .55 and lit > .35:
            stroke(x, y, math.atan2(nx, -ny), rng.uniform(5, 12), rng.uniform(1.5, 3.5), jit(S["rim"], 4), .7)


def draw_row(rows, col, edge, detail):
    for b in rows:
        x, w, h, base = b["x"], b["w"], b["h"], b["base"]
        top = base - h
        c = jit(col, 2)
        rgb(c)
        if detail and b["setback"]:
            ctx.rectangle(x, top + 26, w, h + 200); ctx.fill()
            ctx.rectangle(x + w * .18, top, w * .64, 30); ctx.fill()
        else:
            ctx.rectangle(x, top, w + 1, h + 200); ctx.fill()
        for _ in range(int(w * h / 260)):
            stroke(x + rng.uniform(1, w - 1), base - rng.uniform(0, h), math.pi / 2 + rng.normal(0, .04), rng.uniform(8, 26), rng.uniform(2, 5), jit(col, 7), .35)
        if not detail:
            continue
        ctx.set_line_width(1.6)
        if b["antenna"]:
            rgb(c); ctx.move_to(x + w * .7, top); ctx.line_to(x + w * .7, top - 34); ctx.stroke()
            ctx.move_to(x + w * .7 - 6, top - 22); ctx.line_to(x + w * .7 + 6, top - 22); ctx.stroke()
        if b["tank"]:
            tx = x + w * .25
            rgb(c); ctx.rectangle(tx, top - 16, 14, 16); ctx.fill()
            ctx.move_to(tx - 2, top - 16); ctx.line_to(tx + 7, top - 24); ctx.line_to(tx + 16, top - 16); ctx.fill()
        for ax, ah in b["ac"]:
            rgb(c); ctx.rectangle(x + ax, top - ah, 12, ah); ctx.fill()
        if edge is not None:  # light catching the sun-facing edge
            lx = x if sx < x + w / 2 else x + w - 3
            rgb(edge, .55); ctx.rectangle(lx, top + (26 if b["setback"] else 0), 3, h); ctx.fill()
            rgb(edge, .35); ctx.rectangle(x, top + (26 if b["setback"] else 0), w, 2.5); ctx.fill()
        y0 = top + (36 if b["setback"] else 10)
        for cc, rr, rv in b["win"]:
            wx, wy = x + 6 + cc * 11, y0 + rr * 15
            if wy > base - 8:
                continue
            if rv < S["lit"]:
                rgb(jit(S["win"], 10), S["win_a"] * (.6 + .4 * rv / max(S["lit"], 1e-3)))
            else:
                rgb((90, 110, 150) if SCENE == "day" else c, .18 if SCENE == "day" else .0)
            ctx.rectangle(wx, wy, 5, 7); ctx.fill()


draw_row(FAR, S["far"], None, False)
draw_row(NEAR, S["near"], S["edge"], True)

# power pole + wires (shared geometry, constant)
px = 1700
rgb(S["pole"])
ctx.set_line_width(10); ctx.move_to(px, 430); ctx.line_to(px, H); ctx.stroke()
ctx.set_line_width(7)
for yb, half in [(452, 80), (500, 62)]:
    ctx.move_to(px - half, yb); ctx.line_to(px + half, yb); ctx.stroke()
ctx.set_line_width(1.8)
for (y0, xe, sag) in [(452, px - 80, 140), (452, px + 80, 80), (500, px - 62, 160), (500, px + 62, 90)]:
    if xe < px:
        ctx.move_to(-20, y0 + 50); ctx.curve_to(480, y0 + sag + 70, 1080, y0 + sag, xe, y0)
    else:
        ctx.move_to(xe, y0); ctx.curve_to(xe + 70, y0 + sag * .6, W - 40, y0 + sag * .6, W + 20, y0 + sag * .4)
    ctx.stroke()

surf.flush()
img = np.ndarray((H, W, 4), np.uint8, surf.get_data())[:, :, :3].copy()

small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
bright = cv2.subtract(small, np.full_like(small, 205 if SCENE == "day" else 170))
img = cv2.addWeighted(img, 1.0, cv2.resize(cv2.GaussianBlur(bright, (0, 0), 10), (W, H)), .8, 0)
d = np.sqrt((xx - sx) ** 2 + (yy - min(sy, H)) ** 2)
glow = np.exp(-(d / S["glow_r"]) ** 2)
gc = np.array(S["glow"][::-1], np.float32)
img = np.clip(img.astype(np.float32) + glow[..., None] * gc * S["glow_k"], 0, 255)
grain = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .8) * 6
img = np.clip(img + grain[..., None], 0, 255).astype(np.uint8)
cv2.imwrite(OUT, img)
print("wrote", OUT)
