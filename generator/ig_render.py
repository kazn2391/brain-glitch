# GAYA / Agartha - "sanatsal, yazisiz" Instagram icerigi (v2)
# Kurallar (Kursat, Aralik 2026):
#   - Gorselde hic yazi, logo, kart yok. Metin sadece aciklama ve hashtag'de.
#   - Siyah ekranla acilis yok: ilk kare dogrudan kanca (en ilginc detay).
#   - Eski tasarim sablonlari ve "Tas & Isik" yazili bicimler iptal.
#   - Videolar donguye girer: son kare ilk kareye yumusakca baglanir.
# Bicimler:
#   Reels : art_photo_reel (foto), art_video_reel (video)
#   Story : art_photo_story, art_strips_story, art_still_story, art_duo_story (foto), art_video_story (video)
import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30

CREAM = (228, 240, 248)   # BGR
GOLD = (158, 208, 234)

REEL_FORMATS = {"image": ["art_photo_reel"], "video": ["art_video_reel"]}
STORY_FORMATS = {"image": ["art_photo_story", "art_strips_story", "art_still_story", "art_duo_story"],
                 "video": ["art_video_story"]}
DESIGN_FORMATS = []  # eski tasarim sablonlari iptal (geriye uyumluluk icin bos liste)
EXTRA_FORMATS = ("art_photo_reel", "art_duo_story")  # birden fazla foto kullananlar
IG_TYPE = {"art_photo_reel": "reel", "art_video_reel": "reel", "art_photo_story": "story",
           "art_strips_story": "story", "art_still_story": "story", "art_duo_story": "story",
           "art_video_story": "story"}


# ---------------------------------------------------------------- temel yardimcilar
def load_image(path, max_side=3200):
    im = Image.open(path)
    im = ImageOps.exif_transpose(im).convert("RGB")
    if max(im.size) > max_side:
        s = max_side / max(im.size)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    return np.ascontiguousarray(np.array(im)[:, :, ::-1])


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ease_io(t):  # yumusak giris-cikis (kamera hareketleri)
    t = min(1.0, max(0.0, t))
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def _grade_luts():
    x = np.arange(256, dtype=np.float32) / 255
    s = 0.5 + 0.5 * np.tanh(2.0 * (x - 0.5)) / np.tanh(1.0)
    y = 0.6 * s + 0.4 * x
    y = 0.03 + y * 0.96
    b = np.clip(y * 255 + 6 * (1 - x) ** 2, 0, 255)
    g = np.clip(y * 255 + 3 * (1 - x) ** 2 + 2 * x ** 2, 0, 255)
    r = np.clip(y * 255 + 7 * x ** 2, 0, 255)
    return [v.astype(np.uint8) for v in (b, g, r)]


_LUTS = _grade_luts()
_VIG = {}


