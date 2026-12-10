# GAYA / Agartha - "Tas & Isik" kimligiyle Instagram icerigi uretir
# Formatlar: photo_post, tas_post, tas_reel, photo_story_raw, photo_story, tas_story,
#            video_reel, tas_video_reel, video_story
import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
W, H, FPS = 1080, 1920, 30

# Tas & Isik renkleri (BGR)
OBSIDIAN = (14, 16, 18)
CREAM = (228, 240, 248)
GOLD = (158, 208, 234)
MIST = (168, 180, 190)

BRANDS = {
    "gaya": {"logo": "GAYA", "track": 34, "sub": "DESIGN · CYPRUS", "handle": "@gaya.cyprus",
             "cta": ["TEKLİF İÇİN DM", "SİZE ÖZEL TASARIM", "RENGİNİ BİRLİKTE SEÇELİM"]},
    "agartha": {"logo": "AGARTHA", "track": 26, "sub": "WORKSHOP · CYPRUS", "handle": "@agartha_workshop_cyprus",
                "cta": ["ATÖLYEYE UĞRAYIN", "SİPARİŞ İÇİN DM", "UĞRAYIN · DOKUNUN · SEÇİN"]},
}

# Kursat: gonderi (post) yok; Reels videodan, Story bol ve cesitli
REEL_FORMATS = {"image": ["tas_reel"], "video": ["video_reel", "tas_video_reel"]}
# tasarim sablonlari (ig_design): Kursat'in ornek verdigi tarzda, kisa marka sozleriyle
DESIGN_FORMATS = ["side_story", "stack_story", "frame_story", "trio_story", "diary_story"]
STORY_FORMATS = {"image": ["photo_story_raw", "photo_story", "tas_story", "card_story", "magazine_story"]
                 + DESIGN_FORMATS, "video": ["video_story", "tas_video_story"]}
IG_TYPE = {"photo_post": "post", "tas_post": "post", "tas_reel": "reel", "video_reel": "reel",
           "tas_video_reel": "reel", "photo_story_raw": "story", "photo_story": "story",
           "tas_story": "story", "video_story": "story", "tas_video_story": "story",
           "card_story": "story", "magazine_story": "story", **{f: "story" for f in DESIGN_FORMATS}}
PLACES = ["LEFKOŞA", "GİRNE", "İSKELE", "KIBRIS"]
ACCENT = {"gaya": (18, 16, 14), "agartha": (28, 46, 74)}  # baslik rengi (BGR): obsidyen / ceviz

_fonts = {}


