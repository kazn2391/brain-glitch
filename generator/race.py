# Bayrak toplari eleme yarisi (dikey video). Fizik gercek: sonucu kimse belirlemiyor, toplar nasil zıplarsa.
# Turlar: 16 -> 8 -> 4 -> 2 -> 1. Her turda parkur farkli (civiler, pervaneler, rampalar, karisik).
import io
import math
import random
import subprocess
from pathlib import Path

import cairocffi as cairo
import numpy as np
import pymunk
from PIL import Image, ImageDraw, ImageFont

from .flagkit import COUNTRIES, flag_surface

W, H, FPS = 1080, 1920, 30
SR = 44100
FONTS = Path(__file__).resolve().parent.parent / "fonts"
TOP, BOT, LEFT, RIGHT = 330, 1700, 40, 1040
FINISH_Y = 1735

BG1, BG2 = (0.06, 0.07, 0.16), (0.10, 0.05, 0.20)
NEON = [(0.35, 0.95, 1.0), (1.0, 0.55, 0.15), (0.75, 0.45, 1.0), (0.4, 1.0, 0.55), (1.0, 0.35, 0.55)]


# ------------------------------------------------------------------ yazi (PIL -> cairo yuzeyi, onbellekli)
_tc = {}


def _font(size, weight):
    return ImageFont.truetype(str(FONTS / f"Poppins-{weight}.ttf"), size)


def text_surface(text, size, weight="ExtraBold", color=(255, 255, 255), stroke=0, stroke_color=(0, 0, 0)):
    key = (text, size, weight, color, stroke, stroke_color)
    if key in _tc:
        return _tc[key]
    f = _font(size, weight)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    w, h = max(1, r - l + 4), max(1, b - t + 4)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - t), text, font=f, fill=color + (255,), stroke_width=stroke,
                            stroke_fill=stroke_color + (255,))
    a = np.asarray(im).astype(np.float32)
    al = a[..., 3:4] / 255.0
    bgra = np.concatenate([a[..., [2, 1, 0]] * al, a[..., 3:4]], axis=2).astype(np.uint8)
    buf = bytearray(np.ascontiguousarray(bgra).tobytes())
    s = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, w, h, w * 4)
    _tc[key] = (s, buf)
    return _tc[key]


def draw_text(ctx, text, x, y, size, weight="ExtraBold", color=(255, 255, 255), anchor="c", alpha=1.0, stroke=0,
              scale=1.0):
    s, _ = text_surface(text, size, weight, color, stroke)
    w, h = s.get_width() * scale, s.get_height() * scale
    x0 = x - (w / 2 if anchor == "c" else w if anchor == "r" else 0)
    ctx.save()
    ctx.translate(x0, y - h / 2)
    ctx.scale(scale, scale)
    ctx.set_source_surface(s, 0, 0)
    ctx.paint_with_alpha(alpha)
    ctx.restore()
    return w


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


