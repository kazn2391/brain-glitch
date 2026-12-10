# GAYA / Agartha Instagram otomasyonu: kutuphaneden sec -> Tas & Isik ile uret -> Claude ile yaz -> Buffer ile paylas
# Kullanim: python ig_run.py --mode auto|test|now [--brand any|gaya|agartha] [--slot feed|story]
import argparse
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

import cv2

from generator.ig_render import (DESIGN_FORMATS, IG_TYPE, REEL_FORMATS, STORY_FORMATS, compress_video, load_image,
                                 render)
from generator.ig_text import full_caption, make_text
from ig_sched import TZ, due_slots, ig_config, load_json

ROOT = Path(__file__).resolve().parent
LIB = Path(os.environ.get("IG_LIB", ROOT / "ig"))
OUT = ROOT / "out" / "ig"
STATE = ROOT / "ig_state.json"
HIST = ROOT / "ig_history.json"


def ts(s):
    try:
        return datetime.datetime.fromisoformat(s)
    except Exception:
        return None


def thumb_jpeg(item):
    src = LIB / item["path"]
    try:
        if item["type"] == "image":
            img = load_image(src)
        else:
            tmp = OUT / "_frame.jpg"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", str(src), "-frames:v", "1",
                            str(tmp)])
            img = cv2.imread(str(tmp))
        s = 1024 / max(img.shape[:2])
        if s < 1:
            img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()
    except Exception:
        return None