def vignette(h, w, k=0.3):
    if (h, w, k) not in _VIG:
        yy, xx = np.mgrid[0:max(2, h // 4), 0:max(2, w // 4)].astype(np.float32)
        d = np.sqrt(((xx - w / 8) / (w / 8)) ** 2 + ((yy - h / 8) / (h / 8)) ** 2)
        m = np.clip(1.0 - k * np.clip(d - 0.35, 0, None) ** 1.6, 0, 1)
        m = cv2.resize(m, (w, h))
        _VIG[(h, w, k)] = (np.dstack([m] * 3) * 255).astype(np.uint8)
    return _VIG[(h, w, k)]


def grade(img, vig=True):
    b, g, r = cv2.split(img)
    out = cv2.merge([cv2.LUT(b, _LUTS[0]), cv2.LUT(g, _LUTS[1]), cv2.LUT(r, _LUTS[2])])
    hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV)
    hsv[:, :, 1] = cv2.multiply(hsv[:, :, 1], 1.12)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return cv2.multiply(out, vignette(*out.shape[:2]), scale=1 / 255) if vig else out


_GRAIN = None


def grain(frame, i):
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(7)
        _GRAIN = [rng.integers(0, 9, (H, W, 1), dtype=np.uint8).repeat(3, 2) for _ in range(4)]
    g = _GRAIN[i % 4]
    if frame.shape[:2] != g.shape[:2]:
        return frame
    return cv2.subtract(cv2.add(frame, g), 4)


def cover(img, w, h):
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih)
    r = cv2.resize(img, (max(w, round(iw * s)), max(h, round(ih * s))),
                   interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y0, x0 = (r.shape[0] - h) // 2, (r.shape[1] - w) // 2
    return np.ascontiguousarray(r[y0:y0 + h, x0:x0 + w])


def fit(img, w, h):
    ih, iw = img.shape[:2]
    s = min(w / iw, h / ih)
    return cv2.resize(img, (round(iw * s), round(ih * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)


def blurred_bg(img, w=W, h=H, dark=0.5):
    small = cover(img, w // 8, h // 8)
    small = cv2.GaussianBlur(small, (0, 0), 5)
    return cv2.convertScaleAbs(cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR), alpha=dark)


# ---------------------------------------------------------------- "en ilginc yer" bulucu
def interest_map(img, size=240):
    """Doku + renk + parlaklik: epoksi damarlari, ahsap desenleri, isik yansimalari one cikar."""
    ih, iw = img.shape[:2]
    s = size / max(ih, iw)
    sm = cv2.resize(img, (max(8, round(iw * s)), max(8, round(ih * s))), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY).astype(np.float32)
    lap = np.abs(cv2.Laplacian(gray, cv2.CV_32F, ksize=3))
    sat = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)[:, :, 1].astype(np.float32)
    hi = np.clip(gray - 200, 0, None) * 2
    m = lap / (lap.mean() + 1e-3) + 0.8 * sat / (sat.mean() + 1e-3) + 0.3 * hi / (hi.mean() + 1)
    # kenarlardaki telefon arayuzu / bos alanlar daha az onemli
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]].astype(np.float32)
    cen = 1 - 0.35 * (((xx / m.shape[1]) - 0.5) ** 2 * 4 + ((yy / m.shape[0]) - 0.5) ** 2 * 4) / 2
    m = cv2.GaussianBlur(m * cen, (0, 0), 3)
    return m, s


def best_windows(img, cw, n=2, min_dist=0.35):
    """Verilen genislikte (9:16) en ilginc n pencerenin merkezini dondurur (kaynak piksel)."""
    ih, iw = img.shape[:2]
    ch = min(ih, cw * H / W)
    cw = ch * W / H
    m, s = interest_map(img)
    ii = cv2.integral(m)
    ww, hh = max(2, int(cw * s)), max(2, int(ch * s))
    mh, mw = m.shape
    best = []
    cands = []
    step = max(1, min(ww, hh) // 8)
    for y in range(0, max(1, mh - hh + 1), step):
        for x in range(0, max(1, mw - ww + 1), step):
            v = ii[y + hh, x + ww] - ii[y, x + ww] - ii[y + hh, x] + ii[y, x]
            cands.append((v, (x + ww / 2) / s, (y + hh / 2) / s))
    cands.sort(key=lambda c: -c[0])
    for v, cx, cy in cands:
        if all(math.hypot(cx - bx, cy - by) > min_dist * max(iw, ih) for _, bx, by in best):
            best.append((v, cx, cy))
        if len(best) >= n:
            break
    while len(best) < n:
        best.append((0, iw / 2, ih / 2))
    return [(cx, cy) for _, cx, cy in best], cw


def view(img, cx, cy, cw):
    """Kaynakta (cx, cy) merkezli, cw genislikli 9:16 pencereyi 1080x1920'ye cizer (kenarlar yansitilir)."""
    sc = W / cw
    M = np.float32([[sc, 0, W / 2 - cx * sc], [0, sc, H / 2 - cy * sc]])
    interp = cv2.INTER_AREA if sc < 0.8 else cv2.INTER_LINEAR
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)


