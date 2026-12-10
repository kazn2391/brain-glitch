# Brain Glitch - 7 illuzyon turu. Her fonksiyon videoyu kareler halinde yazar.
import colorsys
import math

import cairocffi as cairo
import cv2
import numpy as np

from .core import (W, H, FPS, DOT, TextPatch, Overlay, countdown_patch, countdown_hold,
                   explain_card, new_ctx, surf_to_bgr, col, complementary, luminance_gray,
                   draw_dot, draw_cross, hexbgr255)
from .flags import FLAGS, draw_flag
from .scenes import SCENES
from .texts import pick_on_screen


def _header(txt, y=300):
    """Ust yazi katmani + geri sayimin dikey konumu."""
    ov = Overlay()
    top = TextPatch(txt["top"], size=76)
    sub = TextPatch(txt["sub"], size=46, weight="ExtraBold", upper=False)
    ov.add(top, W // 2, y)
    sy = y + top.h // 2 + sub.h // 2 + 4
    ov.add(sub, W // 2, sy)
    return ov, sy + sub.h // 2 + 70


def _after(txt, y=300, with_sub=True):
    ov = Overlay()
    a1 = TextPatch(txt["after"], size=76)
    ov.add(a1, W // 2, y)
    if with_sub:
        a2 = TextPatch(txt["after_sub"], size=46, weight="ExtraBold", upper=False)
        ov.add(a2, W // 2, y + a1.h // 2 + a2.h // 2 + 4)
    return ov


def _with(frame, ov):
    return ov.blend(frame.copy())


# ---------------------------------------------------------------- 1) renkli sahne afterimage
def afterimage_scene(rng, wr, scene=None):
    name = scene or rng.choice(list(SCENES))
    img, label = SCENES[name](rng)
    info = {"detail": label, "scene": name}
    txt = pick_on_screen(rng, "afterimage_scene", info)
    stare = draw_dot(complementary(img, chroma=rng.uniform(1.15, 1.35)))
    gray = draw_dot(luminance_gray(img))
    hov, cy = _header(txt)
    countdown_hold(wr, _with(stare, hov), rng.randint(12, 16), cy=cy)
    wr.mark("switch")
    wr.hold(_with(gray, _after(txt, with_sub=False)), 2.0)
    wr.hold(_with(gray, _after(txt)), 4.0)
    wr.mark("reveal")
    wr.hold(explain_card(img, txt["why_title"], txt["why"]), 5.0)
    info["why"] = txt["why"]
    info["preview"] = stare
    return info


# ---------------------------------------------------------------- 2) bayrak afterimage
def afterimage_flag(rng, wr, flag=None):
    name = flag or rng.choice(list(FLAGS))
    info = {"detail": name, "flag": name}
    txt = pick_on_screen(rng, "afterimage_flag", info)
    s, c = new_ctx("#8A8A8A")
    draw_flag(c, name, W / 2, DOT[1])
    real = surf_to_bgr(s)
    stare = draw_dot(complementary(real, chroma=1.3))
    s2, c2 = new_ctx("#F2F2F2")
    fw = 600 if name == "Switzerland" else 900
    c2.rectangle(W / 2 - fw / 2, DOT[1] - 300, fw, 600)
    c2.set_line_width(3)
    col(c2, "#DADADA")
    c2.stroke()
    blank = draw_dot(surf_to_bgr(s2))
    hov, cy = _header(txt)
    countdown_hold(wr, _with(stare, hov), rng.randint(13, 16), cy=cy)
    wr.mark("switch")
    wr.hold(_with(blank, _after(txt, with_sub=False)), 2.0)
    wr.hold(_with(blank, _after(txt)), 3.5)
    wr.mark("reveal")
    rev = real.copy()
    TextPatch(txt["reveal_top"], size=76).blend(rev, W // 2, 330)
    TextPatch(name, size=110, fill=(255, 214, 10)).blend(rev, W // 2, DOT[1] + 430)
    wr.hold(rev, 3.5)
    wr.hold(explain_card(real, txt["why_title"], txt["why"]), 4.5)
    info["why"] = txt["why"]
    info["preview"] = stare
    return info


# ---------------------------------------------------------------- 3) spiral (hareket artetkisi)
def spiral(rng, wr, scene=None):
    c1, c2 = rng.choice([("#000000", "#FFFFFF"), ("#111111", "#FFD60A"), ("#3A0CA3", "#F72585"),
                         ("#000000", "#4CC9F0"), ("#14213D", "#FCA311"), ("#000000", "#06D6A0")])
    arms = rng.choice([2, 3, 4])
    turns = rng.uniform(1.4, 2.3)
    speed = rng.choice([-1, 1]) * rng.uniform(0.45, 0.75)  # tur / saniye
    cx, cy, R = W / 2, 1010, 470
    info = {"detail": "spiral"}
    txt = pick_on_screen(rng, "spiral", info)
    hov, hdr_cy = _header(txt, y=190)
    hdr_cy -= 30
    secs = rng.randint(15, 18)
    T = turns * 2 * math.pi
    N = 240
    ext = 1.35  # kollari cemberin disina tasir, kenar temiz kesilir
    edge = [(R * ext * (i / N), T * ext * (i / N)) for i in range(N + 1)]
    for f in range(secs * FPS):
        if f % FPS == 0:
            wr.mark("tick" if secs - f // FPS > 3 else "tick_hi")
        s, ctx = new_ctx("#101010")
        ctx.new_path()
        ctx.arc(cx, cy, R, 0, 2 * math.pi)
        col(ctx, c2)
        ctx.fill_preserve()
        ctx.clip()
        rot = 2 * math.pi * speed * f / FPS
        for k in range(arms):
            ph = rot + 2 * math.pi * k / arms
            ctx.new_path()
            for i, (r, th) in enumerate(edge):
                x, y = cx + r * math.cos(th + ph), cy + r * math.sin(th + ph)
                ctx.move_to(x, y) if i == 0 else ctx.line_to(x, y)
            for r, th in reversed(edge):
                a = th + ph + math.pi / arms
                ctx.line_to(cx + r * math.cos(a), cy + r * math.sin(a))
            ctx.close_path()
            col(ctx, c1)
            ctx.fill()
        ctx.reset_clip()
        circle_r = 12
        ctx.new_path()
        ctx.arc(cx, cy, circle_r, 0, 2 * math.pi)
        col(ctx, "#E63946")
        ctx.fill()
        fr = surf_to_bgr(s)
        hov.blend(fr)
        countdown_patch(secs - f // FPS, size=90).blend(fr, W // 2, hdr_cy)
        wr.write(fr)
    wr.mark("switch")
    name = scene or rng.choice(list(SCENES))
    img, label = SCENES[name](rng)
    info["scene"] = name
    pic = img.copy()
    draw_cross(pic, int(cx), int(cy), s=34, color=(255, 255, 255), t=14)
    draw_cross(pic, int(cx), int(cy), s=28, color=(0, 0, 0), t=6)
    wr.hold(_with(pic, _after(txt, with_sub=False)), 2.0)
    wr.hold(_with(pic, _after(txt)), 4.0)
    wr.mark("reveal")
    wr.hold(explain_card(img, txt["why_title"], txt["why"]), 5.0)
    info["why"] = txt["why"]
    info["preview"] = fr
    return info


# ---------------------------------------------------------------- 4) troxler solmasi
def troxler(rng, wr):
    info = {"detail": "troxler"}
    txt = pick_on_screen(rng, "troxler", info)
    g = rng.randint(140, 175)
    tint = [g + rng.randint(-8, 8) for _ in range(3)]
    sw, sh = W // 4, H // 4
    small = np.full((sh, sw, 3), tint, np.uint8)
    n = rng.randint(7, 11)
    cx, cy = DOT[0] // 4, DOT[1] // 4
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.25, 0.25)
        d = rng.uniform(70, 140)
        x, y = int(cx + d * math.cos(a)), int(cy + d * math.sin(a) * 1.25)
        hue = rng.random()
        r, gg, b = colorsys.hsv_to_rgb(hue, rng.uniform(0.45, 0.7), rng.uniform(0.75, 0.95))
        cv2.circle(small, (x, y), rng.randint(26, 42), (int(b * 255), int(gg * 255), int(r * 255)), -1)
    small = cv2.GaussianBlur(small, (0, 0), rng.uniform(11, 15))
    img = cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC)
    draw_cross(img, color=(20, 20, 20))
    hov, cyc = _header(txt)
    base = _with(img, hov)
    countdown_hold(wr, base, rng.randint(18, 22), cy=cyc)
    wr.mark("switch")
    wr.hold(_with(img, _after(txt, with_sub=False)), 1.5)
    wr.hold(_with(img, _after(txt)), 3.0)
    wr.mark("reveal")
    wr.hold(explain_card(img, txt["why_title"], txt["why"]), 5.0)
    info["why"] = txt["why"]
    info["preview"] = base
    return info


# ---------------------------------------------------------------- 5) lilac chaser
LILAC_COLORS = [("pink", "#FF4FD8", "green"), ("magenta", "#E040FB", "green"),
                ("cyan", "#00D9FF", "red"), ("green", "#2EE59D", "pink"),
                ("orange", "#FF8A00", "blue"), ("blue", "#3D7BFF", "yellow")]


def lilac(rng, wr):
    cname, chex, comp = rng.choice(LILAC_COLORS)
    info = {"detail": f"{cname} dots", "color": cname, "comp": comp}
    txt = pick_on_screen(rng, "lilac", info)
    bgv = rng.randint(185, 205)
    sw, sh = W // 4, H // 4
    ly = DOT[1] + 100  # geri sayimla cakismasin diye biraz asagida
    cx, cy, rad = DOT[0] / 4, ly / 4, rng.uniform(78, 88)
    pts = [(int(cx + rad * math.cos(2 * math.pi * k / 12 - math.pi / 2)),
            int(cy + rad * math.sin(2 * math.pi * k / 12 - math.pi / 2))) for k in range(12)]
    bgr = hexbgr255(chex)
    hov, cdy = _header(txt)
    bases = []
    for miss in range(12):
        small = np.full((sh, sw, 3), bgv, np.uint8)
        for k, p in enumerate(pts):
            if k != miss:
                cv2.circle(small, p, 9, bgr, -1, cv2.LINE_AA)
        small = cv2.GaussianBlur(small, (0, 0), 3.2)
        big = cv2.resize(small, (W, H), interpolation=cv2.INTER_CUBIC)
        draw_cross(big, DOT[0], ly, s=22, t=5)
        bases.append(big)
    secs = rng.randint(18, 22)
    step = 3  # her 0.1 sn'de bir sonraki nokta
    total = secs * FPS
    for f in range(total):
        if f % FPS == 0:
            wr.mark("tick" if secs - f // FPS > 3 else "tick_hi")
        fr = hov.blend(bases[(f // step) % 12].copy())
        countdown_patch(secs - f // FPS).blend(fr, W // 2, cdy)
        wr.write(fr)
    wr.mark("switch")
    aov = _after(txt)
    for f in range(total, total + 4 * FPS):
        wr.write(aov.blend(bases[(f // step) % 12].copy()))
    wr.mark("reveal")
    wr.hold(explain_card(bases[0], txt["why_title"], txt["why"]), 5.0)
    info["why"] = txt["why"]
    info["preview"] = bases[0]
    return info


# ---------------------------------------------------------------- 6) motion-induced blindness
def mib(rng, wr):
    info = {"detail": "yellow dots"}
    txt = pick_on_screen(rng, "mib", info)
    grid_c = rng.choice(["#2F6BFF", "#5A4BFF", "#00A6FB", "#7B2CBF"])
    cx, cy = W / 2, 1040
    sp = rng.choice([95, 110, 125])
    speed = rng.choice([-1, 1]) * rng.uniform(0.25, 0.4)
    dots = [(cx + 290 * math.cos(a), cy + 290 * math.sin(a))
            for a in (-math.pi / 2, math.pi / 6, 5 * math.pi / 6)]
    hov, cdy = _header(txt, y=190)
    cdy -= 30
    secs = rng.randint(18, 22)
    total = secs * FPS
    aov = _after(txt, y=190)
    n = int(500 / sp) + 1
    for f in range(total + 3 * FPS):
        if f < total and f % FPS == 0:
            wr.mark("tick" if secs - f // FPS > 3 else "tick_hi")
        if f == total:
            wr.mark("switch")
        s, ctx = new_ctx("#000000")
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(2 * math.pi * speed * f / FPS)
        col(ctx, grid_c)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x, y = i * sp, j * sp
                if x * x + y * y > 500 ** 2:
                    continue
                ctx.rectangle(x - 22, y - 5, 44, 10)
                ctx.rectangle(x - 5, y - 22, 10, 44)
        ctx.fill()
        ctx.restore()
        for (x, y) in dots:
            ctx.new_path()
            ctx.arc(x, y, 17, 0, 2 * math.pi)
            col(ctx, "#FFD60A")
            ctx.fill()
        if (f // 8) % 2 == 0:
            ctx.new_path()
            ctx.arc(cx, cy, 13, 0, 2 * math.pi)
            col(ctx, "#2EE59D")
            ctx.fill()
        fr = surf_to_bgr(s)
        clean = fr.copy() if f == total - 1 else None
        if clean is not None:
            last_clean = clean
        if f < total:
            hov.blend(fr)
            countdown_patch(secs - f // FPS, size=90).blend(fr, W // 2, cdy)
        else:
            aov.blend(fr)
        wr.write(fr)
    wr.mark("reveal")
    wr.hold(explain_card(last_clean, txt["why_title"], txt["why"]), 5.0)
    info["why"] = txt["why"]
    info["preview"] = last_clean
    return info


# ---------------------------------------------------------------- 7) scintillating grid
def grid(rng, wr):
    info = {"detail": "grid"}
    txt = pick_on_screen(rng, "grid", info)
    line_c = rng.choice(["#808080", "#7A7A8C", "#6E7F80", "#857A7A", "#767676"])
    sp = rng.choice([110, 120, 130])
    lw = rng.choice([14, 15, 16])
    s, ctx = new_ctx("#000000")
    ox, oy = (W / 2) % sp, (DOT[1]) % sp
    col(ctx, line_c)
    x = ox
    while x < W + sp:
        ctx.rectangle(x - lw / 2, 0, lw, H)
        x += sp
    y = oy
    while y < H + sp:
        ctx.rectangle(0, y - lw / 2, W, lw)
        y += sp
    ctx.fill()
    col(ctx, "#FFFFFF")
    x = ox
    while x < W + sp:
        y = oy
        while y < H + sp:
            ctx.new_path()
            ctx.arc(x, y, lw * 0.8, 0, 2 * math.pi)
            ctx.fill()
            y += sp
        x += sp
    img = surf_to_bgr(s)
    hov, cdy = _header(txt)
    secs = rng.randint(9, 12)
    total = secs * FPS
    for f in range(total):
        if f % FPS == 0:
            wr.mark("tick" if secs - f // FPS > 3 else "tick_hi")
        sc = 1.0 + 0.12 * f / total
        M = cv2.getRotationMatrix2D((W / 2, DOT[1]), 0, sc)
        fr = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR)
        hov.blend(fr)
        countdown_patch(secs - f // FPS).blend(fr, W // 2, cdy)
        wr.write(fr)
    wr.mark("switch")
    last = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, DOT[1]), 0, 1.12), (W, H))
    wr.hold(_with(last, _after(txt, with_sub=False)), 1.5)
    wr.hold(_with(last, _after(txt)), 3.0)
    wr.mark("reveal")
    wr.hold(explain_card(last, txt["why_title"], txt["why"]), 5.0)
    info["why"] = txt["why"]
    info["preview"] = last
    return info


ILLUSIONS = {
    "afterimage_scene": afterimage_scene,
    "afterimage_flag": afterimage_flag,
    "spiral": spiral,
    "troxler": troxler,
    "lilac": lilac,
    "mib": mib,
    "grid": grid,
}
