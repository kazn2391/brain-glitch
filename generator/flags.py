# Brain Glitch - bayraklar (afterimage "hangi ulke?" serisi icin)
import math

from .core import col, poly, circle, star, star_path


def _stripes(ctx, x, y, w, h, colors, vertical=False, weights=None):
    weights = weights or [1] * len(colors)
    tot = sum(weights)
    pos = 0
    for c, wt in zip(colors, weights):
        if vertical:
            ctx.rectangle(x + w * pos / tot, y, w * wt / tot + 1, h)
        else:
            ctx.rectangle(x, y + h * pos / tot, w, h * wt / tot + 1)
        col(ctx, c)
        ctx.fill()
        pos += wt


def _nordic(base, cross, border=None):
    def f(ctx, x, y, w, h):
        ctx.rectangle(x, y, w, h)
        col(ctx, base)
        ctx.fill()
        cx = x + w * 0.36
        if border:
            t = h * 0.28
            ctx.rectangle(cx - t / 2, y, t, h)
            ctx.rectangle(x, y + h / 2 - t / 2, w, t)
            col(ctx, border)
            ctx.fill()
        t = h * (0.14 if border else 0.2)
        ctx.rectangle(cx - t / 2, y, t, h)
        ctx.rectangle(x, y + h / 2 - t / 2, w, t)
        col(ctx, cross)
        ctx.fill()
    return f