def font(kind, size, weight):
    key = (kind, size, weight)
    if key not in _fonts:
        f = ImageFont.truetype(str(FONTS / ("CormorantGaramond.ttf" if kind == "serif" else "Montserrat.ttf")), size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        _fonts[key] = f
    return _fonts[key]


# ---------------------------------------------------------------- yazi katmanlari
class Layer:
    """Seffaf RGBA katman (tam kare); bir kez cizilir, karelere alfa ile karistirilir."""

    def __init__(self, w=W, h=H):
        self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)
        self._arr = None

    def text(self, txt, cx, y, f, color_bgr, track=0):
        color = (color_bgr[2], color_bgr[1], color_bgr[0], 255)
        if track:
            widths = [f.getlength(c) for c in txt]
            total = sum(widths) + track * (len(txt) - 1)
            x = cx - total / 2
            for c, wd in zip(txt, widths):
                self.d.text((x, y), c, font=f, fill=color)
                x += wd + track
            return total
        wd = f.getlength(txt)
        self.d.text((cx - wd / 2, y), txt, font=f, fill=color)
        return wd

    def line(self, cx, y, w, color_bgr, t=2):
        color = (color_bgr[2], color_bgr[1], color_bgr[0], 255)
        self.d.rectangle([cx - w / 2, y, cx + w / 2, y + t - 1], fill=color)

    def rect(self, box, color_bgr, t=2):
        color = (color_bgr[2], color_bgr[1], color_bgr[0], 255)
        self.d.rectangle(box, outline=color, width=t)

    def arrays(self):
        if self._arr is None:
            a = np.array(self.img)
            ys = np.where(a[:, :, 3].any(axis=1))[0]
            y0, y1 = (int(ys[0]), int(ys[-1]) + 1) if len(ys) else (0, 1)
            rgb = a[y0:y1, :, 2::-1].astype(np.uint16)
            al = a[y0:y1, :, 3:4].astype(np.uint16)
            self._arr = (y0, y1, rgb, al)
        return self._arr

    def blend(self, frame, alpha=1.0, dy=0):
        y0, y1, rgb, al = self.arrays()
        if alpha <= 0:
            return frame
        y0 += int(dy)
        y1 += int(dy)
        if y0 < 0 or y1 > frame.shape[0]:
            return frame
        a = al if alpha >= 1 else (al * alpha).astype(np.uint16)
        roi = frame[y0:y1]
        roi[:] = ((roi.astype(np.uint16) * (255 - a) + rgb * a + 127) // 255).astype(np.uint8)
        return frame


def scrim(frame, y0, y1, strength=0.55):
    """Yazi arkasi yumusak koyu plaka (kenarsiz)."""
    h = frame.shape[0]
    y0, y1 = max(0, int(y0)), min(h, int(y1))
    if y1 <= y0:
        return frame
    prof = np.ones(y1 - y0, np.float32)
    ramp = min(90, (y1 - y0) // 3)
    if ramp > 0:
        prof[:ramp] = np.linspace(0, 1, ramp)
        prof[-ramp:] = np.linspace(1, 0, ramp)
    m = (1 - strength * prof)[:, None, None]
    frame[y0:y1] = (frame[y0:y1].astype(np.float32) * m).astype(np.uint8)
    return frame


def headline_layer(brand, label, t1, t2, top=300):
    """Etiket (altin, aralikli) + kil cizgi + iki satir serif baslik. Doner: (katman, alt_y)."""
    L = Layer()
    L.line(W / 2, top, 70, GOLD, 2)
    L.text(label.upper(), W / 2, top + 22, font("sans", 26, 500), GOLD, track=9)
    y = top + 22 + 32 + 40
    big = font("serif", 76 if len(t1) > 14 or t2 else 92, 600)
    for i, (txt, c) in enumerate([(t1, CREAM), (t2, GOLD)]):
        if not txt:
            continue
        lines = _wrap(txt, big, W - 2 * 65)
        for ln in lines:
            L.text(ln, W / 2, y, big, c)
            y += int(big.size * 1.13)
    return L, y + 10


def _wrap(text, f, max_w):
    words, out, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= max_w or not cur:
            cur = t
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out[:2]


def logo_layer(brand, cta, show_cta=True, top=560):
    b = BRANDS[brand]
    L = Layer()
    L.text(b["logo"], W / 2, top, font("serif", 110, 500), CREAM, track=b["track"])
    L.line(W / 2, top + 150, 240, GOLD, 2)
    L.text(b["sub"], W / 2, top + 180, font("sans", 26, 500), GOLD, track=9)
    if show_cta:
        f = font("sans", 28, 600)
        wd = sum(f.getlength(c) for c in cta) + 8 * (len(cta) - 1)
        bx0, bx1 = W / 2 - wd / 2 - 48, W / 2 + wd / 2 + 48
        L.rect([bx0, top + 330, bx1, top + 330 + 92], GOLD, 2)
        L.text(cta, W / 2, top + 330 + 28, f, GOLD, track=8)
    L.text(b["handle"], W / 2, top + (470 if show_cta else 290), font("sans", 30, 400), MIST)
    return L


# ---------------------------------------------------------------- goruntu
def load_image(path):
    im = Image.open(path)
    im = ImageOps.exif_transpose(im).convert("RGB")
    a = np.array(im)[:, :, ::-1]
    return np.ascontiguousarray(a)


def _grade_luts():
    x = np.arange(256, dtype=np.float32) / 255
    s = 0.5 + 0.5 * np.tanh(2.0 * (x - 0.5)) / np.tanh(1.0)
    y = 0.6 * s + 0.4 * x
    y = 0.035 + y * 0.955  # siyahlar hafif acik
    b = np.clip(y * 255 + 6 * (1 - x) ** 2, 0, 255)       # golgelere turkuaz
    g = np.clip(y * 255 + 3 * (1 - x) ** 2 + 2 * x ** 2, 0, 255)
    r = np.clip(y * 255 + 7 * x ** 2, 0, 255)             # isiklara sicak altin
    return [v.astype(np.uint8) for v in (b, g, r)]


_LUTS = _grade_luts()
_VIG = {}


def vignette(h, w):
    if (h, w) not in _VIG:
        yy, xx = np.mgrid[0:h // 4, 0:w // 4].astype(np.float32)
        d = np.sqrt(((xx - w / 8) / (w / 8)) ** 2 + ((yy - h / 8) / (h / 8)) ** 2)
        m = np.clip(1.0 - 0.32 * np.clip(d - 0.35, 0, None) ** 1.6, 0, 1)
        m = cv2.resize(m, (w, h))
        _VIG[(h, w)] = (np.dstack([m] * 3) * 255).astype(np.uint8)
    return _VIG[(h, w)]


def grade(img):
    b, g, r = cv2.split(img)
    out = cv2.merge([cv2.LUT(b, _LUTS[0]), cv2.LUT(g, _LUTS[1]), cv2.LUT(r, _LUTS[2])])
    hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV)
    hsv[:, :, 1] = cv2.multiply(hsv[:, :, 1], 1.1)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return cv2.multiply(out, vignette(*out.shape[:2]), scale=1 / 255)


_GRAIN = None


def grain(frame, i):
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(7)
        _GRAIN = [rng.integers(0, 10, (H, W, 1), dtype=np.uint8).repeat(3, 2) for _ in range(4)]
    g = _GRAIN[i % 4]
    if frame.shape[:2] != g.shape[:2]:
        return frame
    return cv2.subtract(cv2.add(frame, g), 5)


def cover(img, w, h):
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih)
    r = cv2.resize(img, (max(w, round(iw * s)), max(h, round(ih * s))), interpolation=cv2.INTER_AREA)
    y0, x0 = (r.shape[0] - h) // 2, (r.shape[1] - w) // 2
    return np.ascontiguousarray(r[y0:y0 + h, x0:x0 + w])


def fit(img, w, h):
    ih, iw = img.shape[:2]
    s = min(w / iw, h / ih)
    return cv2.resize(img, (round(iw * s), round(ih * s)), interpolation=cv2.INTER_AREA)


def blurred_bg(img, w=W, h=H, dark=0.42):
    small = cover(img, w // 6, h // 6)
    small = cv2.GaussianBlur(small, (0, 0), 6)
    return cv2.convertScaleAbs(cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR), alpha=dark)


def push(img, t, z0=1.0, z1=1.06, cx=0.5, cy=0.5):
    """Yavas itme: img zaten W x H; t 0..1."""
    z = z0 + (z1 - z0) * t
    M = cv2.getRotationMatrix2D((W * cx, H * cy), 0, z)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def curtain(frame, p):
    """Ortadaki altin cizgiden siyah barlar yukari-asagi acilir. p: 0 kapali, 1 acik."""
    e = ease(p)
    half = int((H / 2) * (1 - e))
    if half > 0:
        frame[:half] = OBSIDIAN
        frame[H - half:] = OBSIDIAN
        a = max(0.0, 1 - e * 1.3)
        if a > 0:
            for y in (half, H - half - 2):
                y = min(max(y, 0), H - 2)
                frame[y:y + 2] = (frame[y:y + 2] * (1 - a) + np.array(GOLD) * a).astype(np.uint8)
    return frame


def framed(bg, img, p, box=(110, 330, 970, 1250)):
    """Cerceve icinde cerceve: bulanik zemin ustunde 3px altin kenarli pencere, ortadan dikey acilir."""
    x0, y0, x1, y1 = box
    win = fit(img, x1 - x0, y1 - y0)
    wh, ww = win.shape[:2]
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    wx0, wy0 = cx - ww // 2, cy - wh // 2
    e = ease(p)
    vis = max(2, int(wh * e))
    vy0 = wy0 + (wh - vis) // 2
    out = bg.copy()
    out[vy0:vy0 + vis, wx0:wx0 + ww] = win[(wh - vis) // 2:(wh - vis) // 2 + vis]
    cv2.rectangle(out, (wx0 - 3, vy0 - 3), (wx0 + ww + 2, vy0 + vis + 2), GOLD, 3)
    return out


# ---------------------------------------------------------------- kodlayici
class Enc:
    def __init__(self, path, audio_src=None, duration=None):
        self.path, self.audio_src, self.duration = str(path), audio_src, duration
        self.tmp = self.path + ".v.mp4"
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", self.tmp], stdin=subprocess.PIPE)
        self.n = 0

    def write(self, frame, n=1):
        b = frame.tobytes()
        for _ in range(n):
            self.p.stdin.write(b)
        self.n += n

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("video encode failed")
        dur = self.n / FPS
        if self.audio_src:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", self.tmp, "-i", self.audio_src,
                   "-filter_complex", "[1:a]apad[a]", "-map", "0:v", "-map", "[a]", "-t", f"{dur:.3f}",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", self.path]
        else:  # sessiz ses kanali (muzik Instagram'da eklenir)
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", self.tmp, "-f", "lavfi", "-i",
                   "anullsrc=r=44100:cl=stereo", "-t", f"{dur:.3f}", "-c:v", "copy", "-c:a", "aac",
                   "-b:a", "96k", "-shortest", "-movflags", "+faststart", self.path]
        r = subprocess.run(cmd)
        Path(self.tmp).unlink(missing_ok=True)
        if r.returncode != 0:
            raise RuntimeError("audio mux failed")
        return dur


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format",
                        str(path)], capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    a = any(s.get("codec_type") == "audio" for s in j.get("streams", []))
    w, h = int(v.get("width", 0)), int(v.get("height", 0))
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    if abs(rot) in (90, 270):
        w, h = h, w
    return {"w": w, "h": h, "dur": float(j.get("format", {}).get("duration", 0) or 0), "audio": a}


