# Yukselen sutunlar karsilastirma videosu (dikey). Kamera saga kayar, her sutun sayacla yukselir,
# boylar buyudukce kamera geri cekilir. Veri dogrulanmis kaynaktan gelmeli (DATA sozlugu).
import math
import random

import numpy as np

from .flagkit import flag_surface
from .race import FPS, H, SR, W, Video, cairo, ding, draw_text, ease, music, rrect

# Kaynak: Council on Tall Buildings / Council on Vertical Urbanism, 2026 siralamasi (mimari tepe yuksekligi)
DATA = {
    # Kaynak: Council on Tall Buildings / Council on Vertical Urbanism, 2026 (mimari tepe yuksekligi)
    "tallest_buildings": {
        "title": ["TALLEST BUILDINGS", "IN THE WORLD"], "unit": "m", "alt": ("ft", 3.28084), "fmt": "num",
        "items": [
            ("Empire State Building", 381, "New York", "us"),
            ("Shanghai World Financial Center", 492, "Shanghai", "cn"),
            ("TAIPEI 101", 508, "Taipei", "tw"),
            ("CITIC Tower", 528, "Beijing", "cn"),
            ("Guangzhou CTF Finance Centre", 530, "Guangzhou", "cn"),
            ("Tianjin CTF Finance Centre", 530, "Tianjin", "cn"),
            ("One World Trade Center", 541, "New York", "us"),
            ("Lotte World Tower", 555, "Seoul", "kr"),
            ("Ping An Finance Center", 599, "Shenzhen", "cn"),
            ("Makkah Royal Clock Tower", 601, "Mecca", "sa"),
            ("Shanghai Tower", 632, "Shanghai", "cn"),
            ("Merdeka 118", 679, "Kuala Lumpur", "my"),
            ("Burj Khalifa", 828, "Dubai", "ae"),
        ],
        "source": "Source: Council on Tall Buildings (CTBUH), 2026",
        "yt_title": "Tallest Buildings in the World 2026 | 3D Size Comparison",
        "tags": ["tallestbuildings", "skyscrapers", "burjkhalifa", "sizecomparison"],
        "hook": "How tall is the Burj Khalifa compared to the rest?",
        "ask": "Which one would you climb?",
    },
    # Kaynak: CIA World Factbook (toplam yuzolcumu, kara + su)
    "largest_countries": {
        "title": ["LARGEST COUNTRIES", "BY AREA"], "unit": "km²", "alt": ("mi²", 0.386102), "fmt": "big",
        "items": [
            ("United Kingdom", 243610, "Europe", "gb"),
            ("Algeria", 2381741, "Africa", "dz"),
            ("Kazakhstan", 2724900, "Asia", "kz"),
            ("Argentina", 2780400, "South America", "ar"),
            ("India", 3287263, "Asia", "in"),
            ("Australia", 7741220, "Oceania", "au"),
            ("Brazil", 8515770, "South America", "br"),
            ("China", 9596960, "Asia", "cn"),
            ("United States", 9833517, "North America", "us"),
            ("Canada", 9984670, "North America", "ca"),
            ("Russia", 17098242, "Europe / Asia", "ru"),
        ],
        "source": "Source: CIA World Factbook (total area)",
        "yt_title": "Largest Countries in the World by Area | Size Comparison",
        "tags": ["largestcountries", "geography", "countries", "sizecomparison"],
        "hook": "The UK for scale. Then it gets huge.",
        "ask": "Which one have you visited?",
    },
    # Kaynak: BBC Science Focus, en yuksek heykeller listesi (heykel boyu, kaide haric)
    "tallest_statues": {
        "title": ["TALLEST STATUES", "IN THE WORLD"], "unit": "m", "alt": ("ft", 3.28084), "fmt": "num",
        "items": [
            ("Statue of Liberty", 46, "New York", "us"),
            ("Mother of All Asia", 98.15, "Batangas", "ph"),
            ("Guishan Guanyin", 99, "Changsha", "cn"),
            ("Ushiku Daibutsu", 100, "Ushiku", "jp"),
            ("Vishwas Swaroopam", 106, "Nathdwara", "in"),
            ("Laykyun Sekkya", 115.8, "Monywa", "mm"),
            ("Spring Temple Buddha", 128, "Lushan", "cn"),
            ("Statue of Unity", 182, "Gujarat", "in"),
        ],
        "source": "Source: BBC Science Focus (statue height, without base)",
        "yt_title": "Tallest Statues in the World | 3D Size Comparison",
        "tags": ["tallestatues", "statueofunity", "statueofliberty", "sizecomparison"],
        "hook": "The Statue of Liberty looks tiny here.",
        "ask": "Which one would you visit?",
    },
}


