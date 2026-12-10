# Brain Glitch - prosedurel renkli sahneler (her cagri rastgele farkli cizilir)
import math

import cairocffi as cairo

from .core import (W, H, new_ctx, surf_to_bgr, col, vgrad, circle, ellipse,
                   ellipse_path, poly, glow, star)

VIVID = ["#E63946", "#FFB703", "#FB8500", "#2A9D8F", "#3A86FF", "#8338EC",
         "#FF006E", "#06D6A0", "#FFD60A", "#EF476F", "#118AB2", "#F72585"]


# ---------------------------------------------------------------- yardimcilar
def shade(c, k):
    c = c.lstrip("#")
    return "#" + "".join(f"{min(255, int(int(c[i:i + 2], 16) * k)):02X}" for i in (0, 2, 4))


def cloud(ctx, x, y, s, c="#FFFFFF", a=0.95):
    for dx, dy, r in [(-1.0, 0.1, 0.5), (-0.45, -0.3, 0.68), (0.25, -0.38, 0.62),
                      (0.85, 0.0, 0.5), (0.0, 0.12, 0.6)]:
        circle(ctx, x + dx * s, y + dy * s, r * s, c, a)


def ridge(rng, base, amp, n, x0=-60, x1=W + 60):
    pts = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        peak = (i % 2 == 0)
        y = base - (amp * rng.uniform(0.6, 1.0) if peak else amp * rng.uniform(0.15, 0.45))
        pts.append((x + rng.uniform(-25, 25), y))
    return pts


def fill_ridge(ctx, pts, bottom, c, a=1.0):
    poly(ctx, pts + [(pts[-1][0], bottom), (pts[0][0], bottom)], c, a)


def ridge_path(ctx, pts, bottom):
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.line_to(pts[-1][0], bottom)
    ctx.line_to(pts[0][0], bottom)
    ctx.close_path()


def hot_air_balloon(ctx, x, y, r, colors, stripes=8):
    ctx.save()
    ctx.new_path()
    ctx.move_to(x - r, y)
    ctx.arc(x, y, r, math.pi, 2 * math.pi)
    ctx.curve_to(x + r, y + r * 0.65, x + r * 0.45, y + r * 1.0, x + r * 0.3, y + r * 1.25)
    ctx.line_to(x - r * 0.3, y + r * 1.25)
    ctx.curve_to(x - r * 0.45, y + r * 1.0, x - r, y + r * 0.65, x - r, y)
    ctx.close_path()
    ctx.clip()
    sw = 2 * r / stripes
    for i in range(stripes):
        ctx.rectangle(x - r + i * sw, y - r - 2, sw + 1, r * 2.4)
        col(ctx, colors[i % len(colors)])
        ctx.fill()
    glow(ctx, x - r * 0.35, y - r * 0.35, r * 0.7, "#FFFFFF", 0.22)
    ctx.restore()
    ctx.set_line_width(max(2, r * 0.03))
    col(ctx, "#3D2B1F")
    for s in (-1, 1):
        ctx.move_to(x + s * r * 0.28, y + r * 1.25)
        ctx.line_to(x + s * r * 0.17, y + r * 1.5)
        ctx.stroke()
    ctx.rectangle(x - r * 0.19, y + r * 1.5, r * 0.38, r * 0.28)
    col(ctx, "#8B5A2B")
    ctx.fill()


def palm(ctx, rng, bx, by, tx, ty, leaf="#2BA84A", trunk="#8B5A2B"):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(38)
    col(ctx, trunk)
    ctx.new_path()
    ctx.move_to(bx, by)
    ctx.curve_to(bx + (tx - bx) * 0.15, by - (by - ty) * 0.45,
                 tx + (bx - tx) * 0.25, ty + (by - ty) * 0.25, tx, ty)
    ctx.stroke()
    angs = ([-math.pi + 0.12 + k * 0.32 for k in range(4)] +
            [-0.12 - k * 0.32 for k in range(4)] + [-math.pi / 2 - 0.25, -math.pi / 2 + 0.25])
    for ang in angs:
        ang += rng.uniform(-0.07, 0.07)
        L = rng.uniform(230, 310)
        ex = tx + math.cos(ang) * L
        ey = ty + math.sin(ang) * L * 0.4 + L * 0.38
        cx_, cy_ = tx + math.cos(ang) * L * 0.5, ty + math.sin(ang) * L * 0.5 - 55
        nx, ny = -math.sin(ang) * 30, math.cos(ang) * 30
        ctx.new_path()
        ctx.move_to(tx, ty)
        ctx.curve_to(cx_ - nx, cy_ - ny, cx_ - nx, cy_ - ny, ex, ey)
        ctx.curve_to(cx_ + nx, cy_ + ny, cx_ + nx, cy_ + ny, tx, ty + 6)
        ctx.close_path()
        col(ctx, leaf)
        ctx.fill()
    for dx, dy in [(-16, 14), (14, 16), (0, 30)]:
        circle(ctx, tx + dx, ty + dy, 19, "#5C3D1E")


