# Bayrak yardimcilari: flag-icons (MIT) SVG'lerinden cairo yuzeyi uretir, onbellekler.
import io
from functools import lru_cache
from pathlib import Path

import cairocffi as cairo
import cairosvg

ASSETS = Path(__file__).resolve().parent.parent / "assets"

# tartismali eslesmeler yorumlari zehirlemesin diye havuzda olmayan ulkeler var (bilincli tercih)
COUNTRIES = {
    "us": "USA", "in": "India", "br": "Brazil", "id": "Indonesia", "mx": "Mexico", "ph": "Philippines",
    "tr": "Turkey", "de": "Germany", "gb": "UK", "fr": "France", "jp": "Japan", "kr": "South Korea",
    "pk": "Pakistan", "eg": "Egypt", "ng": "Nigeria", "vn": "Vietnam", "es": "Spain", "it": "Italy",
    "ar": "Argentina", "ca": "Canada", "sa": "Saudi Arabia", "ma": "Morocco", "pl": "Poland",
    "co": "Colombia", "th": "Thailand", "bd": "Bangladesh", "my": "Malaysia", "au": "Australia",
    "nl": "Netherlands", "pt": "Portugal", "se": "Sweden", "gr": "Greece", "dz": "Algeria", "ke": "Kenya",
    "za": "South Africa", "cl": "Chile", "pe": "Peru", "ro": "Romania", "kz": "Kazakhstan", "ng2": None,
    "be": "Belgium", "ch": "Switzerland", "at": "Austria", "no": "Norway", "dk": "Denmark", "fi": "Finland",
    "ie": "Ireland", "nz": "New Zealand", "sg": "Singapore", "ae": "UAE", "qa": "Qatar", "tn": "Tunisia",
    "gh": "Ghana", "et": "Ethiopia", "uz": "Uzbekistan", "cz": "Czechia", "hu": "Hungary", "hr": "Croatia",
    "rs": "Serbia", "ec": "Ecuador", "ve": "Venezuela", "uy": "Uruguay", "jm": "Jamaica", "np": "Nepal",
    "lk": "Sri Lanka", "mn": "Mongolia", "is": "Iceland", "cy": "Cyprus", "br2": None,
}
COUNTRIES = {k: v for k, v in COUNTRIES.items() if v}


@lru_cache(maxsize=512)
def flag_surface(code, size=256, shape="1x1"):
    """Bayragi cairo ImageSurface olarak dondurur (kare ya da 4x3)."""
    folder = ASSETS / ("flags" if shape == "1x1" else "flags4x3")
    w, h = (size, size) if shape == "1x1" else (size, int(size * 3 / 4))
    png = cairosvg.svg2png(url=str(folder / f"{code}.svg"), output_width=w, output_height=h)
    return cairo.ImageSurface.create_from_png(io.BytesIO(png))


def paint_flag(ctx, code, x, y, w, h, shape="4x3", alpha=1.0):
    """Bayragi verilen kutuya ciz (en yakin onbellek boyutuyla)."""
    size = 128 if w <= 128 else 256 if w <= 256 else 512
    s = flag_surface(code, size, shape)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(w / s.get_width(), h / s.get_height())
    ctx.set_source_surface(s, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint_with_alpha(alpha)
    ctx.restore()
