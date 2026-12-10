# Kursat'in verdigi orneklerden esinlenen tasarim story'leri (bire bir kopya degil, kendi duzenimiz):
#   side   : kesilmis foto + yaninda acik zemin uzerinde dikey "yan yazi"
#   stack  : kirmizi kagit zemin, ust uste baskilar, bant ve raptiye, buyuk kucuk harfli baslik
#   frame  : krem kagit, buyuk bordo baslik, yuvarlak cerceve icinde foto
#   trio   : krem kagit, baslik + raptiyeli uc yuvarlak cerceve ve kisa etiketler
#   diary  : kirmizi zemin, ortada foto destesi, altta kucuk "gunluk" yazisi
# Yazilar Claude'dan degil, asagidaki kisa marka sozlerinden secilir (Kursat'in istegi).
import datetime
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .ig_render import H, W, cover, grade, load_image

FONTS = Path(__file__).resolve().parent.parent / "fonts"

# kirmizinin tonlari (RGB)
RED = [(150, 12, 26), (128, 8, 20), (170, 16, 30)]
BORDO = (128, 10, 22)
CRIMSON = (200, 34, 26)
CREAM = (248, 242, 232)
LIGHT = (234, 232, 227)
ONRED = (236, 232, 226)

BRAND_NAME = {"agartha": "Agartha Workshop", "gaya": "GAYA Design"}
SHORT = {"agartha": "AGARTHA", "gaya": "GAYA"}

# buyuk basliklar: satir satir, kucuk harf
HEAD = {
    "tr": {
        "all": [["el", "yapımı"], ["kıbrıs’ta", "üretiyoruz"], ["son", "çalışmalarımız"], ["bugünden", "kareler"],
                ["size", "özel"], ["tek", "parça"]],
        "agartha": [["atölyeden"], ["zeytin ağacı", "& reçine"], ["tezgahta", "bugün"]],
        "gaya": [["taş", "& ışık"], ["yeni", "yüzeyler"]],
    },
    "en": {
        "all": [["hand", "made"], ["made in", "cyprus"], ["latest", "works"], ["today’s", "frames"],
                ["made", "for you"], ["one of", "a kind"]],
        "agartha": [["from the", "workshop"], ["olive wood", "& resin"]],
        "gaya": [["stone", "& light"], ["new", "surfaces"]],
    },
}
TAGLINE = {
    "agartha": {"tr": ["Zeytin ağacı ve reçine,", "elde, tek tek", "üretildi."],
                "en": ["Olive wood and resin,", "made by hand,", "one piece at a time."]},
    "gaya": {"tr": ["Taş ve epoksi yüzeyler,", "size özel,", "elde üretildi."],
             "en": ["Stone and resin surfaces,", "made to order,", "made by hand."]},
}
SIDE = {
    "agartha": {"tr": (["EL YAPIMI", "TEK PARÇA", "ATÖLYEDEN"],
                       ["ZEYTİN AĞACI, REÇİNE VE SABIR. HER PARÇA TEK, HER DOKU FARKLI. ATÖLYEDE, ELDE ÜRETİLDİ.",
                        "KALIPTAN ÇIKAN HER PARÇA BİRAZ FARKLI. ACELE ETMEDEN DÖKÜLDÜ, SABIRLA ZIMPARALANDI. "
                        "KIBRIS'TA, ELDE."]),
                "en": (["HANDMADE", "ONE OF A KIND", "FROM THE WORKSHOP"],
                       ["OLIVE WOOD, RESIN AND PATIENCE. EVERY PIECE ONE OF A KIND. MADE BY HAND IN OUR WORKSHOP.",
                        "POURED SLOWLY, SANDED BY HAND, FINISHED WITH CARE. NO TWO PIECES ARE THE SAME."])},
    "gaya": {"tr": (["SİZE ÖZEL", "EL YAPIMI", "TAŞ & IŞIK"],
                    ["TAŞIN DERİNLİĞİ, EPOKSİNİN IŞIĞI. HER YÜZEY TEK, HER DAMAR FARKLI. ELDE, SİZİN İÇİN ÜRETİLDİ.",
                     "RENGİNİ BİRLİKTE SEÇTİK, DOKUSUNU ZAMAN VERDİ. SESSİZ, SADE VE SİZE ÖZEL BİR YÜZEY."]),
             "en": (["MADE FOR YOU", "HANDMADE", "STONE & LIGHT"],
                    ["THE DEPTH OF STONE, THE LIGHT OF RESIN. EVERY SURFACE ONE OF A KIND. MADE BY HAND, MADE FOR YOU.",
                     "A QUIET SURFACE WITH A STORY OF ITS OWN. CHOSEN COLOURS, NATURAL VEINS, MADE TO ORDER."])},
}
SUB = {
    "agartha": {"tr": (["zeytin ağacı", "ve reçine"], ["Her parça tek,", "her doku farklı."]),
                "en": (["olive wood", "and resin"], ["Every piece is", "one of a kind."])},
    "gaya": {"tr": (["taş ve", "epoksi"], ["Her yüzey tek,", "size özel."]),
             "en": (["stone and", "resin"], ["Every surface is", "made for you."])},
}
LABELS = {"tr": [["El", "yapımı"], ["Tek", "parça"], ["Size", "özel"], ["Atölyeden"], ["Yeni", "işler"]],
          "en": [["Hand", "made"], ["One of", "a kind"], ["Made", "for you"], ["From the", "workshop"]]}
