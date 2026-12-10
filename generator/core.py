# Brain Glitch - temel araclar: tuval, yazi, video yazici, renk donusumleri
import math
import subprocess
from pathlib import Path

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"

# Fiksasyon noktasinin standart yeri (ekranin ortasi, biraz yukari)
DOT = (540, 900)

_font_cache = {}


def font(size, weight="Black"):
    key = (size, weight)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(str(FONTS / f"Poppins-{weight}.ttf"), size)
    return _font_cache[key]


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def hexbgr255(h):
    r, g, b = hexrgb(h)
    return (int(b * 255), int(g * 255), int(r * 255))


# ---------------------------------------------------------------- cairo
def new_ctx(bg=None, w=W, h=H):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    if bg:
        ctx.set_source_rgb(*hexrgb(bg))
        ctx.paint()
    return surf, ctx


def surf_to_bgr(surf):
    surf.flush()
    stride = surf.get_stride()
    h, w = surf.get_height(), surf.get_width()
    arr = np.frombuffer(surf.get_data(), np.uint8).reshape(h, stride // 4, 4)
    return np.ascontiguousarray(arr[:, :w, :3])


def col(ctx, c, a=1.0):
    r, g, b = hexrgb(c)
    ctx.set_source_rgba(r, g, b, a)


def vgrad(ctx, y0, y1, stops, x0=0, x1=W):
    g = cairo.LinearGradient(0, y0, 0, y1)
    for off, c in stops:
        g.add_color_stop_rgb(off, *hexrgb(c))
    ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
    ctx.set_source(g)
    ctx.fill()


def circle(ctx, x, y, r, c, a=1.0):
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    col(ctx, c, a)
    ctx.fill()


def ellipse_path(ctx, x, y, rx, ry, angle=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    ctx.scale(rx, ry)
    ctx.new_path()
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def ellipse(ctx, x, y, rx, ry, c, a=1.0, angle=0.0):
    ellipse_path(ctx, x, y, rx, ry, angle)
    col(ctx, c, a)
    ctx.fill()


def poly(ctx, pts, c, a=1.0):
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    col(ctx, c, a)
    ctx.fill()


def glow(ctx, x, y, r, c, a=0.6):
    rg = cairo.RadialGradient(x, y, 0, x, y, r)
    cr, cg, cb = hexrgb(c)
    rg.add_color_stop_rgba(0, cr, cg, cb, a)
    rg.add_color_stop_rgba(1, cr, cg, cb, 0)
    ctx.new_path()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source(rg)
    ctx.fill()


def star_path(ctx, cx, cy, r, rot=-math.pi / 2, inner=0.382):
    ctx.new_path()
    for i in range(10):
        rr = r if i % 2 == 0 else r * inner
        a = rot + i * math.pi / 5
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        if i == 0:
            ctx.move_to(x, y)
        else:
            ctx.line_to(x, y)
    ctx.close_path()


def star(ctx, cx, cy, r, c, rot=-math.pi / 2):
    star_path(ctx, cx, cy, r, rot)
    col(ctx, c)
    ctx.fill()


# ---------------------------------------------------------------- renk
def complementary(bgr, chroma=1.2):
    """Ayni parlaklik, ters renk (Lab uzayinda a/b eksenini cevir)."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    L, a, b = cv2.split(lab)
    lut = np.clip(128 - (np.arange(256) - 128) * chroma, 0, 255).astype(np.uint8)
    out = cv2.merge([L, cv2.LUT(a, lut), cv2.LUT(b, lut)])
    return cv2.cvtColor(out, cv2.COLOR_LAB2BGR)


def luminance_gray(bgr):
    """Gercek parlakliga gore siyah-beyaz (Lab L kanali)."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0]
    flat = np.full_like(L, 128)
    return cv2.cvtColor(cv2.merge([L, flat, flat]), cv2.COLOR_LAB2BGR)


def draw_dot(frame, x=DOT[0], y=DOT[1], r=17):
    cv2.circle(frame, (x, y), r + 6, (255, 255, 255), -1, cv2.LINE_AA)
    cv2.circle(frame, (x, y), r, (40, 30, 230), -1, cv2.LINE_AA)
    return frame


def draw_cross(frame, x=DOT[0], y=DOT[1], s=26, color=(0, 0, 0), t=7):
    cv2.line(frame, (x - s, y), (x + s, y), color, t, cv2.LINE_AA)
    cv2.line(frame, (x, y - s), (x, y + s), color, t, cv2.LINE_AA)
    return frame


def soft_blur(frame, sigma=6, darken=0.35):
    small = cv2.resize(frame, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), sigma)
    big = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    return cv2.convertScaleAbs(big, alpha=darken, beta=0)


# ---------------------------------------------------------------- yazi
def wrap(text, f, max_w):
    """Dengeli satir bolme: satir sayisi ayni kalacak en dar genisligi bul."""
    lines = _greedy(text, f, max_w)
    if len(lines) > 1:
        lo, hi = 100, max_w
        while hi - lo > 8:
            mid = (lo + hi) // 2
            if len(_greedy(text, f, mid)) <= len(lines):
                hi = mid
            else:
                lo = mid
        lines = _greedy(text, f, hi)
    return lines


def _greedy(text, f, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


class TextPatch:
    """Onceden cizilmis yazi parcasi; kareye hizli alfa karistirma ile basilir."""

    def __init__(self, text, size=76, fill=(255, 255, 255), stroke=(0, 0, 0),
                 stroke_w=None, weight="Black", max_w=960, gap=1.08, upper=True):
        if upper:
            text = text.upper()
        f = font(size, weight)
        sw = stroke_w if stroke_w is not None else max(3, size // 9)
        lines = wrap(text, f, max_w)
        asc, desc = f.getmetrics()
        lh = int((asc + desc) * gap)
        widths = [int(f.getlength(l)) for l in lines]
        pad = sw + 6
        w = max(widths) + 2 * pad
        h = lh * len(lines) + 2 * pad
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for i, l in enumerate(lines):
            x = (w - widths[i]) // 2
            d.text((x, pad + i * lh), l, font=f, fill=fill + (255,),
                   stroke_width=sw, stroke_fill=(stroke + (255,)) if stroke else None)
        arr = np.array(img)
        self.rgb16 = arr[:, :, 2::-1].astype(np.uint16)  # BGR
        self.a = arr[:, :, 3:4].astype(np.uint16)
        self.h, self.w = arr.shape[:2]

    def blend(self, frame, cx, cy):
        x0, y0 = int(cx - self.w / 2), int(cy - self.h / 2)
        fx0, fy0 = max(0, x0), max(0, y0)
        fx1, fy1 = min(frame.shape[1], x0 + self.w), min(frame.shape[0], y0 + self.h)
        if fx1 <= fx0 or fy1 <= fy0:
            return frame
        px0, py0 = fx0 - x0, fy0 - y0
        roi = frame[fy0:fy1, fx0:fx1]
        a = self.a[py0:py0 + (fy1 - fy0), px0:px0 + (fx1 - fx0)]
        rgb = self.rgb16[py0:py0 + (fy1 - fy0), px0:px0 + (fx1 - fx0)]
        roi[:] = ((roi.astype(np.uint16) * (255 - a) + rgb * a + 127) // 255).astype(np.uint8)
        return frame


class Overlay:
    """Birden fazla yazi parcasini tek bir seffaf katmanda toplar (alfa 'over')."""

    def __init__(self):
        self.items = []
        self.built = None

    def add(self, patch, cx, cy):
        self.items.append((patch, int(cx), int(cy)))
        self.built = None
        return int(cy + patch.h / 2)

    def _build(self):
        y0 = max(0, min(cy - p.h // 2 for p, _, cy in self.items))
        y1 = min(H, max(cy - p.h // 2 + p.h for p, _, cy in self.items))
        P = np.zeros((y1 - y0, W, 3), np.uint32)
        A = np.zeros((y1 - y0, W, 1), np.uint32)
        for p, cx, cy in self.items:
            x0, py0 = cx - p.w // 2, cy - p.h // 2 - y0
            fx0, fy0 = max(0, x0), max(0, py0)
            fx1, fy1 = min(W, x0 + p.w), min(y1 - y0, py0 + p.h)
            if fx1 <= fx0 or fy1 <= fy0:
                continue
            a = p.a[fy0 - py0:fy1 - py0, fx0 - x0:fx1 - x0].astype(np.uint32)
            rgb = p.rgb16[fy0 - py0:fy1 - py0, fx0 - x0:fx1 - x0].astype(np.uint32)
            P[fy0:fy1, fx0:fx1] = P[fy0:fy1, fx0:fx1] * (255 - a) // 255 + rgb * a
            A[fy0:fy1, fx0:fx1] = A[fy0:fy1, fx0:fx1] * (255 - a) // 255 + a
        self.built = (y0, y1, P, 255 - A)

    def blend(self, frame):
        if not self.items:
            return frame
        if self.built is None:
            self._build()
        y0, y1, P, inv = self.built
        roi = frame[y0:y1]
        roi[:] = ((roi.astype(np.uint32) * inv + P + 127) // 255).astype(np.uint8)
        return frame


_countdown_cache = {}


def countdown_patch(n, size=110):
    key = (n, size)
    if key not in _countdown_cache:
        _countdown_cache[key] = TextPatch(str(n), size=size, upper=False)
    return _countdown_cache[key]


# ---------------------------------------------------------------- video
class VideoWriter:
    def __init__(self, path):
        self.path = str(path)
        self.n = 0
        self.events = []  # (zaman_sn, tur) -> ses efektleri icin
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", self.path],
            stdin=subprocess.PIPE)

    @property
    def t(self):
        return self.n / FPS

    def mark(self, kind):
        self.events.append((self.t, kind))

    def write(self, frame, n=1):
        b = frame if isinstance(frame, (bytes, bytearray)) else frame.tobytes()
        for _ in range(n):
            self.p.stdin.write(b)
        self.n += n

    def hold(self, frame, seconds):
        self.write(frame, max(1, round(seconds * FPS)))

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("ffmpeg video encode failed")


def mux(video, wav, out):
    r = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(wav),
         "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
         "-movflags", "+faststart", str(out)])
    if r.returncode != 0:
        raise RuntimeError("ffmpeg mux failed")


# ---------------------------------------------------------------- ortak sahneler
def countdown_hold(writer, base, seconds, cy=520, tick=True):
    """Statik kare + her saniye geri sayim."""
    for s in range(seconds, 0, -1):
        if tick:
            writer.mark("tick" if s > 3 else "tick_hi")
        fr = base.copy()
        countdown_patch(s).blend(fr, W // 2, cy)
        writer.hold(fr, 1.0)


def explain_card(bg_frame, title, body, footer="Follow for a new brain glitch every day"):
    fr = soft_blur(bg_frame, sigma=7, darken=0.32)
    t = TextPatch(title, size=84, fill=(255, 214, 10))
    b = TextPatch(body, size=52, weight="SemiBold", upper=False, max_w=900, gap=1.18,
                  stroke_w=3)
    f = TextPatch(footer, size=42, weight="ExtraBold", upper=False, fill=(255, 255, 255),
                  stroke_w=3)
    top = 520
    t.blend(fr, W // 2, top)
    b.blend(fr, W // 2, top + t.h // 2 + 40 + b.h // 2)
    f.blend(fr, W // 2, top + t.h // 2 + 40 + b.h + 90 + f.h // 2)
    return fr
