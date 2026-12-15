# Brain Glitch - tek video uret: tur sec, kareleri yaz, ses ekle, meta.json kaydet
# Kullanim: python make_video.py [--kind afterimage_scene] [--seed 123] [--out out]
import argparse
import json
import random
import time
from pathlib import Path

import cv2

from generator.audio import build_audio
from generator.core import VideoWriter, mux
from generator.illusions import ILLUSIONS
from generator.texts import make_meta

# En cok izlenen tur (renkli afterimage) daha sik gelsin
WEIGHTS = {
    "afterimage_scene": 3.0,
    "afterimage_flag": 2.0,
    "spiral": 1.5,
    "lilac": 1.0,
    "mib": 1.0,
    "troxler": 1.0,
    "grid": 1.0,
    "race": 4.0,     # bayrak toplari eleme yarisi (fizik)
    "compare": 3.5,  # yukselen sutunlarla boy karsilastirma (dogrulanmis veri)
}


def choose(rng, history, allowed=None):
    pool = [k for k in WEIGHTS if not allowed or k in allowed] or list(WEIGHTS)
    recent = [h.get("kind") for h in history[-2:]]
    recent_details = {h.get("detail") for h in history[-12:]}
    kinds = [k for k in pool if k not in recent] or pool
    kind = rng.choices(kinds, weights=[WEIGHTS[k] for k in kinds])[0]
    return kind, recent_details


def render(kind=None, seed=None, out="out", history=None, allowed=None):
    history = history or []
    seed = seed if seed is not None else random.SystemRandom().randint(1, 10 ** 9)
    rng = random.Random(seed)
    if kind is None:
        kind, avoid = choose(rng, history, allowed)
    else:
        avoid = set()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if kind in ("race", "compare"):
        return render_viral(kind, seed, rng, out, history)
    raw, wav, final = out / "_video.mp4", out / "_audio.wav", out / "video.mp4"

    kwargs = {}
    # ayni sahne/bayrak yakin zamanda kullanildiysa baska sec
    if kind in ("afterimage_scene", "spiral"):
        from generator.scenes import SCENES
        used = {h.get("scene") for h in history[-6:]}
        opts = [s for s in SCENES if s not in used] or list(SCENES)
        kwargs["scene"] = rng.choice(opts)
    if kind == "afterimage_flag":
        from generator.flags import FLAGS
        opts = [f for f in FLAGS if f not in avoid] or list(FLAGS)
        kwargs["flag"] = rng.choice(opts)

    t0 = time.time()
    wr = VideoWriter(raw)
    info = ILLUSIONS[kind](rng, wr, **kwargs)
    wr.close()
    duration = wr.t
    build_audio(wav, duration, wr.events, seed=seed)
    mux(raw, wav, final)
    raw.unlink(missing_ok=True)
    wav.unlink(missing_ok=True)
    preview = info.pop("preview", None)
    if preview is not None:
        cv2.imwrite(str(out / "preview.jpg"), cv2.resize(preview, (540, 960)),
                    [cv2.IMWRITE_JPEG_QUALITY, 85])
    meta = make_meta(rng, kind, info, info.get("why", ""))
    meta.update({"seed": seed, "detail": info.get("detail"), "scene": info.get("scene"),
                 "flag": info.get("flag"), "duration": round(duration, 2),
                 "render_seconds": round(time.time() - t0, 1), "file": str(final)})
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    return meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=list(ILLUSIONS))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--out", default="out")
    a = ap.parse_args()
    m = render(a.kind, a.seed, a.out)
    print(json.dumps(m, indent=2, ensure_ascii=False))


def render_viral(kind, seed, rng, out, history):
    """Yaris / karsilastirma videolari: kendi ses ve goruntusuyle tek parca uretilir."""
    import subprocess
    from generator.viral_meta import compare_meta, race_meta
    t0 = time.time()
    final = out / "video.mp4"
    if kind == "race":
        from generator.race import render_race
        info = render_race(final, seed=seed)
        meta = race_meta(rng, info)
        detail = "winner " + info["winner"]
    else:
        from generator.compare import DATA, render_compare
        recent = {h.get("detail") for h in history[-8:]}
        topics = [t for t in DATA if t not in recent] or list(DATA)
        topic = rng.choice(topics)
        info = render_compare(final, topic, seed=seed)
        meta = compare_meta(rng, DATA[topic])
        detail = topic
    # onizleme: videonun ortalarindan bir kare
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(info["duration"] * 0.6), "-i", str(final),
                    "-frames:v", "1", "-vf", "scale=540:960", str(out / "preview.jpg")], check=False)
    meta.update({"kind": kind, "seed": seed, "detail": detail, "scene": None, "flag": None,
                 "duration": info["duration"], "render_seconds": round(time.time() - t0, 1), "file": str(final)})
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    return meta
