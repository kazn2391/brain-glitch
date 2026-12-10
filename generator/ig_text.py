# GAYA / Agartha Instagram metinleri: Claude (gorsele bakarak) ya da hazir sablonlar
import base64
import json
import os
import re

import requests

BRAND_PROFILES = {
    "gaya": (
        "GAYA (@gaya.cyprus): Kuzey Kıbrıs'ta premium dekoratif taş ve epoksi tasarım markası. Taş görünümlü "
        "mobilya, epoksi tezgah, masa ve yüzeyler; kişiye özel üretim. Ses: sessiz lüks; sakin, zarif, kendinden "
        "emin, abartısız. Renk dili Kıbrıs'ın jeolojik tonları (Karpaz, Meserya, Lapta paletleri). Üretim "
        "tarafı kardeş atölye @agartha_workshop_cyprus. Çağrı: teklif için DM, size özel tasarım."),
    "agartha": (
        "Agartha Workshop Cyprus (@agartha_workshop_cyprus): Lefkoşa'da 8 yıllık reçine ve ahşap atölyesi; "
        "epoksi ve pigment satışı da yapar. Ses: samimi, kuru esprili, satış kokmayan; ham süreç (dökme, "
        "zımpara, kalıp, zeytin ağacı). \"Bu ada benim ham maddem\" cümlesini ve benzerini asla kullanma. Vitrin markası @gaya.cyprus. "
        "Çağrı: atölyeye uğrayın, sipariş için DM."),
}

RULES = """Kurallar:
- Dil tatlı, sıcak, samimi; kısa ve öz. Yer adları (Lefkoşa, Girne, İskele, Kıbrıs) asıl hashtag'lerde olsun; açıklamada en fazla bir kez, doğal geçebilir, liste gibi sıralama.
- title1 + title2 toplam en fazla 5 kelime, cümle düzeninde, ünlem yok. title1 kanca, title2 tamamlar (boş olabilir).
- label: 1-3 kelime (örn. "El yapımı", "Atölyeden", "Size özel", "Girne'ye gidiyor").
- tagline: 2-4 kelimelik küçük alt satır, aralarında " · " (örn. "El yapımı · Lefkoşa").
- "Kıbrıs'ta tek", "en iyi", "bir numara" gibi iddialar yasak; "Kıbrıs'ta, elde", "size özel" gibi sakin, doğru ifadeler.
- caption: 1-3 kısa cümle, 1-3 emoji, son satır kısa çağrı (DM / uğrayın). Arada bir diğer markayı etiketle.
- hashtags: TAM 5 adet (Instagram 5'ten fazlasına izin vermiyor). 1 marka etiketi ({brand_tag}) + 2 yerel (#kıbrıs #kktc #northcyprus #lefkoşa #girne #iskele #kyrenia arasından, her seferinde farklı) + 2 konuya uygun (#epoxyresin #epoksi #resinart #rivertable #interiordesign #içmimari #handmade #olivewood vb.). Açıklamanın içine hashtag yazma.
- Fotoğrafta gördüğünü anlat; görmediğin özelliği uydurma. Not verilmişse ona sadık kal.
- Sadece JSON döndür: {"label": "...", "title1": "...", "title2": "...", "tagline": "...", "caption": "...", "hashtags": ["#..."]}"""

LANG = {
    "tr": "Dil: Türkçe.",
    "tr+en": "Dil: label ve başlık Türkçe. caption önce Türkçe, sonra boş satır ve kısa İngilizce karşılığı.",
    "en": "Dil: her şey İngilizce (label ve başlık dahil).",
}

FORMAT_HINT = {
    "post": "Akışta fotoğraf gönderisi.", "reel": "Reels videosu (ekranda başlık görünür).",
    "story": "Story (açıklama görünmez; sadece label ve başlık ekranda).",
}

TEMPLATES = {
    "gaya": {
        "labels": ["Size özel", "El yapımı", "Taş & Işık", "Kıbrıs'ta, elde", "Yeni yüzey"],
        "titles": [("Her biri tek.", ""), ("Taşın içinden", "akan bir nehir"), ("Hayalinizdeki", "her renk"),
                   ("Kıbrıs'ta, elde.", ""), ("Size özel.", ""), ("Işığı tutan", "yüzeyler"), ("Sessiz", "bir lüks")],
        "captions": [
            "Taşın derinliği, epoksinin ışığı. Lefkoşa'da, elde ✨",
            "Girne'deki bir mutfağa yakışacak türden. Rengini birlikte seçelim 🤍",
            "İskele'nin denizinden ilham, Kıbrıs'ın taşından. Size özel.",
            "Her yüzey kendi hikâyesiyle gelir. Bu da Kıbrıs'tan, sizin için ✨",
        ],
        "cta": "Teklif için DM 🤍",
        "brand_tag": "#gayacyprus",
        "local": ["#kıbrıs", "#kktc", "#northcyprus", "#lefkoşa", "#girne", "#iskele", "#kyrenia"],
        "topic": ["#epoxyresin", "#epoksi", "#interiordesign", "#içmimari", "#dekorasyon", "#luxuryinterior",
                  "#rivertable", "#stonedesign"],
    },
    "agartha": {
        "labels": ["Atölyeden", "El yapımı", "Ham süreç", "Bugün tezgahta"],
        "titles": [("Kalıptan yeni", "çıktı"), ("Dök, bekle,", "zımparala."), ("Atölyede", "bugün"),
                   ("Zeytin ağacı", "ve reçine"), ("Sabırla", "dökülür."), ("Toz, reçine", "ve sabır")],
        "captions": [
            "Bugün Lefkoşa'daki tezgahta bu vardı. Reçine acele sevmez, biz de öğrendik 🪵",
            "Ahşap Kıbrıs'tan, sabır bizden. Gerisi zımpara ✨",
            "Kalıptan çıkınca hep aynı heyecan. Girne'ye de, İskele'ye de gider 🤍",
            "Zeytin ağacı ve reçine, Kıbrıs'ta bir tezgahta buluştu 🌿",
        ],
        "cta": "Atölyeye uğrayın ya da DM 🪵",
        "brand_tag": "#agarthaworkshop",
        "local": ["#kıbrıs", "#kktc", "#northcyprus", "#lefkoşa", "#girne", "#iskele", "#kyrenia"],
        "topic": ["#resinart", "#epoxyresin", "#woodworking", "#handmade", "#elyapımı", "#olivewood",
                  "#zeytinağacı", "#epoksi"],
    },
}