DIARY = {"tr": ["BUGÜNDEN KARELER", "ATÖLYE GÜNLÜĞÜ", "SON ÇALIŞMALAR"],
         "en": ["TODAY’S FRAMES", "WORKSHOP DIARY", "LATEST WORKS"]}

_fc = {}


def F(name, size, wght=400, wdth=None):
    key = (name, size, wght, wdth)
    if key not in _fc:
        f = ImageFont.truetype(str(FONTS / {"outfit": "Outfit.ttf", "archivo": "Archivo.ttf",
                                             "mont": "Montserrat.ttf"}[name]), size)
        try:
            f.set_variation_by_axes([wght, wdth] if wdth else [wght])
        except Exception:
            pass
        _fc[key] = f
    return _fc[key]


def tlen(text, f, track=0.0):
    return f.getlength(text) + track * max(0, len(text) - 1)


def tdraw(d, x, y, text, f, fill, track=0.0, anchor="l"):
    """Harf araligi ayarli yazi (kerning korunur: her harfin yeri onekin uzunlugundan)."""
    w = tlen(text, f, track)
    x0 = x - (w if anchor == "r" else w / 2 if anchor == "c" else 0)
    if not track:
        d.text((x0, y), text, font=f, fill=fill)
        return w
    for i, c in enumerate(text):
        d.text((x0 + f.getlength(text[:i]) + track * i, y), c, font=f, fill=fill)
    return w


def fit_font(lines, name, wght, max_w, max_size, track_em=0.0, wdth=None):
    size = max_size
    while size > 20:
        f = F(name, size, wght, wdth)
        if max(tlen(ln, f, track_em * size) for ln in lines) <= max_w:
            return f, size
        size -= 4
    return F(name, size, wght, wdth), size