def pick(brand, kind, items, state, ig, now, rng):
    """Once yeni yuklenenler (sirayla), sonra hic denenmemis bicimler, sonra en eski kullanilan."""
    fmts_map = REEL_FORMATS if kind == "feed" else STORY_FORMATS
    uses = state.get("uses", {})
    recent = state.get("recent_fmts", {}).get(f"{brand}:{kind}", [])
    b = ig["brands"][brand]
    per_day = max(1, len(b.get("feed_times", [])) + len(b.get("story_times", [])))
    gap_days = max(1, min(int(ig.get("reuse_days", 14)), len(items) // per_day)) if items else 1
    cands = []
    for it in items:
        fmts = list(fmts_map.get(it["type"], []))
        if kind == "feed" and it["type"] == "image" and not ig.get("photo_reels", False):
            fmts = []
        if not ig.get("overlay_text", False):  # dergi kapagi yazisiz olmaz
            fmts = [f for f in fmts if f != "magazine_story"]
        if not ig.get("design_templates", True):
            fmts = [f for f in fmts if f not in DESIGN_FORMATS]
        u = uses.get(it["id"], [])
        last = max((ts(x["t"]) for x in u if ts(x["t"])), default=None)
        is_recent = last is not None and (now - last).total_seconds() < gap_days * 86400
        used = {x["fmt"] for x in u}
        for f in fmts:
            if kind == "feed":  # Reels profilde kalir: ayni video ayni bicimde 30 gun tekrar etmez
                lf = max((ts(x["t"]) for x in u if x["fmt"] == f and ts(x["t"])), default=None)
                if lf and (now - lf).days < 30:
                    continue
            key = (1 if is_recent else 0, 1 if u else 0, 1 if f in used else 0, recent[-6:].count(f),
                   last.timestamp() if last else 0, it.get("added", ""), rng.random())
            cands.append((key, it, f))
    if not cands:
        return None
    cands.sort(key=lambda c: c[0])
    return cands[0][1], cands[0][2]


def pick_extras(brand, items, primary, state, rng, n=2):
    pool = [i for i in items if i["type"] == "image" and i["id"] != primary["id"]]
    uses = state.get("uses", {})
    pool.sort(key=lambda i: (len(uses.get(i["id"], [])), rng.random()))
    return pool[:n]


def match_channel(channels, wanted, brand):
    if wanted:
        for c in channels:
            if wanted in (c["id"], c.get("name"), c.get("displayName")):
                return c
    for c in channels:
        if brand in (c.get("name", "") + " " + (c.get("displayName") or "")).lower():
            return c
    return None


def assemble_parts(items):
    """Panel buyuk dosyalari 8 MB'lik parcalar halinde yukler; burada tek dosyada birlestirilir."""
    for it in items:
        parts = it.get("parts") or []
        if not parts:
            continue
        dst = LIB / it["path"]
        if dst.exists() and dst.stat().st_size == it.get("size", dst.stat().st_size):
            continue
        if not all((LIB / x).exists() for x in parts):
            print(f"  eksik parca, atlandi: {it.get('id')}")
            continue
        with open(dst, "wb") as f:
            for x in parts:
                f.write((LIB / x).read_bytes())
        print(f"  parcalar birlestirildi: {it['path']} ({len(parts)} parca)")


def maintain_library(lib, state, today):
    """Parcalari temizle, buyuk videolari kucult ve kutuphane dalini tek commit'e indir (depo sismesin)."""
    if not (LIB / ".git").exists():
        return
    changed = False
    items = lib.get("items", [])
    for it in items:
        parts = it.get("parts") or []
        if parts and (LIB / it["path"]).exists():
            for x in parts:
                (LIB / x).unlink(missing_ok=True)
            it.pop("parts", None)
            changed = True
    if changed:
        (LIB / "library.json").write_text(json.dumps({"items": items}, ensure_ascii=False, indent=1))
    for it in items:
        p = LIB / it["path"]
        if it["type"] == "video" and p.exists() and p.stat().st_size > 20_000_000:
            tmp = p.parent / (p.stem + ".tmp.mp4")
            if compress_video(p, tmp) and tmp.exists() and tmp.stat().st_size < p.stat().st_size:
                tmp.replace(p)
                changed = True
                print(f"  sikistirildi: {it['path']}")
            else:
                tmp.unlink(missing_ok=True)
    if not changed and state.get("last_squash") == today:
        return
    git = ["git", "-C", str(LIB), "-c", "user.name=brain-glitch-bot",
           "-c", "user.email=brain-glitch-bot@users.noreply.github.com"]
    head = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    subprocess.run(git + ["checkout", "-q", "--orphan", "squash"])
    subprocess.run(git + ["add", "-A"])
    subprocess.run(git + ["commit", "-qm", "Instagram kutuphanesi"])
    r = subprocess.run(git + ["push", "-q", f"--force-with-lease=ig-media:{head}", "origin", "squash:ig-media"])
    if r.returncode == 0:
        state["last_squash"] = today
        print("  kutuphane dali sadelestirildi")
    else:
        print("  kutuphane bu sefer sadelestirilemedi (panelden yeni yukleme olmus olabilir)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="auto", choices=["auto", "test", "now"])
    ap.add_argument("--brand", default="any")
    ap.add_argument("--slot", default="story", choices=["feed", "story"])
    a = ap.parse_args()

    cfg = load_json(ROOT / "config.json", {})
    ig = ig_config(cfg)
    lib = load_json(LIB / "library.json", {})
    assemble_parts(lib.get("items", []))
    items_all = [i for i in lib.get("items", []) if (LIB / i.get("path", "_")).exists()]
    state = load_json(STATE, {})
    hist = load_json(HIST, [])
    now = datetime.datetime.now(TZ)
    today = now.strftime("%Y-%m-%d")
    rng = random.Random()
    OUT.mkdir(parents=True, exist_ok=True)

    if a.mode == "auto":
        slots = [] if ig.get("paused") else due_slots(ig, state, now)
    else:
        brands = [a.brand] if a.brand in ig["brands"] else [b for b, v in ig["brands"].items() if v.get("enabled")]
        if a.brand == "any":
            with_items = [b for b in brands if any(i["brand"] == b for i in items_all)]
            brands = (with_items or brands)[:1] if a.mode == "test" else (with_items or brands)
        slots = [(b, a.slot, None) for b in brands]
    print("Slotlar:", [(b, k) for b, k, _ in slots] or "yok")
    dry = a.mode == "test"

    pb, org, chans = None, None, {}
    setup_err = None
    if slots and not dry:
        os.environ["BUFFER_API_KEY"] = os.environ.get("BUFFER_IG_API_KEY", "")
        import post_buffer as pb
        try:
            org = pb.get_org_id()
            ig_ch = [c for c in pb.get_channels(org) if c["service"] == "instagram"]
            for b, bv in ig["brands"].items():
                chans[b] = match_channel(ig_ch, bv.get("channel"), b)
        except Exception as e:
            # anahtar bitmis/yanlis olabilir: yine de gecmise yaz ve kutuphane bakimini yap
            setup_err = f"Buffer'a baglanilamadi: {e}"
            print("  " + setup_err)

    failed = False
    for brand, kind, key in slots:
        items = [i for i in items_all if i["brand"] == brand]
        entry = {"time": now.isoformat(timespec="seconds"), "brand": brand, "kind": kind, "dry_run": dry,
                 "event": a.mode, "run_id": os.environ.get("GITHUB_RUN_ID")}
        if setup_err:
            entry.update(status="error", error=setup_err)
            hist.append(entry)
            failed = True
            if key:
                state.setdefault("slots_done", {})[key] = today
            continue
        choice = pick(brand, kind, items, state, ig, now, rng)
        if not choice:
            entry.update(status="empty", note="Kütüphanede uygun içerik yok" +
                         (" (Reels için video yükle)" if kind == "feed" else ""))
            hist.append(entry)
            if key:
                state.setdefault("slots_done", {})[key] = today
            print(f"  {brand}/{kind}: icerik yok")
            continue
        item, fmt = choice
        try:
            lang = ig["brands"][brand].get("lang", "tr+en")
            overlay = bool(ig.get("overlay_text", False))
            if IG_TYPE[fmt] == "story" and not overlay:
                text = {"source": "-"}  # yazisiz story: ne gorselde ne aciklamada metin var
            else:
                text = make_text(brand, item.get("note", ""), IG_TYPE[fmt], lang, thumb_jpeg(item), rng)
            extras = [LIB / x["path"] for x in pick_extras(brand, items, item, state, rng)] \
                if fmt in ("card_story", "magazine_story", "trio_story") else []
            res = render(fmt, LIB / item["path"], OUT / f"{brand}_{kind}", brand, text, rng, item["type"], extras,
                         overlay=overlay, lang=lang, avoid=state.get("recent_titles", [])[-8:])
            if res.get("title"):  # tasarim sablonunun sozu gecmiste gorunsun, yakinda tekrar etmesin
                text["title1"], text["title2"] = res["title"], ""
                state["recent_titles"] = (state.get("recent_titles", []) + [res["title"]])[-20:]
            caption = full_caption(text) if res["ig_type"] != "story" else ""
            entry.update(item=item["id"], format=fmt, ig_type=res["ig_type"],
                         title=(text.get("title1", "") + " " + text.get("title2", "")).strip(),
                         caption=caption, text_source=text.get("source"), note=item.get("note", ""))
            print(f"  {brand}/{kind}: {item['id']} -> {fmt} ({text.get('source')})")
            results = {}
            if not dry:
                ch = chans.get(brand)
                if not ch:
                    raise RuntimeError(f"{brand} için Instagram kanalı bulunamadı. Panelde Instagram > Kanal "
                                       f"eşleştirmesini kontrol et.")
                audio, sug, note = None, None, ""
                avoid = state.get("recent_audio", [])[-20:]
                story_music = res["ig_type"] == "story" and ig.get("story_music", True)
                if res["ig_type"] == "reel" and ig.get("trending_audio", True):
                    audio, why = pb.trending_audio(ch["id"], rng, avoid)
                    entry["audio_note"] = why
                    if audio:
                        audio["audioVolume"] = 100
                        audio["videoVolume"] = 0 if fmt == "tas_reel" else 30
                elif story_music:
                    # Instagram muzikli Story'yi otomatik paylastirmiyor: Buffer bildirim yollar,
                    # Kursat onerilen trend sesi ekleyip paylasir
                    sug, why = pb.trending_audio(ch["id"], rng, avoid)
                    if sug:
                        note = "🎵 Trend ses önerisi: " + sug["title"] + (
                            f" · {sug['displayArtist']}" if sug.get("displayArtist") else "")
                    else:
                        entry["audio_note"] = why
                        note = "🎵 Instagram'da Müzik > Trend'den bir ses ekle"
                # denemeler: (bildirim, not, ses). Olmazsa bir sonrakine gecilir; en son otomatik ve sessiz.
                tries = ([(True, note, None), (True, "", None)] if story_music else []) + \
                    ([(False, "", audio)] if audio else []) + [(False, "", None)]
                pid, used, last_err = None, None, None
                for t_notify, t_note, t_audio in tries:
                    try:
                        pid = pb.create_ig_post(ch, pb.upload_video(res["path"], org), res["kind"], res["ig_type"],
                                                caption, t_audio, notify=t_notify, note=t_note)
                        used = (t_notify, t_audio)
                        break
                    except pb.BufferError as e:
                        last_err = e
                        print(f"  deneme olmadi ({'bildirim' if t_notify else 'otomatik'}"
                              f"{', sesli' if t_audio else ''}): {str(e)[:160]}")
                if pid is None:
                    raise last_err
                if story_music and not used[0]:
                    entry["audio_note"] = f"bildirim olmadı, otomatik sessiz paylaşıldı: {str(last_err)[:160]}"
                if audio and not used[1]:
                    entry["audio_note"] = f"ses eklenemedi, sessiz paylaşıldı: {str(last_err)[:160]}"
                chosen = used[1] or (sug if used[0] else None)
                if chosen:
                    entry["audio"] = chosen["title"] + (
                        f" · {chosen.get('displayArtist')}" if chosen.get("displayArtist") else "")
                    state.setdefault("recent_audio", []).append(chosen["audioId"])
                    state["recent_audio"] = state["recent_audio"][-40:]
                entry["publish"] = "notify" if used[0] else "auto"
                results[f"instagram:{ch.get('displayName') or ch.get('name')}"] = {
                    "ok": True, "post_id": pid, "notify": bool(used[0])}
                state.setdefault("uses", {}).setdefault(item["id"], []).append(
                    {"t": now.isoformat(timespec="seconds"), "fmt": fmt, "kind": kind})
            rf = state.setdefault("recent_fmts", {}).setdefault(f"{brand}:{kind}", [])
            rf.append(fmt)
            del rf[:-12]
            entry.update(status="ok", results=results)
            # panel icin son icerik
            ext = ".mp4" if res["kind"] == "video" else ".jpg"
            shutil.copy(res["path"], OUT / f"ig_last_{brand}{ext}")
            if res.get("preview"):
                shutil.copy(res["preview"], OUT / f"ig_last_{brand}_preview.jpg")
            (OUT / f"ig_last_{brand}.json").write_text(json.dumps(dict(entry, media=f"ig_last_{brand}{ext}"),
                                                                 ensure_ascii=False, indent=1))
        except Exception as e:
            failed = True
            entry.update(status="error", error=str(e)[:600],
                         results={f"instagram:{brand}": {"ok": False, "error": str(e)[:600]}})
            print(f"  HATA {brand}/{kind}: {e}")
        hist.append(entry)
        if key:
            state.setdefault("slots_done", {})[key] = today

    if not dry:
        try:
            maintain_library(lib, state, today)
        except Exception as e:
            print("  kutuphane bakimi atlandi:", e)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    HIST.write_text(json.dumps(hist[-500:], ensure_ascii=False, indent=1))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
