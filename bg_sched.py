# Brain Glitch zamanlayicisi: panelin yazdigi saatlerden (autopost.yml, UTC) hangisinin zamani geldi ve
# henuz paylasilmadi? Ayni slot iki kez paylasilmaz: gecmiste o saatten sonra gercek paylasim varsa atlanir.
import datetime
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UTC = datetime.timezone.utc
WF = ROOT / ".github" / "workflows" / "autopost.yml"


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default


def slot_times(wf_text):
    """BG-SCHEDULE blogundaki 'M H * * *' satirlari -> [(saat, dakika)] (UTC)."""
    a, b = wf_text.find("BG-SCHEDULE-START"), wf_text.find("BG-SCHEDULE-END")
    if a < 0 or b < 0:
        return []
    return [(int(h), int(m)) for m, h in re.findall(r'cron:\s*"(\d+)\s+(\d+)\s+\*\s+\*\s+\*"', wf_text[a:b])]


def due(cfg, hist, wf_text, now=None, window_min=180):
    if cfg.get("paused"):
        return []
    now = now or datetime.datetime.now(UTC)
    posted = []
    for e in hist:
        if e.get("dry_run") or not e.get("time"):
            continue
        try:
            t = datetime.datetime.fromisoformat(e["time"])
            posted.append(t if t.tzinfo else t.replace(tzinfo=UTC))
        except ValueError:
            pass
    out = []
    for h, m in slot_times(wf_text):
        for d in (0, 1):  # gece yarisini gecen slotlar icin dunu de dene
            slot = (now - datetime.timedelta(days=d)).replace(hour=h, minute=m, second=0, microsecond=0)
            delta = (now - slot).total_seconds() / 60
            if 0 <= delta <= window_min and not any(t >= slot for t in posted):
                out.append(f"{(h + 3) % 24:02d}:{m:02d}")
    return out


if __name__ == "__main__" and "--gate" in sys.argv:
    event = os.environ.get("EVENT", "")
    auto = os.environ.get("AUTO", "") == "true"
    cfg = load_json(ROOT / "config.json", {})
    if event != "schedule" and not auto:
        go, why = True, "elle baslatildi"
    else:
        d = due(cfg, load_json(ROOT / "history.json", []), WF.read_text())
        go, why = bool(d), ("zamani gelen (TR): " + ", ".join(d)) if d else "zamani gelen paylasim yok"
    print(why)
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a") as f:
        f.write("go=" + ("true" if go else "false") + "\n")