def paper(w, h, color, rng, amount=5.0, folds=False):
    """Kagit dokusu: ince gren + hafif lekeler (+ istege bagli katlama izleri)."""
    base = np.empty((h, w, 3), np.float32)
    base[:] = color
    low = cv2.resize(rng_normal(rng, (h // 240 + 2, w // 240 + 2)), (w, h), interpolation=cv2.INTER_CUBIC)
    base += low[..., None] * amount * 0.6
    base += rng_normal(rng, (h, w))[..., None] * amount * 0.7
    if folds:
        m = np.zeros((h, w), np.float32)
        x = int(w * rng.uniform(0.45, 0.6))
        y = int(h * rng.uniform(0.3, 0.45))
        m[:, x - 1:x + 1] = 1
        m[y - 1:y + 1, :] = 1
        m = cv2.GaussianBlur(m, (0, 0), 6)
        base += m[..., None] * 9
        base -= np.roll(m, 8, axis=1)[..., None] * 4
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))


def rng_normal(rng, shape):
    return np.random.default_rng(rng.randrange(1 << 30)).standard_normal(shape).astype(np.float32)


def photo(src_or_img, w, h, grain=0.0, rng=None):
    img = src_or_img if isinstance(src_or_img, np.ndarray) else load_image(src_or_img)
    out = cover(grade(img), w, h)
    if grain and rng is not None:
        n = rng_normal(rng, (h, w))[..., None] * grain
        out = np.clip(out.astype(np.float32) + n, 0, 255).astype(np.uint8)
    return Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))


def shadow_paste(canvas, sprite, xy, off=(10, 16), blur=18, opacity=0.45):
    """RGBA sprite'i golgesiyle birlikte yapistirir."""
    a = sprite.split()[-1]
    pad = blur * 3
    sh = Image.new("L", (sprite.width + 2 * pad, sprite.height + 2 * pad), 0)
    sh.paste(a, (pad, pad))
    sh = sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * opacity))
    black = Image.new("RGB", sh.size, (20, 10, 10))
    canvas.paste(black, (xy[0] - pad + off[0], xy[1] - pad + off[1]), sh)
    canvas.paste(sprite, xy, sprite)


def rot(sprite, angle):
    return sprite.rotate(angle, resample=Image.BICUBIC, expand=True)


def paste_center(canvas, sprite, cx, cy, **kw):
    shadow_paste(canvas, sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)), **kw)


def sheet(w, h, color, rng, edge=0):
    """Eskimis kagit/baski arkaligi."""
    s = paper(w, h, color, rng, amount=3.0).convert("RGBA")
    if edge:
        d = ImageDraw.Draw(s)
        d.rectangle([0, 0, w - 1, h - 1], outline=tuple(max(0, c - 18) for c in color) + (255,), width=edge)
    return s


def print_card(img_pil, border=0, color=(246, 244, 240)):
    w, h = img_pil.size
    s = Image.new("RGBA", (w + 2 * border, h + 2 * border), color + (255,))
    s.paste(img_pil, (border, border))
    return s


def tape(w, h, rng, color=(236, 230, 220), alpha=150):
    """Yari saydam bant; kisa kenarlari tirtikli."""
    S = 3
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    n = 7
    for i in range(n + 1):
        pts.append((rng.uniform(0, 6) * S, h * S * i / n))
    for i in range(n, -1, -1):
        pts.append((w * S - rng.uniform(0, 6) * S, h * S * i / n))
    d.polygon(pts, fill=color + (alpha,))
    return im.resize((w, h), Image.LANCZOS)


def pin(color, size=64):
    """Raptiye: golgeli bas + igne."""
    S = 4
    s = size * S
    im = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = s * 0.9, s * 0.7
    d.line([(cx, cy + s * 0.2), (cx - s * 0.08, cy + s * 0.95)], fill=(150, 150, 150, 255), width=int(S * 3))
    r = s * 0.34
    d.ellipse([cx - r, cy - r * 0.55, cx + r, cy + r * 0.75], fill=tuple(int(c * 0.75) for c in color) + (255,))
    r2 = s * 0.24
    d.ellipse([cx - r2, cy - r2 * 1.6, cx + r2, cy + r2 * 0.4], fill=color + (255,))
    hi = s * 0.08
    d.ellipse([cx - r2 * 0.55 - hi, cy - r2 * 1.2 - hi, cx - r2 * 0.55 + hi, cy - r2 * 1.2 + hi],
              fill=(255, 255, 255, 140))
    return im.resize((size * 2, size * 2), Image.LANCZOS)