def clamp_view(img, cx, cy, cw):
    ih, iw = img.shape[:2]
    ch = cw * H / W
    if cw <= iw:
        cx = min(max(cx, cw / 2), iw - cw / 2)
    else:
        cx = iw / 2
    if ch <= ih:
        cy = min(max(cy, ch / 2), ih - ch / 2)
    else:
        cy = ih / 2
    return cx, cy


# ---------------------------------------------------------------- isik suzulmesi (parlak yuzeyde gezen isik)
_YY, _XX = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)


def light_sweep(frame, p, strength=0.55, width=0.07, angle=0.55):
    """p: 0..1 bandin konumu. Sadece aydinlik yerlerde parlar (epoksi/vernik yansimasi gibi)."""
    if p <= -0.2 or p >= 1.2:
        return frame
    pos = (_XX / (W / 4) * angle + _YY / (H / 4)) / (1 + angle)
    band = np.exp(-((pos - p) / width) ** 2)
    if band.max() < 0.02:
        return frame
    band = cv2.resize(band, (W, H), interpolation=cv2.INTER_LINEAR)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    k = (band * np.clip(gray * 1.3 - 0.15, 0, 1) * 255 * strength).astype(np.uint8)
    warm = cv2.merge([cv2.multiply(k, 0.86), cv2.multiply(k, 0.95), k])
    return cv2.add(frame, warm)


# ---------------------------------------------------------------- kodlayici
class Enc:
    def __init__(self, path):
        self.path = str(path)
        self.tmp = self.path + ".v.mp4"
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", self.tmp], stdin=subprocess.PIPE)
        self.n = 0
        self.first = None

    def write(self, frame):
        if self.first is None:
            self.first = frame.copy()
        self.p.stdin.write(frame.tobytes())
        self.n += 1

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("video encode failed")
        dur = self.n / FPS
        # sessiz ses kanali: muzik/trend ses Instagram'da eklenir
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", self.tmp, "-f", "lavfi", "-i",
               "anullsrc=r=44100:cl=stereo", "-t", f"{dur:.3f}", "-c:v", "copy", "-c:a", "aac",
               "-b:a", "96k", "-shortest", "-movflags", "+faststart", self.path]
        r = subprocess.run(cmd)
        Path(self.tmp).unlink(missing_ok=True)
        if r.returncode != 0:
            raise RuntimeError("audio mux failed")
        return dur


class LoopWriter:
    """Kareleri yazar; sondaki 'loop' kadar kareyi ilk kareye yumusakca karistirir (sonsuz dongu)."""

    def __init__(self, enc, loop_s=0.5):
        self.enc, self.loop = enc, int(loop_s * FPS)
        self.buf = []
        self.i = 0

    def write(self, frame):
        frame = grain(frame, self.i)
        self.i += 1
        self.buf.append(frame)
        if len(self.buf) > self.loop:
            self.enc.write(self.buf.pop(0))

    def close(self):
        first = self.enc.first
        n = len(self.buf)
        for k, fr in enumerate(self.buf):
            a = ease((k + 1) / (n + 1)) if first is not None else 0
            self.enc.write(cv2.addWeighted(fr, 1 - a, first, a, 0) if a > 0 else fr)
        return self.enc.close()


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