def fmt_val(v, kind, unit):
    if kind == "big" and v >= 1e6:
        return f"{v / 1e6:.2f}M {unit}"
    if kind == "big":
        return f"{v / 1e3:,.0f}K {unit}"
    return f"{v:,.1f} {unit}" if abs(v - round(v)) > 0.01 else f"{v:,.0f} {unit}"


def fmt_short(v, kind):
    if kind == "big":
        return f"{v / 1e6:.1f}M" if v >= 1e6 else f"{v / 1e3:.0f}K"
    return f"{v:g}"


GROUND = 1560
SLOT = 300          # olcek 1'de sutun araligi (px)
PW, DX, DY = 200, 46, 30  # sutun genisligi, derinlik


def sky(ctx, t, cam_x):
    g = cairo.LinearGradient(0, 0, 0, GROUND)
    g.add_color_stop_rgb(0, 0.42, 0.62, 0.86)
    g.add_color_stop_rgb(1, 0.80, 0.86, 0.92)
    ctx.set_source(g)
    ctx.rectangle(0, 0, W, GROUND)
    ctx.fill()
    # bulutlar
    for i in range(7):
        x = (i * 380 - cam_x * 0.08 + t * 12) % (W + 500) - 250
        y = 260 + (i * 137) % 420
        for dx, dy, r in ((0, 0, 60), (55, 10, 48), (-50, 12, 44), (20, -25, 46)):
            ctx.arc(x + dx, y + dy, r, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 0.55)
        ctx.fill()
    # uzak sehir silueti (paralaks)
    rng = random.Random(3)
    x = -(cam_x * 0.25) % 90 - 90
    while x < W + 90:
        h = rng.uniform(60, 220)
        ctx.rectangle(x, GROUND - h, rng.uniform(40, 80), h)
        x += rng.uniform(45, 90)
    ctx.set_source_rgba(0.55, 0.62, 0.72, 0.55)
    ctx.fill()
    # zemin
    g = cairo.LinearGradient(0, GROUND, 0, H)
    g.add_color_stop_rgb(0, 0.74, 0.75, 0.78)
    g.add_color_stop_rgb(1, 0.58, 0.59, 0.63)
    ctx.set_source(g)
    ctx.rectangle(0, GROUND, W, H - GROUND)
    ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.25)
    ctx.set_line_width(2)
    for i in range(-10, 30):
        x0 = i * 160 - (cam_x * 1.0) % 160
        ctx.move_to(x0, GROUND)
        ctx.line_to(W / 2 + (x0 - W / 2) * 2.2, H)
    ctx.stroke()


def pillar(ctx, x, hpx, s):
    w, dx, dy = PW * s, DX * s, DY * s  # s: sadece genislik olcegi
    y0 = GROUND - hpx
    # yan yuz
    ctx.move_to(x + w, y0)
    ctx.line_to(x + w + dx, y0 - dy)
    ctx.line_to(x + w + dx, GROUND - dy)
    ctx.line_to(x + w, GROUND)
    ctx.close_path()
    ctx.set_source_rgb(0.80, 0.68, 0.45)
    ctx.fill()
    # ust yuz
    ctx.move_to(x, y0)
    ctx.line_to(x + dx, y0 - dy)
    ctx.line_to(x + w + dx, y0 - dy)
    ctx.line_to(x + w, y0)
    ctx.close_path()
    ctx.set_source_rgb(0.98, 0.90, 0.70)
    ctx.fill()
    # on yuz
    g = cairo.LinearGradient(x, 0, x + w, 0)
    g.add_color_stop_rgb(0, 0.93, 0.82, 0.58)
    g.add_color_stop_rgb(1, 0.90, 0.78, 0.53)
    ctx.set_source(g)
    ctx.rectangle(x, y0, w, hpx)
    ctx.fill()