# ------------------------------------------------------------------ top cizimi
def draw_ball(ctx, code, x, y, r, angle=0.0, vx=0.0, vy=0.0, alpha=1.0, xmark=False, label=None):
    ctx.save()
    # golge
    ctx.set_source_rgba(0, 0, 0, 0.28 * alpha)
    ctx.save()
    ctx.translate(x + r * 0.12, y + r * 0.95)
    ctx.scale(1, 0.28)
    ctx.arc(0, 0, r * 0.85, 0, 2 * math.pi)
    ctx.restore()
    ctx.fill()
    # bayrak (top yuvarlandikca doner)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.clip()
    s = flag_surface(code, 128 if r <= 64 else 256, "1x1")
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    k = (2.2 * r) / s.get_width()
    ctx.scale(k, k)
    ctx.translate(-s.get_width() / 2, -s.get_height() / 2)
    ctx.set_source_surface(s, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha)
    ctx.restore()
    # parlama
    g = cairo.RadialGradient(x - r * 0.4, y - r * 0.45, r * 0.05, x - r * 0.2, y - r * 0.2, r * 1.1)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.45 * alpha)
    g.add_color_stop_rgba(0.5, 1, 1, 1, 0.05 * alpha)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.30 * alpha)
    ctx.set_source(g)
    ctx.paint()
    ctx.reset_clip()
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgba(0.05, 0.05, 0.08, alpha)
    ctx.set_line_width(max(2.5, r * 0.08))
    ctx.stroke()
    # gozler: hep dik, hiz yonune bakar
    sp = math.hypot(vx, vy)
    dx, dy = (vx / sp, vy / sp) if sp > 30 else (0.0, 0.35)
    for sx in (-1, 1):
        ex, ey = x + sx * r * 0.32, y - r * 0.12
        ctx.save()
        ctx.translate(ex, ey)
        ctx.scale(r * 0.2, r * 0.26)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(1, 1, 1, alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(0, 0, 0, alpha)
        ctx.set_line_width(max(1.5, r * 0.04))
        ctx.stroke()
        ctx.arc(ex + dx * r * 0.08, ey + dy * r * 0.1, r * 0.1, 0, 2 * math.pi)
        ctx.set_source_rgba(0, 0, 0, alpha)
        ctx.fill()
    if xmark:
        ctx.set_source_rgba(0.95, 0.15, 0.2, 0.95)
        ctx.set_line_width(r * 0.22)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for a in (1, -1):
            ctx.move_to(x - r * 0.75, y - a * r * 0.75)
            ctx.line_to(x + r * 0.75, y + a * r * 0.75)
        ctx.stroke()
    ctx.restore()
    if label:
        draw_text(ctx, label, x, y + r + 20, max(18, int(r * 0.55)), "SemiBold", alpha=alpha)


# ------------------------------------------------------------------ parkurlar
def _wall(space, a, b, r=6, kind="wall"):
    s = pymunk.Segment(space.static_body, a, b, r)
    s.elasticity, s.friction = 0.55, (0.15 if kind == "ramp" else 0.5)
    space.add(s)
    return (kind, a, b, r)


def _peg(space, x, y, r=10):
    c = pymunk.Circle(space.static_body, r, (x, y))
    c.elasticity, c.friction = 0.6, 0.3
    space.add(c)
    return ("peg", (x, y), None, r)


def build_course(space, kind, rng, ball_r):
    items, movers = [], []
    items += [_wall(space, (LEFT, TOP - 60), (LEFT, 1560)), _wall(space, (RIGHT, TOP - 60), (RIGHT, 1560))]
    gap = max(200, ball_r * 3.6 + 40)
    cx = W / 2 + rng.uniform(-120, 120)
    items += [_wall(space, (LEFT, 1560), (cx - gap / 2, 1690), kind="funnel"),
              _wall(space, (RIGHT, 1560), (cx + gap / 2, 1690), kind="funnel")]
    if kind in ("pegs", "mixed"):
        y_end = 1450 if kind == "pegs" else 980
        sp = max(92, ball_r * 2 + 34)
        row = 0
        y = 520
        while y < y_end:
            off = (sp / 2) if row % 2 else 0
            x = LEFT + 50 + off
            while x < RIGHT - 40:
                items.append(_peg(space, x + rng.uniform(-6, 6), y))
                x += sp
            y += sp * 0.9
            row += 1
    if kind in ("spinners", "mixed"):
        y0 = 560 if kind == "spinners" else 1080
        rows = 3 if kind == "spinners" else 2
        for rr in range(rows):
            for i in range(3):
                x = LEFT + 170 + i * 330 + (90 if rr % 2 else 0) - 40
                y = y0 + rr * 300
                L = rng.uniform(190, 240)
                body = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
                body.position = (x, y)
                body.angular_velocity = rng.choice([-1, 1]) * rng.uniform(1.6, 2.6)
                seg = pymunk.Segment(body, (-L / 2, 0), (L / 2, 0), 9)
                seg.elasticity, seg.friction = 0.7, 0.4
                space.add(body, seg)
                movers.append((body, L))
    if kind == "zigzag":
        y = 520
        side = rng.choice([0, 1])
        while y < 1250:  # son rampa huniyle cep olusturmasin
            if side == 0:
                items.append(_wall(space, (LEFT, y), (RIGHT - gap - 40, y + 190), kind="ramp"))
            else:
                items.append(_wall(space, (RIGHT, y), (LEFT + gap + 40, y + 190), kind="ramp"))
            # rampanin dustugu bosluga (rampa ucunda degil) bir tampon: akisi bozar, tikamaz
            bx = (RIGHT - gap / 2 - 20) if side == 0 else (LEFT + gap / 2 + 20)
            items.append(_peg(space, bx + rng.uniform(-30, 30), y + 250, 16))
            y += 290
            side ^= 1
    return items, movers


def draw_course(ctx, items, movers, color, t):
    for kind, a, b, r in items:
        if kind == "peg":
            ctx.arc(a[0], a[1], r + 6, 0, 2 * math.pi)
            ctx.set_source_rgba(*color, 0.18)
            ctx.fill()
            ctx.arc(a[0], a[1], r, 0, 2 * math.pi)
            ctx.set_source_rgba(0.95, 0.97, 1, 1)
            ctx.fill()
        else:
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(*a)
            ctx.line_to(*b)
            ctx.set_source_rgba(*color, 0.25)
            ctx.set_line_width(r * 2 + 12)
            ctx.stroke_preserve()
            ctx.set_source_rgba(*color, 1)
            ctx.set_line_width(r * 2)
            ctx.stroke()
    for body, L in movers:
        x, y = body.position
        a = body.angle
        dx, dy = math.cos(a) * L / 2, math.sin(a) * L / 2
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(x - dx, y - dy)
        ctx.line_to(x + dx, y + dy)
        ctx.set_source_rgba(1.0, 0.6, 0.2, 0.3)
        ctx.set_line_width(30)
        ctx.stroke_preserve()
        ctx.set_source_rgba(1.0, 0.62, 0.22, 1)
        ctx.set_line_width(18)
        ctx.stroke()
        ctx.arc(x, y, 11, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 1, 1, 1)
        ctx.fill()
    # bitis cizgisi (dama)
    sq = 22
    for i in range(int((RIGHT - LEFT) / sq)):
        for j in range(2):
            ctx.rectangle(LEFT + i * sq, FINISH_Y - 10 + j * sq, sq, sq)
            c = 1.0 if (i + j) % 2 == 0 else 0.1
            ctx.set_source_rgba(c, c, c, 0.55)
            ctx.fill()


def background(ctx, t):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *BG1)
    g.add_color_stop_rgb(1, *BG2)
    ctx.set_source(g)
    ctx.paint()
    ctx.set_source_rgba(1, 1, 1, 0.035)
    ctx.set_line_width(1)
    off = (t * 20) % 60
    for x in range(0, W, 60):
        ctx.move_to(x, 0)
        ctx.line_to(x, H)
    for y in range(-60, H, 60):
        ctx.move_to(0, y + off)
        ctx.line_to(W, y + off)
    ctx.stroke()