def umbrella(ctx, x, y, r, c1, c2):
    cy = y - r * 0.75
    ctx.set_line_width(12)
    col(ctx, "#6B4226")
    ctx.move_to(x, cy - r * 0.5)
    ctx.line_to(x + r * 0.12, y + r * 0.7)
    ctx.stroke()
    ctx.save()
    ctx.new_path()
    ctx.move_to(x - r, cy)
    ctx.save()
    ctx.translate(x, cy)
    ctx.scale(r, r * 0.6)
    ctx.arc(0, 0, 1, math.pi, 2 * math.pi)
    ctx.restore()
    for i in range(6, -1, -1):
        px = x - r + 2 * r * i / 6
        ctx.line_to(px, cy)
    ctx.close_path()
    ctx.clip_preserve()
    col(ctx, c1)
    ctx.fill()
    apex = (x, cy - r * 1.6)
    n = 6
    for i in range(1, n, 2):
        poly(ctx, [apex, (x - r + 2 * r * i / n, cy + 5), (x - r + 2 * r * (i + 1) / n, cy + 5)], c2)
    ctx.restore()
    for i in range(6):
        px = x - r + 2 * r * (i + 0.5) / 6
        ctx.new_path()
        ctx.arc(px, cy, r / 6, 0, math.pi)
        col(ctx, c1 if i % 2 == 0 else c2)
        ctx.fill()


def pine(ctx, x, base, h, c="#1B4332"):
    w = h * 0.42
    for k in range(3):
        top = base - h + k * h * 0.22
        bot = base - h * 0.25 + k * h * 0.12
        ww = w * (0.6 + k * 0.25)
        poly(ctx, [(x, top), (x - ww, bot), (x + ww, bot)], c)
    ctx.rectangle(x - 5, base - h * 0.15, 10, h * 0.15)
    col(ctx, "#5C3D1E")
    ctx.fill()


# ---------------------------------------------------------------- 1) sahil gun batimi
SUNSET_SKIES = [
    [(0, "#2B1B6B"), (0.45, "#E8457A"), (0.75, "#FF8C42"), (1, "#FFD23F")],
    [(0, "#03045E"), (0.4, "#7209B7"), (0.75, "#F72585"), (1, "#FFB703")],
    [(0, "#1D3557"), (0.5, "#E76F51"), (0.8, "#F4A261"), (1, "#FFE66D")],
]


def beach(rng):
    surf, ctx = new_ctx()
    yh = int(H * rng.uniform(0.56, 0.6))
    vgrad(ctx, 0, yh, rng.choice(SUNSET_SKIES))
    sx = W / 2 + rng.uniform(-120, 120)
    sr = rng.uniform(190, 250)
    sun_c = rng.choice(["#FFD23F", "#FFE14D", "#FFB703"])
    glow(ctx, sx, yh, sr * 2.0, "#FFE66D", 0.5)
    circle(ctx, sx, yh, sr, sun_c)
    for _ in range(rng.randint(3, 6)):
        cloud(ctx, rng.uniform(80, W - 80), rng.uniform(180, yh - 380), rng.uniform(55, 110),
              rng.choice(["#FFFFFF", "#FFC8DD", "#FFE5EC"]), 0.92)
    ys = int(H * 0.79)
    vgrad(ctx, yh, ys, [(0, rng.choice(["#1FB5C9", "#00B4D8", "#2A9D8F"])), (1, "#0A4F6E")])
    n = 14
    for k in range(n):
        y = yh + 14 + k * ((ys - yh - 30) / n)
        w = sr * 1.7 * (1 - k / (n + 2)) * rng.uniform(0.75, 1.1)
        ctx.rectangle(sx - w / 2, y, w, 9)
        col(ctx, sun_c, 0.95)
        ctx.fill()
    # kum + kopuk
    ctx.new_path()
    ctx.move_to(0, ys)
    for i in range(9):
        x0 = W * i / 8
        ctx.curve_to(x0 + 40, ys - 30, x0 + 95, ys + 30, x0 + W / 8, ys)
    ctx.line_to(W, H)
    ctx.line_to(0, H)
    ctx.close_path()
    col(ctx, rng.choice(["#F6C667", "#F4D58D", "#FFD8A8"]))
    ctx.fill_preserve()
    ctx.set_line_width(10)
    col(ctx, "#FFFFFF", 0.9)
    ctx.stroke()
    side = rng.choice([-1, 1])
    bx = W / 2 + side * rng.uniform(320, 420)
    palm(ctx, rng, bx, H * 0.95, bx - side * rng.uniform(30, 90), H * rng.uniform(0.47, 0.53),
         leaf=rng.choice(["#2BA84A", "#38B000", "#2D6A4F"]))
    if rng.random() < 0.85:
        cols = rng.sample(VIVID, 3)
        hot_air_balloon(ctx, W / 2 - side * rng.uniform(230, 360), H * rng.uniform(0.33, 0.45),
                        rng.uniform(80, 120), cols, stripes=rng.choice([6, 8, 10]))
    c1, c2 = rng.sample(["#E63946", "#FFFFFF", "#3A86FF", "#FFB703", "#06D6A0", "#FF006E"], 2)
    umbrella(ctx, W / 2 - side * rng.uniform(150, 320), H * 0.9, rng.uniform(170, 220), c1, c2)
    if rng.random() < 0.6:
        x, y, r = W / 2 + side * rng.uniform(40, 160), H * 0.92, 52
        for i, c in enumerate(rng.sample(VIVID, 3)):
            ctx.new_path()
            ctx.move_to(x, y)
            ctx.arc(x, y, r, i * 2 * math.pi / 3, (i + 1) * 2 * math.pi / 3)
            ctx.close_path()
            col(ctx, c)
            ctx.fill()
    return surf_to_bgr(surf), "beach sunset"