def wavy_flag(ctx, code, x, y, w, t, alpha=1.0):
    """Dalgalanan bayrak: dikey seritler halinde kaydirarak."""
    s = flag_surface(code, 256, "4x3")
    h = w * 0.75
    strips = 24
    sw = s.get_width() / strips
    # direk
    ctx.set_source_rgba(0.3, 0.3, 0.32, alpha)
    ctx.rectangle(x - 6, y - 8, 6, h * 2.2)
    ctx.fill()
    for i in range(strips):
        off = math.sin(t * 6 - i * 0.45) * h * 0.06 * (i / strips)
        shade = 0.85 + 0.15 * math.sin(t * 6 - i * 0.45 + 1.2)
        ctx.save()
        ctx.rectangle(x + i * w / strips, y + off, w / strips + 1, h)
        ctx.clip()
        ctx.translate(x, y + off)
        ctx.scale(w / s.get_width(), h / s.get_height())
        ctx.set_source_surface(s, 0, 0)
        ctx.paint_with_alpha(alpha)
        ctx.restore()
        ctx.rectangle(x + i * w / strips, y + off, w / strips + 1, h)
        ctx.set_source_rgba(0, 0, 0, (1 - shade) * alpha)
        ctx.fill()


def label(ctx, x, y, name, value, sub, s, alpha=1.0, big=True):
    """Sutunun ust kisminda isim kutusu + buyuk sayi."""
    cw = PW * s
    fs = 30 if len(name) < 14 else 24 if len(name) < 22 else 20
    if not big:
        draw_text(ctx, value, x + cw / 2, y + 40, 34, "Black", (20, 20, 25), alpha=alpha)
        return
    box_w = max(cw + 120, 300)
    bx = x + cw / 2 - box_w / 2
    ctx.set_source_rgba(0.08, 0.08, 0.1, 0.92 * alpha)
    rrect(ctx, bx, y + 20, box_w, 62, 12)
    ctx.fill()
    draw_text(ctx, name, x + cw / 2, y + 51, fs, "ExtraBold", alpha=alpha)
    draw_text(ctx, value, x + cw / 2, y + 150, 92, "Black", (20, 20, 25), alpha=alpha)
    draw_text(ctx, sub, x + cw / 2, y + 222, 32, "SemiBold", (40, 40, 48), alpha=alpha)


