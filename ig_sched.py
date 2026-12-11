# Instagram zamanlama yardimcilari (sadece standart kutuphane; workflow'da kurulumdan once calisir)
import copy
import datetime
import json
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Istanbul")
ROOT = Path(__file__).resolve().parent

# feed_times = Reels saatleri (sadece videodan), story_times = Story saatleri (her zaman 5-6 aktif story)
DEFAULT_IG = {
    "paused": True,
    "reuse_days": 14,
    "photo_reels": False,
    "trending_audio": True,
    "story_music": True,     # Story'ler Buffer bildirimiyle gelir; Kursat trend sesi ekleyip paylasir
    "overlay_text": False,   # gorsellerde yazi yok; metin aciklama ve hashtag'lerde
    "design_templates": True,  # kirmizi tonlu tasarim story'leri (yan yazi, deste, cerceve...)
    "brands": {
        "gaya": {"enabled": True, "channel": "", "feed_times": ["20:00"],
                 "story_times": ["09:00", "11:30", "14:00", "16:30", "19:00", "21:30"], "lang": "tr+en"},
        "agartha": {"enabled": True, "channel": "", "feed_times": ["18:30"],
                    "story_times": ["09:30", "12:00", "14:30", "17:00", "19:30", "22:00"], "lang": "tr+en"},
    },
}


def merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merge(out[k], v)
        else:
            out[k] = v
    return out


def ig_config(cfg):
    return merge(DEFAULT_IG, (cfg or {}).get("instagram"))


def load_json(path, default):
    try:
        v = json.loads(Path(path).read_text())
        return v if isinstance(v, type(default)) else default
    except Exception:
        return default


def due_slots(ig, state, now=None, window_min=180):
    """Zamani gelmis ve bugun yapilmamis slotlar: [(marka, 'feed'|'story', anahtar)]"""
    now = now or datetime.datetime.now(TZ)
    today = now.strftime("%Y-%m-%d")
    done = state.get("slots_done", {})
    out = []
    for brand, b in ig["brands"].items():
        if not b.get("enabled"):
            continue
        for kind in ("feed", "story"):
            for t in b.get(f"{kind}_times", []):
                try:
                    hh, mm = map(int, t.split(":"))
                except ValueError:
                    continue
                slot = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
                delta = (now - slot).total_seconds() / 60
                key = f"{brand}:{kind}:{t}"
                if 0 <= delta <= window_min and done.get(key) != today:
                    out.append((brand, kind, key))
    return out


if __name__ == "__main__" and "--gate" in sys.argv:
    event = os.environ.get("EVENT", "")
    cfg = load_json(ROOT / "config.json", {})
    ig = ig_config(cfg)
    state = load_json(ROOT / "ig_state.json", {})
    if event != "schedule" and os.environ.get("MODE") != "auto":
        go, why = True, "elle baslatildi"
    elif ig.get("paused"):
        go, why = False, "Instagram duraklatilmis"
    else:
        slots = due_slots(ig, state)
        go, why = bool(slots), ("zamani gelenler: " + ", ".join(k for _, _, k in slots)) if slots else "zamani gelen slot yok"
    print(why)
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a") as f:
        f.write("go=" + ("true" if go else "false") + "\n")