def rounded(img_pil, r):
    S = 2
    m = Image.new("L", (img_pil.width * S, img_pil.height * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, m.width - 1, m.height - 1], r * S, fill=255)
    out = img_pil.convert("RGBA")
    out.putalpha(m.resize(img_pil.size, Image.LANCZOS))
    return out


def outline_rounded(d, box, r, color, width=3):
    d.rounded_rectangle(box, r, outline=color, width=width)


def justify(d, words, f, x, y, max_w, lh, fill):
    """Iki yana yaslanmis paragraf (son satir sola)."""
    lines, cur = [], []
    for w_ in words:
        if cur and f.getlength(" ".join(cur + [w_])) > max_w:
            lines.append(cur)
            cur = [w_]
        else:
            cur.append(w_)
    if cur:
        lines.append(cur)
    for i, ln in enumerate(lines):
        if i == len(lines) - 1 or len(ln) == 1:
            d.text((x, y), " ".join(ln), font=f, fill=fill)
        else:
            ws = [f.getlength(t) for t in ln]
            gap = (max_w - sum(ws)) / (len(ln) - 1)
            xx = x
            for t, wd in zip(ln, ws):
                d.text((xx, y), t, font=f, fill=fill)
                xx += wd + gap
        y += lh
    return y


def low(text, L):
    """Turkce kucuk harf (I -> ı, İ -> i)."""
    return (text.replace("I", "ı").replace("İ", "i") if L == "tr" else text).lower()


def pick_lang(lang, rng):
    if lang == "tr":
        return "tr"
    if lang == "en":
        return "en"
    return "tr" if rng.random() < 0.6 else "en"


AVOID = set()  # son kullanilan sozler (render_design doldurur)


def fresh(pool, rng, key=lambda x: x):
    """Son kullanilanlari atlayarak sec; hepsi kullanildiysa herhangi biri."""
    ok = [p for p in pool if key(p) not in AVOID]
    return rng.choice(ok or pool)


def headline(brand, L, rng):
    pool = HEAD[L]["all"] + HEAD[L].get(brand, [])
    return fresh(pool, rng, key=lambda ls: " ".join(ls))


def draw_head(d, lines, f, x, y, fill, track, lh, anchor="l", stagger=0):
    for i, ln in enumerate(lines):
        dx = stagger * (i % 2) if anchor == "l" else -stagger * (i % 2)
        tdraw(d, x + dx, y, ln, f, fill, track, anchor)
        y += lh
    return y


def draw_tagline(d, brand, L, x, y, fill, anchor="l", name=True):
    if name:
        tdraw(d, x, y, BRAND_NAME[brand], F("outfit", 46, 600), fill, anchor=anchor)
        y += 64
    for ln in TAGLINE[brand][L]:
        tdraw(d, x, y, ln, F("outfit", 34, 300), fill, anchor=anchor)
        y += 44
    return y