def render_compare(out_path, topic="tallest_buildings", seed=None):
    rng = random.Random(seed)
    d = DATA[topic]
    items = d["items"]
    unit, (alt_u, alt_k) = d["unit"], d["alt"]
    v = Video(out_path)
    events = []
    n = len(items)
    per = 3.1  # saniye / sutun
    intro, outro = 2.2, 4.5
    total = intro + n * per + outro

    def scale_for(hm):
        return 1120 / hm  # yukseklik olcegi (px/birim)

    frames = int(total * FPS)
    for fi in range(frames):
        t = fi / FPS
        k = (t - intro) / per
        idx = max(0, min(n - 1, int(k)))
        local = (k - idx) if t >= intro else 0
        # olcek ve kamera: gecerli sutuna yumusak gecis
        tgt_s = scale_for(items[idx][1])
        prev_s = scale_for(items[max(0, idx - 1)][1])
        sm = ease(min(1, local / 0.35)) if t >= intro else 1
        s = prev_s + (tgt_s - prev_s) * sm
        cam = (idx - 1 + sm) * SLOT * s if t >= intro else -SLOT * s
        outro_q = ease((t - intro - n * per) / 1.2) if t >= intro + n * per else 0.0
        s_all = (W - 120) / (n * SLOT)
        if outro_q:
            s = tgt_s + (s_all - tgt_s) * outro_q
        ws = 1.0 + (( (W - 120) / (n * SLOT)) - 1.0) * outro_q  # genislik olcegi
        ctx = v.ctx()
        sky(ctx, t, cam * 0 + (idx - 1 + sm) * SLOT)
        anchor = 560
        for i in range(n):
            if i > idx or t < intro:
                continue
            name, hm, city, code = items[i]
            x_main = anchor + (i - (n - 1)) * SLOT if outro_q else anchor + (i - (idx - 1 + sm)) * SLOT
            x = x_main + ((60 + i * SLOT * s_all) - x_main) * outro_q
            if x > W + 50 or x + PW * ws < -400:
                continue
            grow = 1.0
            if i == idx and t < intro + n * per:
                grow = ease(min(1, max(0, (local - 0.3) / 0.45)))
            hpx = hm * s * grow
            if outro_q:
                hpx = hm * (tgt_s + (1000 / items[-1][1] * 0.95 - tgt_s) * outro_q)
            pillar(ctx, x, hpx, ws)
            cur = i == idx and t < intro + n * per
            shown = hm * grow
            val = fmt_val(shown if grow < 1 else hm, d["fmt"], unit)
            sub = f"{city} · {fmt_val(hm * alt_k, d['fmt'], alt_u)}"
            if cur and grow < 0.02:
                continue  # yukselmeye baslamadan etiket gosterme
            if cur:
                label(ctx, x, GROUND - hpx, name, val, sub, ws, alpha=1.0 if cur else 0.75)
                wavy_flag(ctx, code, x + PW * ws + DX * ws + 14, GROUND - hpx - 40, 120 if cur else 90, t)
            else:
                label(ctx, x, GROUND - hpx, name, fmt_short(hm, d["fmt"]), sub, ws, alpha=0.9, big=False)
                fw = 60 if not outro_q else 60 + (46 - 60) * outro_q
                wavy_flag(ctx, code, x + PW * ws / 2 - fw / 2, GROUND - hpx - 60 - 40 * outro_q, fw, t)
        # baslik ve sira
        draw_text(ctx, d["title"][0], W / 2, 120, 70, "Black", (255, 255, 255), stroke=0)
        draw_text(ctx, d["title"][1], W / 2, 200, 52, "ExtraBold", (255, 215, 90))
        if intro <= t < intro + n * per:
            si = idx if local >= 0.3 else idx - 1  # sutun yukselmeye baslayinca sira degissin
            rank = 1 + sum(1 for it in items[1:] if it[1] > items[max(0, si)][1])  # esitler ayni sirada
            draw_text(ctx, f"#{rank}" if si > 0 else "FOR SCALE", W / 2, 290, 56 if idx > 0 else 40, "Black",
                      (255, 255, 255))
        if t >= intro + n * per + 1.2:
            q = ease((t - intro - n * per - 1.2) / 0.6)
            draw_text(ctx, d.get("ask", "Which one surprised you?"), W / 2, 1700, 46, "ExtraBold", alpha=q)
            draw_text(ctx, d["source"], W / 2, 1780, 24, "SemiBold", (230, 230, 235), alpha=q)
        v.push()
        # sesler
        if t >= intro and t < intro + n * per:
            if abs(local) < 1 / FPS / per:
                events.append((t, whoosh()))
            if abs(local - 0.75) < 0.5 / FPS / per:
                events.append((t, ding(660 + 40 * idx, 0.4)))
    audio = music(total + 0.5, rng) * 0.75
    for t0, snd in events:
        st = int(t0 * SR)
        m = min(len(snd), len(audio) - st)
        if m > 0:
            audio[st:st + m] += snd[:m]
    audio = audio / max(1.0, np.abs(audio).max() / 0.95)
    v.close(audio)
    return {"path": str(out_path), "duration": round(total, 1), "topic": topic}


def whoosh(vol=0.25):
    n = int(SR * 0.4)
    t = np.arange(n) / SR
    noise = np.random.default_rng(1).standard_normal(n)
    env = np.sin(np.pi * t / t[-1]) ** 2
    # basit bant gecirme: hareketli ortalama farki
    lp = np.convolve(noise, np.ones(30) / 30, mode="same")
    return lp * env * vol * 3