def template_text(brand, note, lang, rng):
    t = TEMPLATES[brand]
    t1, t2 = rng.choice(t["titles"])
    cap = rng.choice(t["captions"])
    if note:
        n = note.strip().rstrip(".")
        n = PRICE_RE.sub("", n).strip(" ,-") if "PRICE_RE" in globals() else n
        if n:
            cap = n[0].upper() + n[1:] + ". " + cap
    other = "@agartha_workshop_cyprus" if brand == "gaya" else "@gaya.cyprus"
    cap = f"{cap}\n\n{t['cta']}" + (f"\n{other}" if rng.random() < 0.35 else "")
    # Instagram en fazla 5 hashtag: 1 marka + 2 yerel + 2 konu
    tags = [t["brand_tag"]] + rng.sample(t["local"], 2) + rng.sample(t["topic"], 2)
    label = rng.choice(t["labels"])
    place = rng.choice(["Lefkoşa", "Girne", "İskele", "Kıbrıs"])
    return {"label": label, "title1": t1, "title2": t2, "tagline": f"{label} · {place}", "caption": cap,
            "hashtags": tags, "source": "template"}


def _claude(payload, key):
    last = None
    for version in ("2023-06-01", "2026-10-21"):
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=90, json=payload, headers={
            "x-api-key": key, "anthropic-version": version, "content-type": "application/json"})
        if r.status_code == 200:
            return r.json()
        last = f"HTTP {r.status_code}: {r.text[:300]}"
        if r.status_code != 400 or "version" not in r.text.lower():
            break
    raise RuntimeError(last)


def claude_text(brand, note, fmt_type, lang, jpeg_bytes, key):
    prompt = (f"{BRAND_PROFILES[brand]}\n\nİçerik: {FORMAT_HINT.get(fmt_type, '')}\n"
              f"Kursat'ın notu: {note or '(not yok)'}\n{LANG.get(lang, LANG['tr'])}\n\n"
              + RULES.replace("{brand_tag}", TEMPLATES[brand]["brand_tag"]))
    content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                             "data": base64.b64encode(jpeg_bytes).decode()}},
               {"type": "text", "text": prompt}]
    err = None
    for model in ("claude-sonnet-5-5", "claude-haiku-5-5"):
        try:
            j = _claude({"model": model, "max_tokens": 900, "messages": [{"role": "user", "content": content}]}, key)
            txt = "".join(b.get("text", "") for b in j.get("content", []) if b.get("type") == "text")
            m = re.search(r"\{.*\}", txt, re.S)
            data = json.loads(m.group(0))
            data.setdefault("title2", "")
            data["hashtags"] = [h if h.startswith("#") else "#" + h for h in data.get("hashtags", [])][:MAX_TAGS]
            data["source"] = model
            return data
        except Exception as e:  # sonraki model ya da sablon
            err = e
    raise RuntimeError(f"Claude: {err}")


MAX_TAGS = 5  # Instagram Aralik 2025'ten beri en fazla 5 hashtag kabul ediyor
TAG_RE = re.compile(r"#\w+", re.U)

PRICE_RE = re.compile(r"(\d[\d.,]*)\s*(₺|TL|tl|Tl|€|EUR|eur|£|STG|stg)")


def make_text(brand, note, fmt_type, lang, jpeg_bytes, rng):
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    out = None
    if key and jpeg_bytes:
        try:
            out = claude_text(brand, note, fmt_type, lang, jpeg_bytes, key)
        except Exception as e:
            print(f"  Claude kullanilamadi, sablona gecildi: {e}")
    out = out or template_text(brand, note, lang, rng)
    m = PRICE_RE.search(note or "")
    if m:
        out["price"] = f"{m.group(1)} {m.group(2).upper().replace('₺', 'TL')}"
    return out


def full_caption(t):
    # aciklamadaki hashtagler de sayilir; toplam 5'i asmasin, tekrar olmasin
    body = t.get("caption", "").strip()
    seen, extra = [], []
    for h in TAG_RE.findall(body):
        if h.lower() not in seen:
            seen.append(h.lower())
    if len(seen) > MAX_TAGS:
        body = TAG_RE.sub("", body)
        body = re.sub(r"[ \t]+", " ", body).strip()
        seen = []
    for h in t.get("hashtags", []):
        if len(seen) + len(extra) >= MAX_TAGS:
            break
        if h.lower() not in seen and h.lower() not in [x.lower() for x in extra]:
            extra.append(h)
    tags = " ".join(extra)
    return (body + ("\n\n" + tags if tags else ""))[:2150]


def claude_ping():
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return {"ok": False, "error": "ANTHROPIC_API_KEY yok (açıklamalar şablonla yazılır)"}
    try:
        _claude({"model": "claude-haiku-5-5", "max_tokens": 5,
                 "messages": [{"role": "user", "content": "ping"}]}, key)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}