# ------------------------------------------------------------------ sablonlar
def side(src, extras, brand, L, rng):
    pw = 640
    out = paper(W, H, LIGHT, rng, amount=2.5)
    out.paste(photo(src, pw, H, grain=14, rng=rng), (0, 0))
    tags, paras = SIDE[brand][L]
    tag = fresh(tags, rng, key=lambda t: low(t, L))
    para = rng.choice(paras)
    # yatay ciz, sonra 90 derece dondur (asagidan yukari okunur)
    BW, BH = 880, 430
    blk = Image.new("RGBA", (BW, BH), (0, 0, 0, 0))
    d = ImageDraw.Draw(blk)
    fb = F("archivo", 50, 800, 72)
    d.text((0, 0), SHORT[brand], font=fb, fill=CRIMSON)
    tdraw(d, BW, 0, tag, fb, CRIMSON, anchor="r")
    yb = justify(d, para.split(), F("archivo", 50, 800, 68), 0, 92, BW, 47, CRIMSON)
    blk = blk.crop((0, 0, BW, min(BH, int(yb) + 12)))
    BH = blk.height
    blk = blk.rotate(90, resample=Image.BICUBIC, expand=True)
    out.paste(blk, (pw + (W - pw - BH) // 2 + 10, (H - BW) // 2), blk)
    return out, low(tag, L)


def stack(src, extras, brand, L, rng):
    out = paper(W, H, rng.choice(RED), rng, amount=4.0)
    img = load_image(src)
    portrait = img.shape[0] >= img.shape[1]
    pw, ph = (520, 690) if portrait else (700, 480)
    lines = headline(brand, L, rng)
    f, size = fit_font(lines, "outfit", 500, 820, 200, -0.04)
    head_bottom = 250 + int(size * 0.86) * (len(lines) - 1) + int(size * 1.05)
    cx, cy = 520, head_bottom + 110 + ph // 2
    for ang, col, dx, dy in ((rng.uniform(-11, -6), (232, 226, 214), -30, 20), (rng.uniform(5, 9), (240, 236, 228), 40, -10)):
        sh = sheet(pw + 40, ph + 40, col, rng, edge=2)
        paste_center(out, rot(sh, ang), cx + dx, cy + dy, blur=16, opacity=0.4)
    front = print_card(photo(img, pw, ph), border=0)
    paste_center(out, rot(front, rng.uniform(-2, 2)), cx, cy, blur=20, opacity=0.5)
    tp = rot(tape(150, 46, rng), rng.uniform(20, 35))
    out.paste(tp, (int(cx - pw / 2 - 40), int(cy - ph / 2 - 10)), tp)
    tp = rot(tape(130, 42, rng), rng.uniform(-80, -65))
    out.paste(tp, (int(cx + pw / 2 - 30), int(cy + ph / 6)), tp)
    d = ImageDraw.Draw(out)
    draw_head(d, lines, f, 1010, 250, ONRED, -0.04 * size, int(size * 0.86), anchor="r", stagger=size * 0.25)
    pn = pin((196, 30, 40), 60)
    out.paste(pn, (int(cx + pw / 2 - 130), int(cy - ph / 2 - 78)), pn)
    draw_tagline(d, brand, L, 590, cy + ph // 2 + 105, ONRED)
    return out, " ".join(lines)


def frame(src, extras, brand, L, rng):
    out = paper(W, H, CREAM, rng, amount=2.0, folds=True)
    d = ImageDraw.Draw(out)
    lines = headline(brand, L, rng)
    f, size = fit_font(lines, "outfit", 600, 900, 240, -0.045)
    y = draw_head(d, lines, f, 80, 250, BORDO, -0.045 * size, int(size * 0.84), stagger=size * 0.6)
    bold, thin = SUB[brand][L]
    y = max(y + 30, 800)
    for i, ln in enumerate(bold):
        tdraw(d, 110, y + i * 56, ln, F("outfit", 48, 600), BORDO)
    for i, ln in enumerate(thin):
        tdraw(d, 1000, y + 70 + i * 46, ln, F("outfit", 36, 300), BORDO, anchor="r")
    box = (70, max(y + 200, 1040), 1010, 1690)
    outline_rounded(d, box, 130, BORDO, 3)
    g = 24
    pw, ph = box[2] - box[0] - 2 * g, box[3] - box[1] - 2 * g
    ph_img = rounded(photo(src, pw, ph), 110)
    out.paste(ph_img, (box[0] + g, box[1] + g), ph_img)
    for (x, y_, a) in ((box[0] - 20, box[1] - 30, rng.uniform(-40, -30)), (box[2] - 140, box[3] - 60, rng.uniform(-40, -30))):
        tp = rot(tape(170, 50, rng, color=(225, 225, 225), alpha=170), a)
        out.paste(tp, (int(x), int(y_)), tp)
    return out, " ".join(lines)


def trio(src, extras, brand, L, rng):
    if len(extras) < 2:
        return stack(src, extras, brand, L, rng)
    out = paper(W, H, CREAM, rng, amount=2.0, folds=True)
    d = ImageDraw.Draw(out)
    lines = headline(brand, L, rng)
    f, size = fit_font(lines, "outfit", 600, 760, 220, -0.045)
    hb = draw_head(d, lines, f, 1010, 250, BORDO, -0.045 * size, int(size * 0.84), anchor="r")
    cw, ch, gap = 312, 540, 22
    x0 = (W - 3 * cw - 2 * gap) // 2
    top = max(int(hb) + 120, 760)
    hl = " ".join(lines).lower().replace(" ", "")
    pool = [lb for lb in LABELS[L] if " ".join(lb).lower().replace(" ", "") != hl]  # baslikla ayni etiket olmasin
    labels = rng.sample(pool, 3)
    pins = [(196, 30, 40), (60, 60, 64), (196, 30, 40)]
    for i, src_i in enumerate([src] + list(extras[:2])):
        x = x0 + i * (cw + gap)
        outline_rounded(d, (x, top, x + cw, top + ch), 80, BORDO, 3)
        im = rounded(photo(src_i, cw - 36, ch - 36), 64)
        out.paste(im, (x + 18, top + 18), im)
        pn = pin(pins[i], 60)
        out.paste(pn, (x + cw // 2 - 62, top - 78), pn)
        ly = top + ch + 46
        for ln in labels[i]:
            tdraw(d, x + 6, ly, ln, F("outfit", 44, 500), BORDO)
            ly += 54
    return out, " ".join(lines)


def diary(src, extras, brand, L, rng):
    out = paper(W, H, rng.choice(RED), rng, amount=4.0)
    img = load_image(src)
    portrait = img.shape[0] >= img.shape[1]
    pw, ph = (640, 800) if portrait else (760, 520)
    cx, cy = 540, 900
    for ang, dx, dy, col in ((rng.uniform(-6, -2), -40, 30, (228, 220, 204)), (rng.uniform(2, 5), 30, 50, (236, 230, 216)),
                             (rng.uniform(-2, 1), 10, -20, (240, 236, 226))):
        sh = sheet(pw + 70, ph + 70, col, rng, edge=2)
        paste_center(out, rot(sh, ang), cx + dx, cy + dy, blur=14, opacity=0.35)
    paste_center(out, print_card(photo(img, pw, ph)), cx, cy, blur=18, opacity=0.45)
    d = ImageDraw.Draw(out)
    title = fresh(DIARY[L], rng, key=lambda t: low(t, L))
    tdraw(d, W / 2, 1480, title, F("mont", 50, 500), ONRED, track=3, anchor="c")
    now = datetime.datetime.now()
    sub = f"{now.day:02d}.{now.month:02d} — {SHORT[brand]} — {now.year}"
    tdraw(d, W / 2, 1556, sub, F("mont", 24, 600), ONRED, track=3, anchor="c")
    return out, low(title, L)


TEMPLATES = {"side_story": side, "stack_story": stack, "frame_story": frame, "trio_story": trio,
             "diary_story": diary}


def render_design(fmt, src, out_dir, brand, lang, rng, extras=(), avoid=()):
    AVOID.clear()
    AVOID.update(avoid)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    L = pick_lang(lang, rng)
    img, title = TEMPLATES[fmt](src, list(extras), brand, L, rng)
    p = out_dir / "story.jpg"
    img.convert("RGB").save(p, quality=92)
    prev = out_dir / "preview.jpg"
    img.convert("RGB").resize((304, 540), Image.LANCZOS).save(prev, quality=85)
    return {"path": str(p), "kind": "image", "preview": str(prev), "title": title, "lang": L}