def video_frames(path, max_s, mode="cover"):
    """ffmpeg ile 1080x1920 BGR kareler uretir (cover ya da bulanik zeminli fit)."""
    if mode == "cover":
        vf = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    else:
        vf = (f"fps={FPS},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"boxblur=24:2,eq=brightness=-0.18[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
    p = subprocess.Popen(["ffmpeg", "-loglevel", "quiet", "-t", str(max_s), "-i", str(path), "-filter_complex", vf,
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL)
    size = W * H * 3
    try:
        while True:
            b = p.stdout.read(size)
            if len(b) < size:
                break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


def _aspect_mode(w, h):
    r = w / max(1, h)
    return "cover" if 0.5 <= r <= 0.66 else "fit"


# ---------------------------------------------------------------- formatlar
def render(fmt, src, out_dir, brand, text, rng, src_type, extras=None, overlay=False, lang="tr+en", avoid=()):
    """text: {label, title1, title2, cta, price}. extras: kolaj icin diger fotograflar.
    overlay=False: gorsellerde hic yazi yok (Kursat'in tercihi); metin sadece aciklama/hashtag'e gider."""
    if fmt in DESIGN_FORMATS:  # kendi kisa sozleriyle gelir, aciklama metnine bakmaz
        from .ig_design import render_design
        res = render_design(fmt, src, out_dir, brand, lang, rng, extras or [], avoid)
        res["ig_type"], res["format"] = "story", fmt
        return res
    if not overlay:
        text = None
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fn = globals()["_" + fmt]
    if fmt in ("card_story", "magazine_story"):
        res = fn(src, out_dir, brand, text, rng, extras or [])
    else:
        res = fn(src, out_dir, brand, text, rng)
    res["ig_type"] = IG_TYPE[fmt]
    res["format"] = fmt
    return res


def _save_jpg(img, path):
    cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 92])


def _preview(img, out_dir):
    p = out_dir / "preview.jpg"
    cv2.imwrite(str(p), cv2.resize(img, (img.shape[1] * 540 // img.shape[0] if img.shape[0] > img.shape[1] else 540,
                                         540 if img.shape[0] > img.shape[1] else img.shape[0] * 540 // img.shape[1])),
                [cv2.IMWRITE_JPEG_QUALITY, 85])
    return str(p)


def _photo_post(src, out_dir, brand, text, rng):
    img = load_image(src)
    h, w = img.shape[:2]
    r = w / h
    if r < 0.8:      # dikey: 4:5'e kirp
        nh = int(w / 0.8)
        y0 = (h - nh) // 2
        img = img[y0:y0 + nh]
    elif r > 1.91:   # cok yatay: 1.91'e kirp
        nw = int(h * 1.91)
        x0 = (w - nw) // 2
        img = img[:, x0:x0 + nw]
    img = cv2.resize(img, (1080, round(1080 * img.shape[0] / img.shape[1])), interpolation=cv2.INTER_AREA)
    p = out_dir / "post.jpg"
    _save_jpg(img, p)
    return {"path": str(p), "kind": "image", "preview": _preview(img, out_dir)}


def _tas_post(src, out_dir, brand, text, rng):
    """4:5 tasarimli gorsel: koyu zemin, altin cerceveli foto, etiket ve baslik."""
    PW, PH = 1080, 1350
    img = grade(load_image(src))
    bg = blurred_bg(img, PW, PH, dark=0.3)
    bg[:] = cv2.addWeighted(bg, 0.55, np.full_like(bg, OBSIDIAN), 0.45, 0)
    win = fit(img, PW - 2 * 90, 800)
    wh, ww = win.shape[:2]
    x0, y0 = (PW - ww) // 2, 430 + (800 - wh) // 2
    bg[y0:y0 + wh, x0:x0 + ww] = win
    cv2.rectangle(bg, (x0 - 3, y0 - 3), (x0 + ww + 2, y0 + wh + 2), GOLD, 3)
    L = Layer(PW, PH)
    L.line(PW / 2, 90, 70, GOLD, 2)
    L.text(text["label"].upper(), PW / 2, 112, font("sans", 26, 500), GOLD, track=9)
    f = font("serif", 70, 600)
    L.text(text["title1"], PW / 2, 180, f, CREAM)
    if text.get("title2"):
        L.text(text["title2"], PW / 2, 262, f, GOLD)
    b = BRANDS[brand]
    L.text(b["logo"], PW / 2, PH - 118, font("serif", 44, 500), CREAM, track=b["track"] // 2)
    L.text(b["handle"], PW / 2, PH - 58, font("sans", 24, 400), MIST)
    L.blend(bg)
    p = out_dir / "post.jpg"
    _save_jpg(bg, p)
    return {"path": str(p), "kind": "image", "preview": _preview(bg, out_dir)}


def _photo_story_raw(src, out_dir, brand, text, rng):
    img = cover(load_image(src), W, H)
    p = out_dir / "story.jpg"
    _save_jpg(img, p)
    return {"path": str(p), "kind": "image", "preview": _preview(img, out_dir)}


def _photo_story(src, out_dir, brand, text, rng):
    img = grade(load_image(src))
    if text is None:  # yazisiz: foto ortada, altin cerceve
        out = framed(blurred_bg(img), img, 1.0, box=(80, 250, 1000, 1670))
    else:
        out = framed(blurred_bg(img), img, 1.0, box=(90, 330, 990, 1500))
        b = BRANDS[brand]
        L = Layer()
        L.text(b["logo"], W / 2, 150, font("serif", 54, 500), CREAM, track=b["track"] // 2)
        L.line(W / 2, 228, 70, GOLD, 2)
        L.text(text["label"].upper(), W / 2, 248, font("sans", 24, 500), GOLD, track=8)
        L.blend(out)
    p = out_dir / "story.jpg"
    _save_jpg(out, p)
    return {"path": str(p), "kind": "image", "preview": _preview(out, out_dir)}


def _photo_motion(src, out_dir, brand, text, rng, total, with_card):
    img = grade(load_image(src))
    h, w = img.shape[:2]
    portrait = h / w >= 1.15
    base = cover(img, W, H) if portrait else None
    bg = blurred_bg(img)
    if text is None:  # yazisiz: baslik ve kapanis karti yok
        hl, hl_bottom, card, with_card = None, 180, None, False
    else:
        hl, hl_bottom = headline_layer(brand, text["label"], text["title1"], text.get("title2"))
        card = logo_layer(brand, text.get("cta") or BRANDS[brand]["cta"][0])
    enc = Enc(out_dir / "video.mp4")
    main_end = total - (3.0 if with_card else 0)
    split = main_end * 0.55 if portrait else 0
    cxs, cys = rng.uniform(0.4, 0.6), rng.uniform(0.42, 0.55)
    hl_end = split if portrait else main_end
    box = ((110, 330, 970, 1250) if portrait else (90, int(hl_bottom) + 70, 990, 1250)) if hl else \
        ((90, 260, 990, 1660) if portrait else (60, 420, 1020, 1500))
    win_src = fit(img, box[2] - box[0], box[3] - box[1])
    n = int(total * FPS)
    last = None
    for i in range(n):
        t = i / FPS
        if t < main_end:
            if portrait and t < split:
                fr = push(base, t / split, 1.0, 1.07, cxs, cys)
            else:
                fr = framed(bg, win_src, (t - split) / 0.9, box)
                if portrait and t - split < 0.5:  # capraz gecis
                    a = (t - split) / 0.5
                    fr = cv2.addWeighted(push(base, 1.0, 1.0, 1.07, cxs, cys), 1 - a, fr, a, 0)
            # baslik: 0.4 sn'de yukselir, bolum sonundan once soner
            ta = t - 0.4
            if hl is not None and 0 <= ta and t < hl_end - 0.2:
                a_in = ease(ta / 0.8)
                a_out = 1 - ease((t - (hl_end - 0.7)) / 0.5) if t > hl_end - 0.7 else 1
                a = a_in * a_out
                scrim(fr, 230, hl_bottom + 60, 0.55 * a)
                hl.blend(fr, a, dy=18 * (1 - a_in))
            if t < 1.1:
                curtain(fr, t / 1.1)
        else:
            tc = t - main_end
            fr = np.empty((H, W, 3), np.uint8)
            fr[:] = OBSIDIAN
            if tc < 0.5 and last is not None:
                fr = cv2.addWeighted(last, 1 - tc / 0.5, fr, tc / 0.5, 0)
            card.blend(fr, ease((tc - 0.2) / 0.8), dy=18 * (1 - ease((tc - 0.2) / 0.8)))
        fr = grain(fr, i)
        if t < main_end:
            last = fr
        enc.write(fr)
    enc.close()
    prev_frame = push(base, 0.3, 1.0, 1.07) if portrait else framed(bg, win_src, 1, box)
    pf = prev_frame.copy()
    if hl is not None:
        scrim(pf, 230, hl_bottom + 60)
        hl.blend(pf)
    return {"path": str(out_dir / "video.mp4"), "kind": "video", "preview": _preview(pf, out_dir)}


def _tas_reel(src, out_dir, brand, text, rng):
    return _photo_motion(src, out_dir, brand, text, rng, total=rng.uniform(11, 13), with_card=True)


def _tas_story(src, out_dir, brand, text, rng):
    return _photo_motion(src, out_dir, brand, text, rng, total=7.0, with_card=False)


def _video_plain(src, out_dir, max_s):
    info = probe(src)
    mode = _aspect_mode(info["w"], info["h"])
    out = out_dir / "video.mp4"
    if mode == "cover":
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
    else:
        vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=24:2,"
              f"eq=brightness=-0.18[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS}")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-t", str(max_s), "-i", str(src)]
    if not info["audio"]:
        cmd += ["-f", "lavfi", "-t", str(max_s), "-i", "anullsrc=r=44100:cl=stereo"]
    cmd += ["-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "0:a" if info["audio"] else "1:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)]
    if subprocess.run(cmd).returncode != 0:
        raise RuntimeError("video convert failed")
    fr = next(video_frames(out, 1.2), None)
    return {"path": str(out), "kind": "video", "preview": _preview(fr, out_dir) if fr is not None else None}


def _video_reel(src, out_dir, brand, text, rng):
    return _video_plain(src, out_dir, 180)


def _video_story(src, out_dir, brand, text, rng):
    return _video_plain(src, out_dir, 59)


def _tas_video_story(src, out_dir, brand, text, rng):
    return _tas_video_reel(src, out_dir, brand, text, rng, max_len=15.0, with_card=False)


def _tas_video_reel(src, out_dir, brand, text, rng, max_len=60.0, with_card=True):
    info = probe(src)
    mode = _aspect_mode(info["w"], info["h"])
    max_s = min(max_len, info["dur"] or max_len)
    if text is None:  # yazisiz: sadece renk, gecis ve doku
        hl, hl_bottom, card, with_card = None, 0, None, False
    else:
        hl, hl_bottom = headline_layer(brand, text["label"], text["title1"], text.get("title2"))
        card = logo_layer(brand, text.get("cta") or BRANDS[brand]["cta"][0])
    enc = Enc(out_dir / "video.mp4", audio_src=str(src) if info["audio"] else None)
    last, first = None, None
    i = 0
    for fr in video_frames(src, max_s, mode):
        t = i / FPS
        fr = grade(fr)
        if hl is not None and 0.4 <= t < 4.6:
            a = ease((t - 0.4) / 0.8) * (1 - ease((t - 4.0) / 0.5) if t > 4.0 else 1)
            scrim(fr, 230, hl_bottom + 60, 0.55 * a)
            hl.blend(fr, a, dy=18 * (1 - ease((t - 0.4) / 0.8)))
        if t < 1.1:
            curtain(fr, t / 1.1)
        fr = grain(fr, i)
        if first is None and t >= 1.6:
            first = fr.copy()
        last = fr
        enc.write(fr)
        i += 1
    if last is None:
        raise RuntimeError("video okunamadi")
    for k in range(int(3.0 * FPS) if with_card else 0):
        tc = k / FPS
        fr = np.empty((H, W, 3), np.uint8)
        fr[:] = OBSIDIAN
        if tc < 0.5:
            fr = cv2.addWeighted(last, 1 - tc / 0.5, fr, tc / 0.5, 0)
        card.blend(fr, ease((tc - 0.2) / 0.8), dy=18 * (1 - ease((tc - 0.2) / 0.8)))
        enc.write(grain(fr, i + k))
    enc.close()
    return {"path": str(out_dir / "video.mp4"), "kind": "video",
            "preview": _preview(first if first is not None else last, out_dir)}


def compress_video(src, dst, max_s=180):
    """Kutuphanedeki buyuk videolari kucultur (1080 dikey, H.264)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-t", str(max_s), "-i", str(src),
           "-vf", "scale='min(1080,iw)':-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(dst)]
    return subprocess.run(cmd).returncode == 0


# ---------------------------------------------------------------- Kursat'in ornek story sablonlarina benzeyenler
def _paste_cover(canvas, img, x0, y0, x1, y1):
    canvas[y0:y1, x0:x1] = cover(img, x1 - x0, y1 - y0)


def _shadow(canvas, x0, y0, x1, y1, off=14, blur=22, strength=0.35):
    h, w = canvas.shape[:2]
    m = np.zeros((h // 4, w // 4), np.float32)
    cv2.rectangle(m, ((x0 + off) // 4, (y0 + off) // 4), ((x1 + off) // 4, (y1 + off) // 4), 1.0, -1)
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), blur / 4), (w, h))
    canvas[:] = (canvas.astype(np.float32) * (1 - strength * m[..., None])).astype(np.uint8)


def _collage_clean(src, out_dir, brand, rng, extras):
    """Yazisiz kolaj: sakin zemin, beyaz kenarli fotograflar, golge. 3+ foto varsa 1 buyuk + 2 kucuk."""
    bg_col = rng.choice([(86, 96, 104), (70, 78, 84), (110, 118, 124), (38, 44, 50)])
    out = np.empty((H, W, 3), np.uint8)
    out[:] = bg_col
    imgs = [load_image(src)] + [load_image(e) for e in extras[:2]]
    if len(imgs) >= 3:
        cards = [(60, 220, 1020, 1120), (60, 1160, 525, 1700), (555, 1160, 1020, 1700)]
    else:
        cards = [(60, 300, 1020, 1620)]
    m = 16  # beyaz kenar
    for i, (x0, y0, x1, y1) in enumerate(cards):
        _shadow(out, x0, y0, x1, y1)
        out[y0:y1, x0:x1] = (246, 246, 244)
        _paste_cover(out, grade(imgs[i]), x0 + m, y0 + m, x1 - m, y1 - m)
    p = out_dir / "story.jpg"
    _save_jpg(out, p)
    return {"path": str(p), "kind": "image", "preview": _preview(out, out_dir)}


def _card_story(src, out_dir, brand, text, rng, extras):
    """Katalog karti: buyuk kart (sol yazi, sag urun) + alta iki kucuk kart (answear tarzi)."""
    if text is None:
        return _collage_clean(src, out_dir, brand, rng, extras)
    b = BRANDS[brand]
    bg_col = rng.choice([(86, 96, 104), (70, 78, 84), (110, 118, 124)])  # sicak gri-bej
    out = np.empty((H, W, 3), np.uint8)
    out[:] = bg_col
    imgs = [load_image(src)] + [load_image(e) for e in extras[:2]]
    cards = [(60, 300, 1020, 1120)]
    if len(imgs) >= 3:
        cards += [(60, 1160, 525, 1640), (555, 1160, 1020, 1640)]
    for i, (x0, y0, x1, y1) in enumerate(cards):
        _shadow(out, x0, y0, x1, y1)
        out[y0:y1, x0:x1] = (248, 246, 244)
        split = x0 + int((x1 - x0) * 0.36) if i == 0 else x0 + 14
        _paste_cover(out, grade(imgs[min(i, len(imgs) - 1)]), split, y0 + (0 if i == 0 else 14), x1 - (0 if i == 0 else 14),
                     y1 - (0 if i == 0 else 14))
    L = Layer()
    x0, y0, x1, y1 = cards[0]
    lx = x0 + int((x1 - x0) * 0.18)
    L.text(b["logo"], lx, y0 + 50, font("serif", 52, 600), OBSIDIAN, track=b["track"] // 3)
    L.line(lx, y0 + 128, 60, GOLD, 2)
    L.text(text["label"].upper(), lx, y0 + 150, font("sans", 20, 600), (60, 60, 60), track=5)
    tf = font("serif", 50, 600)
    ty = y0 + 330
    for ln in _wrap((text["title1"] + " " + text.get("title2", "")).strip(), tf, int((x1 - x0) * 0.32)):
        L.text(ln, lx, ty, tf, ACCENT[brand])
        ty += 58
    if text.get("price"):
        L.text(text["price"], lx, y1 - 230, font("sans", 40, 700), OBSIDIAN)
    L.text("KIBRIS'TA, ELDE", lx, y1 - 140, font("sans", 18, 600), (90, 90, 90), track=4)
    L.text("ÜRETİLDİ", lx, y1 - 112, font("sans", 18, 600), (90, 90, 90), track=4)
    L.text(b["handle"], W / 2, 1700, font("sans", 22, 600), CREAM, track=3)
    L.blend(out)
    p = out_dir / "story.jpg"
    _save_jpg(out, p)
    return {"path": str(p), "kind": "image", "preview": _preview(out, out_dir)}


def _magazine_story(src, out_dir, brand, text, rng, extras):
    """Dergi kapagi: krem ust bant + buyuk baslik, tam foto, sagda polaroid serit, altta yer/hesap bandi."""
    b = BRANDS[brand]
    img = grade(load_image(src))
    out = cover(img, W, H)
    band_h = 560
    out[:band_h] = CREAM
    out[band_h - 14:band_h] = cv2.addWeighted(out[band_h - 14:band_h], 0.3,
                                              np.full_like(out[band_h - 14:band_h], GOLD), 0.7, 0)
    if extras:
        sx0, sx1, sy0 = 690, 1010, band_h - 40
        ph = 330
        n = min(2, len(extras))
        sy1 = sy0 + 30 + n * (ph + 22) + 60
        _shadow(out, sx0, sy0, sx1, sy1, off=10, blur=16, strength=0.4)
        out[sy0:sy1, sx0:sx1] = (250, 250, 250)
        for k, e in enumerate(extras[:n]):
            yy = sy0 + 24 + k * (ph + 22)
            _paste_cover(out, grade(load_image(e)), sx0 + 20, yy, sx1 - 20, yy + ph)
    bar0, bar1 = 1585, H
    out[bar0:bar1] = ACCENT[brand] if brand == "agartha" else OBSIDIAN
    L = Layer()
    hf = font("serif", 118 if len(text["title1"]) <= 12 else 96, 700)
    y = 120
    for ln in _wrap(text["title1"], hf, W - 120):
        L.text(ln, W / 2, y, hf, ACCENT[brand])
        y += int(hf.size * 1.0)
    if text.get("title2"):
        L.text(text["title2"], W / 2, y, font("serif", 72, 600), (110, 150, 180))
        y += 86
    tag = text["label"]  # yer adlari gorselde yok; aciklama ve hashtag'lerde
    L.text(tag.upper(), W / 2, min(y + 24, band_h - 80), font("sans", 28, 600), (70, 70, 70), track=8)
    L.text(b["handle"].upper(), W / 2, bar0 + 46, font("sans", 26, 600), CREAM, track=3)
    L.blend(out)
    p = out_dir / "story.jpg"
    _save_jpg(out, p)
    return {"path": str(p), "kind": "image", "preview": _preview(out, out_dir)}