# ---------------------------------------------------------------- 2) dag ve gol
def mountain_lake(rng):
    surf, ctx = new_ctx()
    yh = int(H * 0.56)
    sky = rng.choice([
        [(0, "#4EA8DE"), (0.7, "#9BE7FF"), (1, "#FFD6A5")],
        [(0, "#5390D9"), (0.6, "#FFAFCC"), (1, "#FFC8DD")],
        [(0, "#48BFE3"), (1, "#E0FBFC")]])
    vgrad(ctx, 0, yh, sky)
    sx, sy = rng.uniform(W * 0.2, W * 0.8), H * rng.uniform(0.13, 0.2)
    glow(ctx, sx, sy, 230, "#FFF3B0", 0.6)
    circle(ctx, sx, sy, 85, "#FFE066")
    for _ in range(rng.randint(2, 4)):
        cloud(ctx, rng.uniform(80, W - 80), rng.uniform(H * 0.22, H * 0.36), rng.uniform(50, 90))
    layers = [
        (ridge(rng, yh, 520, 6), rng.choice(["#9381FF", "#B8B8FF", "#A06CD5"]), yh - 300),
        (ridge(rng, yh, 330, 8), rng.choice(["#5E60CE", "#4361EE", "#7400B8"]), yh - 200),
        (ridge(rng, yh, 140, 10), rng.choice(["#2D6A4F", "#40916C", "#1B998B"]), None),
    ]
    vgrad(ctx, yh, int(H * 0.84), [(0, "#48CAE4"), (1, "#0077B6")])
    # gol yansimasi
    ctx.save()
    ctx.rectangle(0, yh, W, H * 0.84 - yh)
    ctx.clip()
    ctx.translate(0, 2 * yh)
    ctx.scale(1, -1)
    for pts, c, _ in layers:
        fill_ridge(ctx, pts, yh + 2, c, 0.45)
    ctx.restore()
    for pts, c, snow in layers:
        fill_ridge(ctx, pts, yh + 2, c)
        if snow is not None:
            ctx.save()
            ridge_path(ctx, pts, yh)
            ctx.clip()
            ctx.rectangle(0, 0, W, snow)
            col(ctx, "#FFFFFF")
            ctx.fill()
            ctx.restore()
    x = -20
    while x < W + 20:
        pine(ctx, x, yh + 8, rng.uniform(60, 150), rng.choice(["#1B4332", "#081C15", "#2D6A4F"]))
        x += rng.uniform(35, 90)
    for k in range(5):
        y = yh + 60 + k * 70
        ctx.rectangle(rng.uniform(0, W * 0.6), y, rng.uniform(120, 360), 5)
        col(ctx, "#FFFFFF", 0.35)
        ctx.fill()
    if rng.random() < 0.8:
        cx, cy = rng.uniform(W * 0.25, W * 0.75), H * rng.uniform(0.7, 0.78)
        ctx.new_path()
        ctx.move_to(cx - 130, cy)
        ctx.curve_to(cx - 90, cy + 40, cx + 90, cy + 40, cx + 130, cy)
        ctx.close_path()
        col(ctx, rng.choice(["#D62828", "#F77F00", "#FFD60A"]))
        ctx.fill()
    vgrad(ctx, int(H * 0.84), H, [(0, "#52B788"), (1, "#2D6A4F")])
    for _ in range(140):
        circle(ctx, rng.uniform(0, W), rng.uniform(H * 0.85, H), rng.uniform(7, 15),
               rng.choice(["#E63946", "#FFD60A", "#FFFFFF", "#F72585", "#8338EC"]))
    return surf_to_bgr(surf), "mountain lake"