# ------------------------------------------------------------------ ses
def _env(n, a=0.002, d=0.08):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def tick(freq, vol):
    n = int(SR * 0.09)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * freq * t) * 0.7 + np.sin(4 * np.pi * freq * t) * 0.2) * _env(n, 0.001, 0.025) * vol


def ding(base=880, vol=0.5):
    n = int(SR * 0.5)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * base * t) + 0.6 * np.sin(2 * np.pi * base * 1.5 * t)) * _env(n, 0.002, 0.18) * vol * 0.5


def buzz(vol=0.4):
    n = int(SR * 0.45)
    t = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.5 + np.sin(2 * np.pi * 55 * t) * 0.5
    return s * _env(n, 0.005, 0.2) * vol


def fanfare(vol=0.5):
    out = np.zeros(int(SR * 2.2))
    for i, f in enumerate([523.25, 659.25, 783.99, 1046.5]):
        s = ding(f, vol)
        st = int(i * 0.16 * SR)
        out[st:st + len(s)] += s[:len(out) - st]
    return out


def music(dur, rng):
    """Kendi urettigimiz hafif tempolu fon (telif yok): davul + bas + arpej, 120 bpm."""
    n = int(dur * SR)
    out = np.zeros(n)
    bpm = rng.choice([116, 120, 124])
    beat = 60 / bpm
    root = rng.choice([110.0, 98.0, 116.54])
    prog = rng.choice([[0, 8, 3, 10], [0, 5, 8, 7], [0, 3, 8, 10]])
    k = int(SR * 0.25)
    tk = np.arange(k) / SR
    kick = np.sin(2 * np.pi * (50 + 80 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 9) * 0.55
    hat = np.random.default_rng(rng.randrange(1 << 30)).standard_normal(int(SR * 0.04)) * _env(int(SR * 0.04), 0.001, 0.01) * 0.08
    i = 0
    while i * beat < dur:
        st = int(i * beat * SR)
        if st + k < n:
            out[st:st + k] += kick
        for h in (0, 0.5):
            hs = int((i + h) * beat * SR)
            if hs + len(hat) < n:
                out[hs:hs + len(hat)] += hat
        bar = (i // 4) % 4
        f = root * 2 ** (prog[bar] / 12)
        bl = int(beat * SR)
        tb = np.arange(bl) / SR
        bass = np.sin(2 * np.pi * f * tb) * _env(bl, 0.005, beat * 0.6) * 0.22
        if st + bl < n:
            out[st:st + bl] += bass
        for j, iv in enumerate([0, 7, 12, 15]):
            ps = int((i + j * 0.25) * beat * SR)
            pl = int(beat * 0.25 * SR)
            tp = np.arange(pl) / SR
            fq = f * 4 * 2 ** (iv / 12)
            if ps + pl < n:
                out[ps:ps + pl] += np.sin(2 * np.pi * fq * tp) * _env(pl, 0.002, 0.06) * 0.05
        i += 1
    return out


# ------------------------------------------------------------------ video
class Video:
    def __init__(self, path):
        self.path = Path(path)
        self.n = 0
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r",
             str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
             str(self.path.with_suffix(".silent.mp4"))], stdin=subprocess.PIPE)
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)

    def ctx(self):
        return cairo.Context(self.surf)

    def push(self):
        self.surf.flush()
        self.p.stdin.write(bytes(self.surf.get_data()))
        self.n += 1

    @property
    def t(self):
        return self.n / FPS

    def close(self, audio):
        self.p.stdin.close()
        self.p.wait()
        a = np.clip(audio, -1, 1)
        wav = self.path.with_suffix(".wav")
        import wave
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((a * 32000).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(self.path.with_suffix(".silent.mp4")), "-i",
                        str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
                        str(self.path)], check=True)
        self.path.with_suffix(".silent.mp4").unlink()
        wav.unlink()


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def grid_positions(n, r, y0, y1):
    cols = 4 if n > 8 else 4 if n > 4 else n
    rows = math.ceil(n / cols)
    out = []
    for i in range(n):
        c, rw = i % cols, i // cols
        x = W / 2 + (c - (min(cols, n - rw * cols) - 1) / 2) * (W - 160) / cols
        y = y0 + (rw + 0.5) * (y1 - y0) / rows
        out.append((x, y))
    return out