def _vf(mode):
    if mode == "cover":
        return f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    return (f"fps={FPS},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"boxblur=24:2,eq=brightness=-0.2[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2")


def video_frames(path, start, dur, mode="cover"):
    p = subprocess.Popen(["ffmpeg", "-loglevel", "quiet", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(path),
                          "-filter_complex", _vf(mode), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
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


# ---------------------------------------------------------------- foto kamera planlari
def _cover_cw(img):
    ih, iw = img.shape[:2]
    return min(iw, ih * W / H)


def _plan(img, rng, total, macro_zoom=None):
    """Tek fotodan kamera yolu: [makro kanca] -> [geri cekilme] -> [yavas gezinti] -> [ikinci detaya dalis].
    Doner: f(t) -> (cx, cy, cw) ve isik bandi zamanlari."""
    ih, iw = img.shape[:2]
    cw0 = _cover_cw(img)
    up = W / cw0                     # tam kadrajda buyutme orani
    zoom = macro_zoom or rng.uniform(2.1, 2.6)
    zoom = min(zoom, max(1.35, 3.2 / max(up, 0.5)))  # cok dusuk cozunurlukte fazla yaklasma
    (d1, d2), cwm = best_windows(img, cw0 / zoom, n=2)
    wide = (iw / 2, ih / 2, cw0)
    landscape = iw / ih > 0.75
    if landscape:  # yatay fotoda genis plan soldan saga gezer
        side = rng.choice([-1, 1])
        span = max(0.0, (iw - cw0) / 2)
        w_a = (iw / 2 - side * span * 0.8, ih / 2, cw0)
        w_b = (iw / 2 + side * span * 0.8, ih / 2, cw0)
    else:
        w_a = (wide[0], wide[1], cw0)
        w_b = (wide[0] + (d2[0] - wide[0]) * 0.15, wide[1] + (d2[1] - wide[1]) * 0.15, cw0 / 1.08)
    m1a = (d1[0], d1[1], cwm)
    m1b = (d1[0] + rng.uniform(-0.04, 0.04) * cw0, d1[1] + rng.uniform(-0.04, 0.04) * cw0, cwm / 1.08)
    m2 = (d2[0], d2[1], cwm * 1.1)
    t1 = total * 0.20          # makro sonu
    t2 = t1 + total * 0.13     # geri cekilme sonu
    t3 = total * 0.80          # gezinti sonu
    keys = [(0, m1a), (t1, m1b), (t2, w_a), (t3, w_b), (total, m2)]
    curves = [None, ease_io, ease_io, lambda x: x, ease_io]

    def at(t):
        for k in range(1, len(keys)):
            if t <= keys[k][0] or k == len(keys) - 1:
                (ta, a), (tb, b) = keys[k - 1], keys[k]
                u = curves[k]((t - ta) / max(1e-6, tb - ta))
                # yakinlasmada logaritmik gecis daha dogal gorunur
                cw = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * u)
                cx = a[0] + (b[0] - a[0]) * u
                cy = a[1] + (b[1] - a[1]) * u
                return (*clamp_view(img, cx, cy, cw), cw)
    return at, (t2 + 0.1 * total, t3)


def _render_photo_shot(img, at, t, sweep, total):
    cx, cy, cw = at(t)
    fr = view(img, cx, cy, cw)
    s0, s1 = sweep
    if s0 <= t <= s1 + 0.4:
        fr = light_sweep(fr, (t - s0) / (s1 - s0) * 1.4 - 0.2)
    return fr


def _strip_transition(a, b, p, n=7, rng_off=None):
    """b goruntusu dikey seritler halinde asagidan kayarak gelir (seritler sirayla)."""
    out = a.copy()
    sw = W // n + 1
    for k in range(n):
        d = 0.08 * (k if (rng_off or 0) == 0 else (n - 1 - k))
        u = ease_out((p - d) / max(0.2, 1 - 0.08 * (n - 1)))
        if u <= 0:
            continue
        y = int(H * (1 - u))
        x0, x1 = k * sw, min(W, (k + 1) * sw)
        out[y:, x0:x1] = b[:H - y, x0:x1]
    return out


def _photo_video(srcs, out_dir, rng, total, kind="reel"):
    """Bir ya da birkac fotodan yazisiz sanatsal video."""
    imgs = [grade(load_image(s), vig=False) for s in srcs]
    per = [total] if len(imgs) == 1 else [total * 0.45] + [total * 0.55 / (len(imgs) - 1)] * (len(imgs) - 1)
    plans = []
    for k, (img, d) in enumerate(zip(imgs, per)):
        if k == 0:
            plans.append(_plan(img, rng, d))
        else:  # ek fotolar: kisa gezinti + ikinci detay
            plans.append(_plan(img, rng, d, macro_zoom=rng.uniform(1.6, 1.9)))
    enc = Enc(out_dir / "video.mp4")
    lw = LoopWriter(enc, loop_s=0.5)
    vig = vignette(H, W)
    tr = 0.7
    n_total = int(sum(per) * FPS)
    starts = np.cumsum([0] + per[:-1])
    preview = None
    for i in range(n_total):
        t = i / FPS
        k = int(np.searchsorted(starts, t, side="right") - 1)
        lt = t - starts[k]
        at, sweep = plans[k]
        fr = _render_photo_shot(imgs[k], at, lt, sweep, per[k])
        # sonraki fotoya serit gecisi
        if k + 1 < len(imgs) and lt > per[k] - tr:
            nat, nsw = plans[k + 1]
            nfr = _render_photo_shot(imgs[k + 1], nat, 0.0, nsw, per[k + 1])
            fr = _strip_transition(fr, nfr, (lt - (per[k] - tr)) / tr, rng_off=k % 2)
        fr = cv2.multiply(fr, vig, scale=1 / 255)
        if preview is None:
            preview = fr.copy()
        lw.write(fr)
    lw.close()
    return {"path": str(out_dir / "video.mp4"), "kind": "video", "preview": _preview(preview, out_dir)}


# ---------------------------------------------------------------- formatlar: foto
def _art_photo_reel(src, out_dir, rng, extras):
    srcs = [src] + list(extras[:2])
    total = rng.uniform(9.5, 11.5) if len(srcs) == 1 else rng.uniform(12, 14)
    return _photo_video(srcs, out_dir, rng, total)


def _art_photo_story(src, out_dir, rng, extras):
    return _photo_video([src], out_dir, rng, rng.uniform(6.5, 7.5), kind="story")


def _art_strips_story(src, out_dir, rng, extras):
    """Ilk karede foto seritler halinde dagilmis; seritler yerine oturur, sonra yavas itme ve isik."""
    img = grade(load_image(src), vig=False)
    total = rng.uniform(6.5, 7.5)
    at, sweep = _plan(img, rng, total, macro_zoom=1.25)
    cw0 = _cover_cw(img)
    ih, iw = img.shape[:2]
    base_at = lambda t: (*clamp_view(img, iw / 2, ih / 2, cw0 / (1 + 0.06 * t / total)), cw0 / (1 + 0.06 * t / total))
    bg = blurred_bg(img, dark=0.45)
    n = rng.choice([5, 7, 9])
    offs = [(1 if k % 2 == 0 else -1) * rng.uniform(0.12, 0.3) * H for k in range(n)]
    enc = Enc(out_dir / "video.mp4")
    lw = LoopWriter(enc, loop_s=0.5)
    vig = vignette(H, W)
    sw = W // n + 1
    preview = None
    for i in range(int(total * FPS)):
        t = i / FPS
        cx, cy, cw = base_at(t)
        full = view(img, cx, cy, cw)
        u = ease_io(t / 1.3)
        if u < 1:
            fr = bg.copy()
            for k in range(n):
                x0, x1 = k * sw, min(W, (k + 1) * sw)
                dy = int(offs[k] * (1 - u))
                if dy >= 0:
                    fr[dy:, x0:x1] = full[:H - dy, x0:x1]
                else:
                    fr[:H + dy, x0:x1] = full[-dy:, x0:x1]
        else:
            fr = full
        s0, s1 = 2.0, total - 0.6
        if s0 <= t <= s1 + 0.4:
            fr = light_sweep(fr, (t - s0) / (s1 - s0) * 1.4 - 0.2)
        fr = cv2.multiply(fr, vig, scale=1 / 255)
        if preview is None and t >= 1.5:
            preview = fr.copy()
        lw.write(fr)
    lw.close()
    return {"path": str(out_dir / "video.mp4"), "kind": "video", "preview": _preview(preview, out_dir)}


def _shadow(canvas, x0, y0, x1, y1, off=18, blur=28, strength=0.45):
    h, w = canvas.shape[:2]
    m = np.zeros((h // 4, w // 4), np.float32)
    cv2.rectangle(m, ((x0 + off) // 4, (y0 + off) // 4), ((x1 + off) // 4, (y1 + off) // 4), 1.0, -1)
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), blur / 4), (w, h))
    canvas[:] = (canvas.astype(np.float32) * (1 - strength * m[..., None])).astype(np.uint8)


def _print(canvas, img, x0, y0, x1, y1, border=14):
    """Krem kenarli baski gibi yerlestir (yazi yok)."""
    _shadow(canvas, x0, y0, x1, y1)
    canvas[y0:y1, x0:x1] = (238, 244, 248)
    canvas[y0 + border:y1 - border, x0 + border:x1 - border] = cover(img, x1 - x0 - 2 * border, y1 - y0 - 2 * border)


def _art_still_story(src, out_dir, rng, extras):
    img = grade(load_image(src), vig=False)
    ih, iw = img.shape[:2]
    if W / _cover_cw(img) <= 2.4:
        # yeterince net: en ilginc yere hafif yakin, kenardan kenara sinematik kadraj
        pts, cw = best_windows(img, _cover_cw(img) / 1.12, n=1)
        cx, cy = clamp_view(img, pts[0][0], pts[0][1], cw)
        out = view(img, cx, cy, cw)
    else:
        # yatay ya da dusuk cozunurluk: bulanik zemin ustunde krem kenarli baski
        out = blurred_bg(img, dark=0.42)
        f = fit(img, W - 2 * 60, 1450)
        fh, fw = f.shape[:2]
        x0, y0 = (W - fw) // 2, (H - fh) // 2 - 40
        _print(out, img, x0 - 14, y0 - 14, x0 + fw + 14, y0 + fh + 14)
    out = cv2.multiply(out, vignette(H, W), scale=1 / 255)
    out = grain(out, rng.randrange(4))
    p = out_dir / "story.jpg"
    _save_jpg(out, p)
    return {"path": str(p), "kind": "image", "preview": _preview(out, out_dir)}


def _art_duo_story(src, out_dir, rng, extras):
    """Iki fotograf, ust uste binen iki baski gibi (yazisiz). Ek foto yoksa tek baski."""
    if not extras:
        return _art_still_story(src, out_dir, rng, extras)
    a = grade(load_image(src), vig=False)
    b = grade(load_image(extras[0]), vig=False)
    out = blurred_bg(a, dark=0.38)
    flip = rng.random() < 0.5
    big = (70, 230, 790, 1250) if not flip else (290, 230, 1010, 1250)
    small = (430, 1020, 1010, 1690) if not flip else (70, 1020, 650, 1690)
    _print(out, a, *big)
    _print(out, b, *small)
    out = cv2.multiply(out, vignette(H, W), scale=1 / 255)
    out = grain(out, rng.randrange(4))
    p = out_dir / "story.jpg"
    _save_jpg(out, p)
    return {"path": str(p), "kind": "image", "preview": _preview(out, out_dir)}


# ---------------------------------------------------------------- formatlar: video
def _hook_start(path, dur, seg):
    """Videonun en canli anini bulur (hareket + netlik + renk). Doner: baslangic saniyesi."""
    if dur <= seg + 0.8:
        return 0.0
    fps = 6
    p = subprocess.run(["ffmpeg", "-loglevel", "quiet", "-i", str(path), "-vf", f"fps={fps},scale=96:-2",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    raw = p.stdout
    info = probe(path)
    w = 96
    h = int(round(96 * info["h"] / max(1, info["w"]) / 2) * 2)
    n = len(raw) // (w * h * 3)
    if n < 4:
        return 0.0
    fr = np.frombuffer(raw[:n * w * h * 3], np.uint8).reshape(n, h, w, 3)
    gray = fr.mean(axis=3)
    motion = np.r_[0, np.abs(np.diff(gray, axis=0)).mean(axis=(1, 2))]
    sharp = np.array([np.abs(cv2.Laplacian(g.astype(np.float32), cv2.CV_32F)).mean() for g in gray])
    sat = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)[:, :, 1].mean() for f in fr])
    z = lambda v: (v - v.mean()) / (v.std() + 1e-6)
    score = z(motion) + 0.6 * z(sharp) + 0.4 * z(sat)
    k = max(1, int(seg * fps))
    win = np.convolve(score, np.ones(k), "valid")
    best = int(np.argmax(win))
    t = best / fps
    return 0.0 if t < 0.4 else min(t, max(0.0, dur - seg))


def _segments_video(src, out_dir, rng, max_len, kind):
    info = probe(src)
    mode = _aspect_mode(info["w"], info["h"])
    dur = min(max_len, info["dur"] or max_len) if kind == "story" else (info["dur"] or max_len)
    seg = 2.6
    h0 = _hook_start(src, info["dur"] or dur, seg)
    parts = [(h0, seg)]
    if h0 > 0:  # kancadan sonra kalan parcalar kronolojik
        if h0 >= 0.8:
            parts.append((0.0, h0))
        if (info["dur"] or 0) - (h0 + seg) >= 0.8:
            parts.append((h0 + seg, info["dur"] - (h0 + seg)))
    else:
        parts = [(0.0, info["dur"] or dur)]
    # toplam sure siniri
    out, acc = [], 0.0
    for s, d in parts:
        d = min(d, max_len - acc)
        if d >= 0.6:
            out.append((s, d))
            acc += d
    enc = Enc(out_dir / "video.mp4")
    lw = LoopWriter(enc, loop_s=0.4)
    xf = int(0.3 * FPS)
    last = None
    preview = None
    for pi, (s, d) in enumerate(out):
        cur = None
        for j, fr in enumerate(video_frames(src, s, d, mode)):
            fr = grade(fr)
            if pi > 0 and last is not None and j < xf:  # parca gecisi: yumusak cozulme
                a = ease((j + 1) / (xf + 1))
                fr = cv2.addWeighted(last, 1 - a, fr, a, 0)
            if preview is None and j >= 10:
                preview = fr.copy()
            lw.write(fr)
            cur = fr
        if cur is not None:
            last = cur
    if lw.i == 0:
        raise RuntimeError("video okunamadi")
    lw.close()
    return {"path": str(out_dir / "video.mp4"), "kind": "video",
            "preview": _preview(preview if preview is not None else enc.first, out_dir)}


def _art_video_reel(src, out_dir, rng, extras):
    return _segments_video(src, out_dir, rng, 60.0, "reel")


def _art_video_story(src, out_dir, rng, extras):
    return _segments_video(src, out_dir, rng, 15.0, "story")


# ---------------------------------------------------------------- giris noktasi
def render(fmt, src, out_dir, brand, text=None, rng=None, src_type=None, extras=None, **_):
    """Butun bicimler yazisiz. text/brand sadece geriye uyumluluk icin; gorsele yazi basilmaz."""
    import random as _r
    rng = rng or _r.Random()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fn = globals()["_" + fmt]
    res = fn(src, out_dir, rng, list(extras or []))
    res["ig_type"] = IG_TYPE[fmt]
    res["format"] = fmt
    return res


def _save_jpg(img, path):
    cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 93])


def _preview(img, out_dir):
    p = out_dir / "preview.jpg"
    if img is None:
        return None
    cv2.imwrite(str(p), cv2.resize(img, (304, 540), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return str(p)


def compress_video(src, dst, max_s=180):
    """Kutuphanedeki buyuk videolari kucultur (1080 dikey, H.264)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-t", str(max_s), "-i", str(src),
           "-vf", "scale='min(1080,iw)':-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(dst)]
    return subprocess.run(cmd).returncode == 0