# ---------------------------------------------------------------- 3) gece sehri
def city(rng):
    surf, ctx = new_ctx()
    yh = int(H * 0.68)
    vgrad(ctx, 0, yh, rng.choice([
        [(0, "#0B1D51"), (0.55, "#7B2CBF"), (1, "#FF6D00")],
        [(0, "#03045E"), (0.5, "#C9184A"), (1, "#FFB703")],
        [(0, "#10002B"), (0.6, "#E0AAFF"), (1, "#FF9E00")]]))
    for _ in range(110):
        circle(ctx, rng.uniform(0, W), rng.uniform(0, yh * 0.55), rng.uniform(1.5, 4), "#FFFFFF",
               rng.uniform(0.5, 1))
    mx, my = rng.uniform(W * 0.15, W * 0.85), rng.uniform(H * 0.1, H * 0.2)
    glow(ctx, mx, my, 200, "#FFF1C1", 0.45)
    circle(ctx, mx, my, 80, "#FFF1C1")
    x = -20
    while x < W:
        w, h = rng.uniform(80, 150), rng.uniform(300, 700)
        ctx.rectangle(x, yh - h, w, h)
        col(ctx, "#3C096C", 0.85)
        ctx.fill()
        x += w + rng.uniform(-10, 10)
    x = -30
    while x < W:
        w, h = rng.uniform(120, 210), rng.uniform(220, 560)
        c = rng.choice(VIVID)
        ctx.rectangle(x, yh - h, w, h)
        col(ctx, c)
        ctx.fill()
        if rng.random() < 0.35:
            poly(ctx, [(x, yh - h), (x + w / 2, yh - h - rng.uniform(60, 140)), (x + w, yh - h)], c)
        ww, wh = 22, 30
        cols = max(1, int((w - 24) // 40))
        rows = int((h - 40) // 52)
        for r_ in range(rows):
            for c_ in range(cols):
                lit = rng.random() < 0.55
                ctx.rectangle(x + 16 + c_ * 40, yh - h + 26 + r_ * 52, ww, wh)
                col(ctx, "#FFE066" if lit else "#1B1B3A", 1 if lit else 0.55)
                ctx.fill()
        x += w + rng.uniform(4, 18)
    vgrad(ctx, yh, H, [(0, "#1D3557"), (1, "#0B132B")])
    ctx.rectangle(0, H * 0.8, W, H * 0.1)
    col(ctx, "#22223B")
    ctx.fill()
    for i in range(8):
        ctx.rectangle(i * 150 + 20, H * 0.845, 80, 10)
        col(ctx, "#FFD60A")
        ctx.fill()
    for _ in range(rng.randint(1, 2)):
        cx, cy = rng.uniform(120, W - 260), H * 0.8 + rng.choice([-10, 60])
        c = rng.choice(["#E63946", "#3A86FF", "#FFB703", "#06D6A0"])
        ctx.rectangle(cx, cy - 50, 240, 55)
        col(ctx, c)
        ctx.fill()
        poly(ctx, [(cx + 50, cy - 50), (cx + 80, cy - 95), (cx + 170, cy - 95), (cx + 200, cy - 50)], c)
        for wx in (cx + 55, cx + 185):
            circle(ctx, wx, cy + 8, 24, "#111111")
        glow(ctx, cx + 240, cy - 25, 70, "#FFF3B0", 0.7)
    for _ in range(4):
        ctx.rectangle(rng.uniform(0, W), yh + rng.uniform(20, 120), rng.uniform(60, 200), 6)
        col(ctx, rng.choice(VIVID), 0.6)
        ctx.fill()
    return surf_to_bgr(surf), "city at night"


# ---------------------------------------------------------------- 4) balon festivali
def balloon_festival(rng):
    surf, ctx = new_ctx()
    vgrad(ctx, 0, H, [(0, "#4CC9F0"), (0.6, "#BDE0FE"), (1, "#E0FBFC")])
    sx = rng.uniform(W * 0.15, W * 0.85)
    glow(ctx, sx, H * 0.12, 220, "#FFF3B0", 0.7)
    circle(ctx, sx, H * 0.12, 80, "#FFD60A")
    for _ in range(rng.randint(3, 6)):
        cloud(ctx, rng.uniform(60, W - 60), rng.uniform(H * 0.15, H * 0.5), rng.uniform(50, 100))
    greens = rng.sample(["#95D5B2", "#74C69D", "#52B788", "#40916C", "#2D6A4F", "#1B998B"], 3)
    greens.sort(key=lambda c: -sum(int(c[i:i + 2], 16) for i in (1, 3, 5)))
    bases = [H * 0.66, H * 0.74, H * 0.84]
    for k, (base, c) in enumerate(zip(bases, greens)):
        ph, amp, fr = rng.uniform(0, 6.28), rng.uniform(40, 90), rng.uniform(0.004, 0.008)
        ctx.new_path()
        ctx.move_to(0, H)
        for i in range(0, W + 21, 20):
            ctx.line_to(i, base + amp * math.sin(i * fr + ph))
        ctx.line_to(W, H)
        ctx.close_path()
        col(ctx, c)
        if k == 2:
            ctx.save()
            ctx.clip_preserve()
            ctx.fill()
            for j in range(10):
                ctx.rectangle(-200 + j * 160, H * 0.78, 80, H * 0.3)
                col(ctx, rng.choice(["#F9C74F", "#90BE6D", "#F9844A"]), 0.85)
                ctx.fill()
            ctx.restore()
        else:
            ctx.fill()
    n = rng.randint(4, 7)
    spots = []
    for _ in range(n * 10):
        if len(spots) >= n:
            break
        r = rng.uniform(70, 190)
        x, y = rng.uniform(r + 10, W - r - 10), rng.uniform(H * 0.2, H * 0.62)
        if all(math.hypot(x - a, y - b) > (r + rr) * 1.05 for a, b, rr in spots):
            spots.append((x, y, r))
    spots.sort(key=lambda s: s[2])
    for x, y, r in spots:
        hot_air_balloon(ctx, x, y, r, rng.sample(VIVID, rng.randint(2, 4)),
                        stripes=rng.choice([6, 8, 10, 12]))
    return surf_to_bgr(surf), "hot air balloons"


# ---------------------------------------------------------------- 5) lale tarlasi
def tulip_field(rng):
    surf, ctx = new_ctx()
    yh = int(H * 0.5)
    vgrad(ctx, 0, yh, [(0, "#48CAE4"), (1, "#CAF0F8")])
    sx = rng.uniform(W * 0.1, W * 0.9)
    glow(ctx, sx, H * 0.12, 200, "#FFF3B0", 0.7)
    circle(ctx, sx, H * 0.12, 75, "#FFD60A")
    for _ in range(rng.randint(2, 5)):
        cloud(ctx, rng.uniform(60, W - 60), rng.uniform(H * 0.14, H * 0.32), rng.uniform(45, 85))
    # yel degirmeni
    wx = rng.choice([rng.uniform(W * 0.15, W * 0.32), rng.uniform(W * 0.68, W * 0.85)])
    poly(ctx, [(wx - 70, yh + 10), (wx - 40, yh - 300), (wx + 40, yh - 300), (wx + 70, yh + 10)],
         rng.choice(["#9C6644", "#BC4749", "#6D597A"]))
    poly(ctx, [(wx - 55, yh - 300), (wx, yh - 370), (wx + 55, yh - 300)], "#3D2B1F")
    ctx.rectangle(wx - 18, yh - 60, 36, 70)
    col(ctx, "#3D2B1F")
    ctx.fill()
    hub = (wx, yh - 310)
    ang0 = rng.uniform(0, math.pi / 2)
    for k in range(4):
        a = ang0 + k * math.pi / 2
        ctx.save()
        ctx.translate(*hub)
        ctx.rotate(a)
        ctx.rectangle(10, -26, 260, 52)
        col(ctx, "#FFFFFF")
        ctx.fill()
        ctx.rectangle(0, -5, 270, 10)
        col(ctx, "#5C3D1E")
        ctx.fill()
        ctx.restore()
    circle(ctx, *hub, 14, "#3D2B1F")
    ctx.rectangle(0, yh - 18, W, 30)
    col(ctx, "#2D6A4F")
    ctx.fill()
    vp = (W / 2 + rng.uniform(-150, 150), yh - 10)
    colors = ["#E63946", "#FFD60A", "#FF70A6", "#7B2CBF", "#FB8500", "#FFFFFF", "#F72585"]
    rng.shuffle(colors)
    nb = rng.randint(9, 13)
    span = (-1600, W + 1600)
    edges = [span[0] + (span[1] - span[0]) * i / nb for i in range(nb + 1)]
    ctx.save()
    ctx.rectangle(0, yh + 6, W, H)
    ctx.clip()
    vgrad(ctx, yh, H, [(0, "#2D6A4F"), (1, "#40916C")])
    for i in range(nb):
        c = colors[i % len(colors)]
        a, b = edges[i], edges[i + 1]
        g = (b - a) * 0.18
        poly(ctx, [vp, (a + g, H + 40), (b - g, H + 40)], c)
    # yakindaki lale kafalari
    for t in [0.35, 0.5, 0.66, 0.82, 0.98]:
        y = vp[1] + (H - vp[1]) * t
        size = 8 + 46 * t
        for i in range(nb):
            c = colors[i % len(colors)]
            a, b = edges[i], edges[i + 1]
            g = (b - a) * 0.18
            xa = vp[0] + (a + g - vp[0]) * t
            xb = vp[0] + (b - g - vp[0]) * t
            k = max(1, int((xb - xa) / (size * 1.6)))
            for j in range(k):
                x = xa + (j + 0.5) * (xb - xa) / k
                if -60 < x < W + 60:
                    ctx.new_path()
                    ctx.move_to(x - size * 0.6, y - size * 0.2)
                    ctx.line_to(x - size * 0.6, y - size * 1.1)
                    ctx.line_to(x - size * 0.25, y - size * 0.7)
                    ctx.line_to(x, y - size * 1.25)
                    ctx.line_to(x + size * 0.25, y - size * 0.7)
                    ctx.line_to(x + size * 0.6, y - size * 1.1)
                    ctx.line_to(x + size * 0.6, y - size * 0.2)
                    ctx.curve_to(x + size * 0.6, y + size * 0.35, x - size * 0.6, y + size * 0.35,
                                 x - size * 0.6, y - size * 0.2)
                    col(ctx, shade(c, 0.78))
                    ctx.fill()
    ctx.restore()
    return surf_to_bgr(surf), "tulip field"


# ---------------------------------------------------------------- 6) su alti
def fish(ctx, x, y, s, body, d=1, stripe=None, fin=None):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(d, 1)
    poly(ctx, [(-s * 0.85, 0), (-s * 1.5, -s * 0.6), (-s * 1.4, 0), (-s * 1.5, s * 0.6)], fin or body)
    ellipse(ctx, 0, 0, s, s * 0.58, body)
    if stripe:
        ctx.save()
        ellipse_path(ctx, 0, 0, s, s * 0.58)
        ctx.clip()
        for sx_ in (-0.35, 0.25):
            ctx.rectangle(sx_ * s, -s, s * 0.2, 2 * s)
            col(ctx, stripe)
            ctx.fill()
        ctx.restore()
    circle(ctx, s * 0.55, -s * 0.12, s * 0.14, "#FFFFFF")
    circle(ctx, s * 0.58, -s * 0.12, s * 0.075, "#111111")
    ctx.restore()


def coral(ctx, rng, x, y, ang, length, width, c, depth=0):
    ex, ey = x + math.cos(ang) * length, y + math.sin(ang) * length
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(width)
    col(ctx, c)
    ctx.move_to(x, y)
    ctx.line_to(ex, ey)
    ctx.stroke()
    if depth < 3:
        for da in (-0.5, 0.45):
            coral(ctx, rng, ex, ey, ang + da + rng.uniform(-0.15, 0.15),
                  length * rng.uniform(0.6, 0.8), width * 0.72, c, depth + 1)


def underwater(rng):
    surf, ctx = new_ctx()
    vgrad(ctx, 0, H, rng.choice([
        [(0, "#48CAE4"), (0.5, "#0096C7"), (1, "#023E8A")],
        [(0, "#4CC9F0"), (0.6, "#4361EE"), (1, "#3A0CA3")]]))
    for _ in range(6):
        x = rng.uniform(-100, W)
        poly(ctx, [(x, 0), (x + 120, 0), (x + 420, H * 0.75), (x + 260, H * 0.75)], "#FFFFFF", 0.08)
    ys = H * 0.82
    ctx.new_path()
    ctx.move_to(0, ys)
    for i in range(7):
        ctx.curve_to(W * i / 6 + 60, ys - 40, W * i / 6 + 120, ys + 40, W * (i + 1) / 6, ys)
    ctx.line_to(W, H)
    ctx.line_to(0, H)
    ctx.close_path()
    col(ctx, "#E9C46A")
    ctx.fill()
    for _ in range(rng.randint(5, 8)):
        x = rng.uniform(20, W - 20)
        ctx.set_line_width(rng.uniform(16, 26))
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        col(ctx, rng.choice(["#2DC653", "#38B000", "#80B918"]))
        ctx.move_to(x, ys + 30)
        h = rng.uniform(250, 520)
        ctx.curve_to(x - 60, ys - h * 0.33, x + 60, ys - h * 0.66, x + rng.uniform(-40, 40), ys - h)
        ctx.stroke()
    for _ in range(rng.randint(3, 5)):
        coral(ctx, rng, rng.uniform(60, W - 60), ys + 30, -math.pi / 2 + rng.uniform(-0.3, 0.3),
              rng.uniform(110, 170), rng.uniform(28, 40),
              rng.choice(["#FF5D8F", "#FF9F1C", "#9B5DE5", "#F15BB5", "#FEE440"]))
    kinds = [("#FF7F11", "#FFFFFF", "#FF7F11"), ("#FFD60A", None, "#FFC300"),
             ("#3A86FF", None, "#FFD60A"), ("#F72585", None, "#B5179E"), ("#06D6A0", None, "#FFD60A")]
    for _ in range(rng.randint(6, 10)):
        body, stripe, fin = rng.choice(kinds)
        fish(ctx, rng.uniform(100, W - 100), rng.uniform(H * 0.2, H * 0.75), rng.uniform(45, 100),
             body, rng.choice([-1, 1]), stripe, fin)
    ctx.set_line_width(4)
    for _ in range(30):
        ctx.new_path()
        ctx.arc(rng.uniform(0, W), rng.uniform(0, H * 0.8), rng.uniform(6, 22), 0, 2 * math.pi)
        col(ctx, "#FFFFFF", 0.7)
        ctx.stroke()
    return surf_to_bgr(surf), "underwater reef"


# ---------------------------------------------------------------- 7) meyve tabagi
def fruit_bowl(rng):
    surf, ctx = new_ctx()
    wall = rng.choice([("#2EC4B6", "#CBF3F0"), ("#8338EC", "#C8B6FF"), ("#3A86FF", "#BDE0FE"),
                       ("#06D6A0", "#B9FBC0")])
    vgrad(ctx, 0, H * 0.62, [(0, wall[0]), (1, wall[1])])
    vgrad(ctx, H * 0.62, H, [(0, "#B5651D"), (1, "#7F4F24")])
    for i in range(7):
        ctx.rectangle(0, H * 0.64 + i * 95 + rng.uniform(-10, 10), W, 4)
        col(ctx, "#5C3D1E", 0.5)
        ctx.fill()
    cx, rim = W / 2, H * 0.66

    def apple(x, y, r):
        circle(ctx, x - r * 0.25, y, r * 0.8, "#D00000")
        circle(ctx, x + r * 0.25, y, r * 0.8, "#D00000")
        circle(ctx, x, y + r * 0.1, r * 0.85, "#E5383B")
        glow(ctx, x - r * 0.35, y - r * 0.3, r * 0.5, "#FFFFFF", 0.35)
        ctx.set_line_width(r * 0.1)
        col(ctx, "#5C3D1E")
        ctx.move_to(x, y - r * 0.6)
        ctx.line_to(x + r * 0.08, y - r * 1.05)
        ctx.stroke()
        ellipse(ctx, x + r * 0.32, y - r * 0.95, r * 0.3, r * 0.14, "#38B000", angle=-0.4)

    def orange(x, y, r):
        circle(ctx, x, y, r, "#FB8500")
        glow(ctx, x - r * 0.35, y - r * 0.35, r * 0.55, "#FFFFFF", 0.3)
        circle(ctx, x + r * 0.1, y - r * 0.8, r * 0.1, "#386641")

    def grapes(x, y, r):
        for row in range(5):
            for k in range(5 - row):
                gx = x + (k - (4 - row) / 2) * r * 1.6
                gy = y + row * r * 1.35
                circle(ctx, gx, gy, r, "#7209B7")
                circle(ctx, gx - r * 0.3, gy - r * 0.3, r * 0.25, "#C77DFF")
        ellipse(ctx, x + r * 1.5, y - r * 1.4, r * 1.6, r * 0.8, "#38B000", angle=0.3)

    def banana(x, y, s, ang):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(ang)
        ctx.new_path()
        ctx.arc(0, -s * 0.3, s, 0.15 * math.pi, 0.85 * math.pi)
        ctx.arc_negative(0, -s * 0.75, s * 1.1, 0.78 * math.pi, 0.22 * math.pi)
        ctx.close_path()
        col(ctx, "#FFD60A")
        ctx.fill()
        ctx.restore()

    def pear(x, y, r):
        circle(ctx, x, y + r * 0.3, r, "#80B918")
        circle(ctx, x, y - r * 0.55, r * 0.62, "#80B918")
        glow(ctx, x - r * 0.3, y, r * 0.5, "#FFFFFF", 0.25)

    # arka sira
    order = [lambda: grapes(cx - 190, rim - 260, 24), lambda: banana(cx + 120, rim - 150, 150, -0.2),
             lambda: pear(cx + 230, rim - 160, 70)]
    rng.shuffle(order)
    for f in order:
        f()
    for x in (cx - 220, cx - 60, cx + 90, cx + 230):
        rng.choice([apple, orange])(x + rng.uniform(-20, 20), rim - 70, rng.uniform(70, 85))
    # kase on yuzu
    bowl_c = rng.choice(["#F1FAEE", "#FFB703", "#3A86FF", "#E63946"])
    ctx.new_path()
    ctx.move_to(cx - 360, rim)
    ctx.curve_to(cx - 330, rim + 260, cx + 330, rim + 260, cx + 360, rim)
    ctx.close_path()
    col(ctx, bowl_c)
    ctx.fill()
    ellipse(ctx, cx, rim + 228, 140, 22, "#5C3D1E", 0.35)
    ctx.set_line_width(14)
    col(ctx, "#FFFFFF", 0.5)
    ctx.move_to(cx - 330, rim + 30)
    ctx.curve_to(cx - 250, rim + 120, cx - 120, rim + 160, cx, rim + 165)
    ctx.stroke()
    # masadaki meyveler
    lx = rng.choice([cx - 380, cx + 330])
    ellipse(ctx, lx, H * 0.88, 75, 52, "#FFE66D", angle=0.2)
    ctx.new_path()
    wx, wy = (cx + 300 if lx < cx else cx - 300), H * 0.9
    ctx.move_to(wx - 150, wy)
    ctx.arc_negative(wx, wy, 150, math.pi, 0)
    ctx.close_path()
    col(ctx, "#2D6A4F")
    ctx.fill()
    ctx.new_path()
    ctx.move_to(wx - 128, wy)
    ctx.arc_negative(wx, wy, 128, math.pi, 0)
    ctx.close_path()
    col(ctx, "#EF233C")
    ctx.fill()
    for k in range(6):
        a = math.pi + (k + 0.5) * math.pi / 6
        ellipse(ctx, wx + math.cos(a) * 70, wy + math.sin(a) * 70, 7, 12, "#111111", angle=a)
    return surf_to_bgr(surf), "fruit bowl"


# ---------------------------------------------------------------- 8) uzay
def space(rng):
    surf, ctx = new_ctx()
    vgrad(ctx, 0, H, [(0, "#10002B"), (0.5, "#240046"), (1, "#3C096C")])
    for _ in range(5):
        glow(ctx, rng.uniform(0, W), rng.uniform(0, H), rng.uniform(250, 450),
             rng.choice(["#F72585", "#4CC9F0", "#7209B7", "#06D6A0"]), 0.35)
    for _ in range(220):
        circle(ctx, rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.2, 3.8), "#FFFFFF",
               rng.uniform(0.4, 1))
    px, py, pr = rng.uniform(W * 0.3, W * 0.7), H * rng.uniform(0.6, 0.72), rng.uniform(210, 260)
    pc = rng.choice([("#F77F00", "#FCBF49", "#D62828"), ("#4CC9F0", "#B5E48C", "#4361EE"),
                     ("#F72585", "#FFD6FF", "#7209B7")])
    tilt = rng.uniform(-0.35, 0.35)

    def ring(front):
        ctx.save()
        ctx.translate(px, py)
        ctx.rotate(tilt)
        ctx.scale(pr * 1.75, pr * 0.42)
        ctx.new_path()
        if front:
            ctx.arc(0, 0, 1, 0, math.pi)
        else:
            ctx.arc(0, 0, 1, math.pi, 2 * math.pi)
        ctx.restore()
        ctx.set_line_width(34)
        col(ctx, pc[1])
        ctx.stroke()

    ring(False)
    ctx.save()
    ctx.new_path()
    ctx.arc(px, py, pr, 0, 2 * math.pi)
    ctx.clip()
    col(ctx, pc[0])
    ctx.paint()
    for k in range(6):
        ctx.rectangle(px - pr, py - pr + k * pr / 3 + rng.uniform(-10, 10), 2 * pr, pr * 0.12)
        col(ctx, pc[2], 0.55)
        ctx.fill()
    ctx.restore()
    ring(True)
    ex, ey, er = rng.choice([W * 0.22, W * 0.78]), H * rng.uniform(0.22, 0.32), rng.uniform(90, 120)
    ctx.save()
    ctx.new_path()
    ctx.arc(ex, ey, er, 0, 2 * math.pi)
    ctx.clip()
    col(ctx, "#00B4D8")
    ctx.paint()
    for _ in range(5):
        ellipse(ctx, ex + rng.uniform(-er, er), ey + rng.uniform(-er, er), rng.uniform(25, 55),
                rng.uniform(18, 40), "#38B000", angle=rng.uniform(0, 3))
    ctx.restore()
    circle(ctx, W - ex, H * rng.uniform(0.42, 0.5), rng.uniform(40, 60), "#E63946")
    # roket
    rx, ry, ra = rng.uniform(W * 0.3, W * 0.7), H * rng.uniform(0.38, 0.46), rng.uniform(-0.6, 0.6)
    ctx.save()
    ctx.translate(rx, ry)
    ctx.rotate(ra)
    poly(ctx, [(-28, 80), (0, 150), (28, 80)], "#FFB703")
    poly(ctx, [(-16, 80), (0, 120), (16, 80)], "#FB5607")
    poly(ctx, [(-45, 70), (-45, 20), (-30, 0), (-30, 70)], "#E63946")
    poly(ctx, [(45, 70), (45, 20), (30, 0), (30, 70)], "#E63946")
    ellipse(ctx, 0, 0, 34, 85, "#F1FAEE")
    poly(ctx, [(-30, -40), (0, -105), (30, -40)], "#E63946")
    circle(ctx, 0, -5, 15, "#3A86FF")
    ctx.restore()
    return surf_to_bgr(surf), "outer space"


SCENES = {
    "beach": beach,
    "mountain_lake": mountain_lake,
    "city": city,
    "balloons": balloon_festival,
    "tulips": tulip_field,
    "underwater": underwater,
    "fruit": fruit_bowl,
    "space": space,
}