def render_race(out_path, seed=None, n=16):
    rng = random.Random(seed)
    codes = rng.sample(sorted(COUNTRIES), n)
    v = Video(out_path)
    events = []  # (zaman, ses)

    def card(title, sub, players, frames, xs=(), big=False):
        r = 80 if len(players) <= 4 else 66 if len(players) <= 8 else 60
        pos = grid_positions(len(players), r, 560, 1500)
        for f in range(frames):
            ctx = v.ctx()
            background(ctx, v.t)
            p = 0.35 + 0.65 * ease(f / 10)
            draw_text(ctx, title, W / 2, 330, 92 if big else 84, "Black", scale=0.85 + 0.15 * p, alpha=p)
            draw_text(ctx, sub, W / 2, 440, 44, "SemiBold", (255, 210, 90), alpha=p)
            for i, c in enumerate(players):
                q = 0.3 + 0.7 * ease((f - i * 0.8) / 8)
                if q <= 0:
                    continue
                x, y = pos[i]
                draw_ball(ctx, c, x, y, r * q, 0, 0, 0, 1.0, c in xs, COUNTRIES[c])
            v.push()

    title_n = {16: "16 COUNTRIES", 8: "8 COUNTRIES", 32: "32 COUNTRIES"}.get(n, f"{n} COUNTRIES")
    card(title_n, "ONLY ONE WILL WIN", codes, 75, big=True)
    events.append((0.1, ding(660, 0.35)))
    card("PICK YOUR COUNTRY", "Comment before the race starts!", codes, 60)

    players = codes[:]
    kinds = ["pegs", "spinners", "zigzag", "mixed"]
    rng.shuffle(kinds)
    rnd = 0
    total_rounds = int(math.log2(n))
    while len(players) > 1:
        rnd += 1
        q_need = len(players) // 2
        kind = kinds[(rnd - 1) % len(kinds)]
        ball_r = {16: 40, 8: 46, 4: 54, 2: 62}.get(len(players), 40)
        color = NEON[(rnd - 1) % len(NEON)]
        card(f"ROUND {rnd}" if rnd < total_rounds else "FINAL", f"{len(players)} left · top {q_need} go through", players, 45)
        events.append((v.t - 1.4, ding(740, 0.3)))

        space = pymunk.Space()
        space.gravity = (0, 1100)
        items, movers = build_course(space, kind, rng, ball_r)
        balls = {}
        order = rng.sample(players, len(players))
        per_row = max(1, int((RIGHT - LEFT - 60) // (ball_r * 2 + 14)))
        for i, c in enumerate(order):
            b = pymunk.Body(1, pymunk.moment_for_circle(1, 0, ball_r))
            row, col_ = divmod(i, per_row)
            in_row = min(per_row, len(order) - row * per_row)
            b.position = (W / 2 + (col_ - (in_row - 1) / 2) * (ball_r * 2 + 14) + rng.uniform(-4, 4),
                          TOP - 20 - row * (ball_r * 2 + 10))
            s = pymunk.Circle(b, ball_r)
            s.elasticity, s.friction = 0.55, 0.6
            s.collision_type = 1
            space.add(b, s)
            balls[c] = (b, s)
        hits = []

        def on_hit(arb, sp, data):
            imp = arb.total_impulse.length
            if imp > 260:
                hits.append(imp)

        space.on_collision(1, None, post_solve=on_hit)
        finished, still = [], {}
        f = 0
        max_frames = FPS * 18
        while len(finished) < q_need and f < max_frames:
            for _ in range(4):
                space.step(1 / (FPS * 4))
            # takilanlara kucuk itme
            for c, (b, s) in balls.items():
                if c in finished:
                    continue
                if b.velocity.length < 25:
                    still[c] = still.get(c, 0) + 1
                    if still[c] > FPS * 1.0:  # takildi: yana ve asagi it
                        b.apply_impulse_at_world_point((rng.choice([-1, 1]) * rng.uniform(350, 550), 80), b.position)
                        still[c] = 0
                else:
                    still[c] = 0
                if b.position.y > FINISH_Y + ball_r and c not in finished:
                    finished.append(c)
                    events.append((v.t, ding(880 + 90 * min(len(finished), 8), 0.42)))
                    space.remove(b, s)
            if hits:
                for imp in hits[:3]:
                    events.append((v.t + rng.uniform(0, 0.03), tick(rng.uniform(900, 1600), min(0.18, imp / 6000))))
                hits.clear()
            ctx = v.ctx()
            background(ctx, v.t)
            draw_course(ctx, items, movers, color, v.t)
            for c, (b, s) in balls.items():
                if c in finished:
                    continue
                draw_ball(ctx, c, b.position.x, b.position.y, ball_r, b.angle, b.velocity.x, b.velocity.y,
                          label=COUNTRIES[c])
            hud(ctx, rnd, total_rounds, finished, q_need)
            v.push()
            f += 1
        # sure dolduysa en ilerideki toplar gecer
        if len(finished) < q_need:
            rest = sorted([c for c in players if c not in finished], key=lambda c: -balls[c][0].position.y)
            finished += rest[:q_need - len(finished)]
        out = [c for c in players if c not in finished]
        events.append((v.t, buzz(0.35)))
        for f in range(int(FPS * 1.4)):
            ctx = v.ctx()
            background(ctx, v.t)
            draw_course(ctx, items, movers, color, v.t)
            for c in out:
                b = balls[c][0]
                draw_ball(ctx, c, b.position.x, b.position.y, ball_r, b.angle, 0, 0, 0.85, xmark=True,
                          label=COUNTRIES[c])
            hud(ctx, rnd, total_rounds, finished, q_need)
            p = ease(f / 8)
            ctx.set_source_rgba(0.9, 0.1, 0.15, 0.85 * p)
            rrect(ctx, 140, 860, W - 280, 150, 30)
            ctx.fill()
            draw_text(ctx, "ELIMINATED", W / 2, 935, 86, "Black", alpha=p)
            v.push()
        card("THROUGH" if len(finished) > 1 else "WINNER", " · ".join(COUNTRIES[c] for c in finished[:4]) +
             (" ..." if len(finished) > 4 else ""), finished + out, 45, xs=set(out))
        players = finished[:q_need]

    winner = players[0]
    events.append((v.t, fanfare(0.55)))
    conf = [(rng.uniform(0, W), rng.uniform(-H, 0), rng.uniform(-60, 60), rng.uniform(250, 520), rng.choice(NEON),
             rng.uniform(0, 6)) for _ in range(160)]
    for f in range(int(FPS * 4.5)):
        ctx = v.ctx()
        background(ctx, v.t)
        t = f / FPS
        for (x, y, vx, vy, c, ph) in conf:
            yy = y + vy * t
            if 0 < yy < H:
                ctx.save()
                ctx.translate(x + vx * t + 20 * math.sin(t * 3 + ph), yy)
                ctx.rotate(t * 4 + ph)
                ctx.rectangle(-8, -4, 16, 8)
                ctx.set_source_rgba(*c, 0.9)
                ctx.fill()
                ctx.restore()
        p = ease(f / 14)
        r = 210 * (0.6 + 0.4 * p)
        bob = math.sin(t * 4) * 10
        draw_ball(ctx, winner, W / 2, 960 + bob, r, 0, 0, 0)
        crown(ctx, W / 2, 960 + bob - r - 40, r * 0.75)
        draw_text(ctx, "WINNER", W / 2, 420, 120, "Black", (255, 210, 90), alpha=p)
        draw_text(ctx, COUNTRIES[winner].upper(), W / 2, 1300, 96, "Black", alpha=p)
        draw_text(ctx, "Did your country win? Comment below!", W / 2, 1450, 40, "SemiBold", alpha=ease((f - 25) / 10))
        v.push()

    dur = v.t
    audio = music(dur + 0.5, rng) * 0.8
    for t0, snd in events:
        st = int(max(0, t0) * SR)
        if st < len(audio):
            m = min(len(snd), len(audio) - st)
            audio[st:st + m] += snd[:m]
    audio = audio / max(1.0, np.abs(audio).max() / 0.95)
    v.close(audio)
    return {"path": str(out_path), "winner": COUNTRIES[winner], "countries": [COUNTRIES[c] for c in codes],
            "duration": round(dur, 1)}


def crown(ctx, x, y, w):
    h = w * 0.55
    pts = [(-w / 2, h / 2), (-w / 2, -h / 4), (-w / 4, h / 8), (0, -h / 2), (w / 4, h / 8), (w / 2, -h / 4), (w / 2, h / 2)]
    ctx.move_to(x + pts[0][0], y + pts[0][1])
    for px, py in pts[1:]:
        ctx.line_to(x + px, y + py)
    ctx.close_path()
    ctx.set_source_rgb(1.0, 0.8, 0.2)
    ctx.fill_preserve()
    ctx.set_source_rgb(0.5, 0.3, 0.0)
    ctx.set_line_width(5)
    ctx.stroke()


def hud(ctx, rnd, total, finished, need):
    draw_text(ctx, f"ROUND {rnd}/{total}" if rnd < total else "FINAL", 60, 120, 52, "Black", anchor="l")
    draw_text(ctx, f"THROUGH {len(finished)}/{need}", W - 60, 120, 44, "ExtraBold", (120, 255, 150), anchor="r")
    r = 26 if need > 4 else 34
    gap = r * 2 + 12
    x0 = W / 2 - (need - 1) * gap / 2
    for i in range(need):
        x = x0 + i * gap
        if i < len(finished):
            draw_ball(ctx, finished[i], x, 220, r)
        else:
            ctx.arc(x, 220, r, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.15)
            ctx.set_line_width(3)
            ctx.stroke()
