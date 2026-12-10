# Brain Glitch - tek calistirma: video uret -> Buffer ile paylas -> history.json + meta.json guncelle
# Ayarlar config.json'dan okunur (panel duzenler). DRY_RUN=1 ise sadece video uretir.
import datetime
import json
import os
import sys
from pathlib import Path

from make_video import render

ROOT = Path(__file__).resolve().parent
HIST = ROOT / "history.json"
CFG = ROOT / "config.json"


def load_json(p, default):
    try:
        return json.loads(p.read_text())
    except Exception:
        return default


def main():
    cfg = load_json(CFG, {})
    history = load_json(HIST, [])
    dry = os.environ.get("DRY_RUN", "0") == "1"
    meta = render(history=history, out="out", allowed=cfg.get("kinds"))
    print(f"Video hazir: {meta['kind']} / {meta['detail']} / {meta['duration']} sn "
          f"(render {meta['render_seconds']} sn)")
    print(f"Baslik: {meta['title']}")

    results, failed = {}, False
    if dry:
        print("DRY_RUN: paylasim atlandi")
    else:
        from post_buffer import post_all, BufferError
        try:
            results = post_all(meta["file"], meta, cfg.get("services"))
            failed = not all(r["ok"] for r in results.values())
        except BufferError as e:
            print(f"Buffer hatasi: {e}")
            results, failed = {"buffer": {"ok": False, "error": str(e)[:600]}}, True

    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    entry = {
        "time": now, "kind": meta["kind"], "detail": meta["detail"], "scene": meta.get("scene"),
        "flag": meta.get("flag"), "seed": meta["seed"], "title": meta["title"],
        "dry_run": dry, "results": results,
        "event": os.environ.get("GITHUB_EVENT_NAME", "local"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
    }
    history.append(entry)
    HIST.write_text(json.dumps(history[-300:], indent=1, ensure_ascii=False))
    meta.update({"time": now, "dry_run": dry, "results": results})
    Path("out/meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    if failed:
        sys.exit(1)  # GitHub e-posta ile haber verir


if __name__ == "__main__":
    main()