def japan(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#FFFFFF"])
    circle(ctx, x + w / 2, y + h / 2, h * 0.3, "#BC002D")


def bangladesh(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#006A4E"])
    circle(ctx, x + w * 0.45, y + h / 2, h * 0.32, "#F42A41")


def switzerland(ctx, x, y, w, h):
    s = h
    x0 = x + (w - s) / 2
    ctx.rectangle(x0, y, s, s)
    col(ctx, "#DA291C")
    ctx.fill()
    a, b = s * 0.2, s * 0.6
    ctx.rectangle(x0 + s / 2 - a / 2, y + s / 2 - b / 2, a, b)
    ctx.rectangle(x0 + s / 2 - b / 2, y + s / 2 - a / 2, b, a)
    col(ctx, "#FFFFFF")
    ctx.fill()


def turkey(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#E30A17"])
    G = h
    circle(ctx, x + 0.5 * G, y + G / 2, 0.25 * G, "#FFFFFF")
    circle(ctx, x + 0.5625 * G, y + G / 2, 0.2 * G, "#E30A17")
    star(ctx, x + 0.8333 * G, y + G / 2, 0.125 * G, "#FFFFFF", rot=math.pi)


def greece(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#0D5EAF", "#FFFFFF"] * 4 + ["#0D5EAF"])
    s = h * 5 / 9
    ctx.rectangle(x, y, s, s)
    col(ctx, "#0D5EAF")
    ctx.fill()
    t = h / 9
    ctx.rectangle(x + s / 2 - t / 2, y, t, s)
    ctx.rectangle(x, y + s / 2 - t / 2, s, t)
    col(ctx, "#FFFFFF")
    ctx.fill()


def usa(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#B22234", "#FFFFFF"] * 6 + ["#B22234"])
    cw, ch = w * 0.4, h * 7 / 13
    ctx.rectangle(x, y, cw, ch)
    col(ctx, "#3C3B6E")
    ctx.fill()
    for r in range(9):
        n = 6 if r % 2 == 0 else 5
        for k in range(n):
            sx = x + cw * ((k * 2 + (1 if r % 2 == 0 else 2)) / 12)
            sy = y + ch * (r + 1) / 10
            star(ctx, sx, sy, ch * 0.045, "#FFFFFF")


def uk(ctx, x, y, w, h):
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    col(ctx, "#012169")
    ctx.paint()
    for (x0, y0, x1, y1) in [(x, y, x + w, y + h), (x, y + h, x + w, y)]:
        ctx.set_line_width(h * 0.2)
        col(ctx, "#FFFFFF")
        ctx.move_to(x0, y0)
        ctx.line_to(x1, y1)
        ctx.stroke()
        ctx.set_line_width(h * 0.067)
        col(ctx, "#C8102E")
        ctx.move_to(x0, y0)
        ctx.line_to(x1, y1)
        ctx.stroke()
    t = h / 3
    ctx.rectangle(x + w / 2 - t / 2, y, t, h)
    ctx.rectangle(x, y + h / 2 - t / 2, w, t)
    col(ctx, "#FFFFFF")
    ctx.fill()
    t = h / 5
    ctx.rectangle(x + w / 2 - t / 2, y, t, h)
    ctx.rectangle(x, y + h / 2 - t / 2, w, t)
    col(ctx, "#C8102E")
    ctx.fill()
    ctx.restore()


def jamaica(ctx, x, y, w, h):
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    col(ctx, "#009B3A")
    ctx.paint()
    poly(ctx, [(x, y), (x, y + h), (x + w / 2, y + h / 2)], "#000000")
    poly(ctx, [(x + w, y), (x + w, y + h), (x + w / 2, y + h / 2)], "#000000")
    ctx.set_line_width(h * 0.13)
    col(ctx, "#FED100")
    ctx.move_to(x, y)
    ctx.line_to(x + w, y + h)
    ctx.move_to(x, y + h)
    ctx.line_to(x + w, y)
    ctx.stroke()
    ctx.restore()


def czechia(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#FFFFFF", "#D7141A"])
    poly(ctx, [(x, y), (x, y + h), (x + w / 2, y + h / 2)], "#11457E")


def chile(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#FFFFFF", "#D52B1E"])
    ctx.rectangle(x, y, h / 2, h / 2)
    col(ctx, "#0039A6")
    ctx.fill()
    star(ctx, x + h / 4, y + h / 4, h * 0.1, "#FFFFFF")


def india(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#FF9933", "#FFFFFF", "#138808"])
    cx, cy, r = x + w / 2, y + h / 2, h * 0.14
    ctx.set_line_width(h * 0.018)
    col(ctx, "#000080")
    ctx.new_path()
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.stroke()
    for k in range(24):
        a = k * 2 * math.pi / 24
        ctx.move_to(cx, cy)
        ctx.line_to(cx + r * math.cos(a), cy + r * math.sin(a))
    ctx.set_line_width(h * 0.006)
    ctx.stroke()
    circle(ctx, cx, cy, r * 0.2, "#000080")


def vietnam(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#DA251D"])
    star(ctx, x + w / 2, y + h / 2, h * 0.3, "#FFFF00")


def ghana(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#CE1126", "#FCD116", "#006B3F"])
    star(ctx, x + w / 2, y + h / 2, h * 0.16, "#000000")


def bahamas(ctx, x, y, w, h):
    _stripes(ctx, x, y, w, h, ["#00778B", "#FFC72C", "#00778B"])
    poly(ctx, [(x, y), (x, y + h), (x + w * 0.42, y + h / 2)], "#000000")


def _tri(colors, vertical=False, weights=None):
    return lambda ctx, x, y, w, h: _stripes(ctx, x, y, w, h, colors, vertical, weights)


FLAGS = {
    "France": _tri(["#0055A4", "#FFFFFF", "#EF4135"], True),
    "Italy": _tri(["#009246", "#FFFFFF", "#CE2B37"], True),
    "Ireland": _tri(["#169B62", "#FFFFFF", "#FF883E"], True),
    "Belgium": _tri(["#000000", "#FDDA24", "#EF3340"], True),
    "Romania": _tri(["#002B7F", "#FCD116", "#CE1126"], True),
    "Mali": _tri(["#14B53A", "#FCD116", "#CE1126"], True),
    "Nigeria": _tri(["#008751", "#FFFFFF", "#008751"], True),
    "Germany": _tri(["#000000", "#DD0000", "#FFCE00"]),
    "Netherlands": _tri(["#AE1C28", "#FFFFFF", "#21468B"]),
    "Austria": _tri(["#ED2939", "#FFFFFF", "#ED2939"]),
    "Hungary": _tri(["#CE2939", "#FFFFFF", "#477050"]),
    "Bulgaria": _tri(["#FFFFFF", "#00966E", "#D62612"]),
    "Lithuania": _tri(["#FDB913", "#006A44", "#C1272D"]),
    "Estonia": _tri(["#0072CE", "#000000", "#FFFFFF"]),
    "Armenia": _tri(["#D90012", "#0033A0", "#F2A800"]),
    "Gabon": _tri(["#009E60", "#FCD116", "#3A75C4"]),
    "Colombia": _tri(["#FCD116", "#003893", "#CE1126"], weights=[2, 1, 1]),
    "Mauritius": _tri(["#EA2839", "#1A206D", "#FFD500", "#00A551"]),
    "Thailand": _tri(["#A51931", "#F4F5F8", "#2D2A4A", "#F4F5F8", "#A51931"], weights=[1, 1, 2, 1, 1]),
    "Indonesia": _tri(["#FF0000", "#FFFFFF"]),
    "Poland": _tri(["#FFFFFF", "#DC143C"]),
    "Japan": japan,
    "Bangladesh": bangladesh,
    "Sweden": _nordic("#006AA7", "#FECC00"),
    "Denmark": _nordic("#C8102E", "#FFFFFF"),
    "Finland": _nordic("#FFFFFF", "#003580"),
    "Norway": _nordic("#BA0C2F", "#00205B", "#FFFFFF"),
    "Iceland": _nordic("#02529C", "#DC1E35", "#FFFFFF"),
    "Switzerland": switzerland,
    "Turkey": turkey,
    "Greece": greece,
    "USA": usa,
    "United Kingdom": uk,
    "Jamaica": jamaica,
    "Czechia": czechia,
    "Chile": chile,
    "India": india,
    "Vietnam": vietnam,
    "Ghana": ghana,
    "Bahamas": bahamas,
}


def draw_flag(ctx, name, cx, cy, w=900, h=600):
    x, y = cx - w / 2, cy - h / 2
    FLAGS[name](ctx, x, y, w, h)
    if name != "Switzerland":
        ctx.rectangle(x, y, w, h)
        ctx.set_line_width(3)
        col(ctx, "#00000033"[:7], 0.25)
        ctx.stroke()
