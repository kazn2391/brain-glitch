# Brain Glitch - Buffer API ile TikTok / YouTube / X paylasimi
# Kurulum testi:  python post_buffer.py --check
import argparse
import base64
import json
import os
import time

import requests

API = "https://api.buffer.com"
UPLOAD = "https://uploads.buffer.com/uploads"
DEFAULT_SERVICES = "tiktok,youtube,twitter"


class BufferError(Exception):
    pass


def _key():
    k = os.environ.get("BUFFER_API_KEY", "").strip()
    if not k:
        raise BufferError("BUFFER_API_KEY tanimli degil (GitHub > Settings > Secrets)")
    return k


def gql(query, variables=None):
    r = requests.post(API, json={"query": query, "variables": variables or {}},
                      headers={"Authorization": f"Bearer {_key()}",
                               "Content-Type": "application/json"}, timeout=60)
    if r.status_code != 200:
        raise BufferError(f"HTTP {r.status_code}: {r.text[:600]}")
    data = r.json()
    if data.get("errors"):
        raise BufferError(json.dumps(data["errors"], ensure_ascii=False)[:900])
    return data["data"]


def get_org_id():
    env = os.environ.get("BUFFER_ORG_ID", "").strip()
    if env:
        return env
    orgs = gql("query { account { organizations { id name } } }")["account"]["organizations"]
    if not orgs:
        raise BufferError("Buffer hesabinda organizasyon bulunamadi")
    return orgs[0]["id"]


def get_channels(org_id):
    q = """query($input: ChannelsInput!) {
      channels(input: $input) { id name displayName service isQueuePaused }
    }"""
    return gql(q, {"input": {"organizationId": org_id}})["channels"]


def _find_status(obj, aid):
    if isinstance(obj, dict):
        if obj.get("id") == aid and "status" in obj:
            return obj["status"]
        for v in obj.values():
            s = _find_status(v, aid)
            if s:
                return s
    elif isinstance(obj, list):
        for v in obj:
            s = _find_status(v, aid)
            if s:
                return s
    return None


def wait_ready(aid, org_id, timeout=300):
    q = "query($input: AssetsInput!) { assets(input: $input) { id status } }"
    delay, t0 = 5, time.time()
    while time.time() - t0 < timeout:
        time.sleep(delay)
        try:
            st = _find_status(gql(q, {"input": {"ids": [aid], "organizationId": org_id}}), aid)
        except BufferError as e:
            print(f"  (asset durum sorgusu calismadi, 30 sn bekleyip devam: {e})")
            time.sleep(30)
            return
        if st == "ready":
            return
        if st == "failed":
            raise BufferError("Buffer videoyu isleyemedi (asset failed)")
        delay = min(delay * 2, 60)
    raise BufferError("Video isleme zaman asimi")


def upload_video(path, org_id):
    size = os.path.getsize(path)
    meta = ",".join(f"{k} {base64.b64encode(v.encode()).decode()}"
                    for k, v in [("filename", os.path.basename(path)), ("organizationId", org_id)])
    with open(path, "rb") as f:
        body = f.read()
    for attempt in range(3):
        r = requests.post(UPLOAD, data=body, timeout=300, headers={
            "Authorization": f"Bearer {_key()}",
            "Tus-Resumable": "1.0.0",
            "Content-Type": "application/offset+octet-stream",
            "Upload-Length": str(size),
            "Upload-Metadata": meta,
        })
        if r.status_code == 429:
            time.sleep(int(r.headers.get("Retry-After", "30")))
            continue
        break
    if r.status_code not in (200, 201):
        raise BufferError(f"Video yukleme hatasi HTTP {r.status_code}: {r.text[:500]}")
    asset = r.json()
    if isinstance(asset.get("asset"), dict):
        asset = asset["asset"]
    aid = asset.get("id")
    if not aid:
        raise BufferError(f"Yukleme cevabinda asset id yok: {str(asset)[:300]}")
    if asset.get("status") != "ready":
        wait_ready(aid, org_id)
    return aid


MUTATION = """mutation($input: CreatePostInput!) {
  createPost(input: $input) {
    __typename
    ... on PostActionSuccess { post { id } }
    ... on MutationError { message }
  }
}"""


def create_post(channel, asset_id, meta):
    svc = channel["service"]
    text = {"youtube": meta["youtube_description"], "twitter": meta["x_text"]}.get(
        svc, meta["tiktok_caption"])
    inp = {
        "channelId": channel["id"],
        "schedulingType": "automatic",
        "mode": "shareNow",
        "text": text,
        "assets": [{"video": {"id": asset_id, "metadata": {"thumbnailOffset": 1500}}}],
    }
    if svc == "youtube":
        inp["metadata"] = {"youtube": {
            "title": meta["youtube_title"], "privacy": "public", "categoryId": "27",
            "madeForKids": False, "notifySubscribers": True, "type": "short",
            "embeddable": True, "license": "youtube"}}
    elif svc == "tiktok":
        inp["metadata"] = {"tiktok": {"title": meta["title"][:90]}}
    res = gql(MUTATION, {"input": inp})["createPost"]
    if res.get("__typename") != "PostActionSuccess":
        raise BufferError(f"{res.get('__typename')}: {res.get('message')}")
    return res["post"]["id"]


# ---------------------------------------------------------------- Instagram
def notify_scheduling():
    """Buffer'in 'bildirimle paylas' secenegi (Notify Me) icin semadaki deger adini bulur."""
    try:
        cpi = _itype("CreatePostInput")
        f = next((x for x in (cpi.get("inputFields") or []) if x["name"] == "schedulingType"), None)
        enum_name = _unwrap(f["type"])[0] if f else "SchedulingType"
        vals = [e["name"] for e in (_itype(enum_name).get("enumValues") or [])]
        return next((v for v in vals if "notif" in v.lower()), "notification")
    except Exception:
        return "notification"


def create_ig_post(channel, asset_id, kind, ig_type, caption, audio=None, notify=False, note=""):
    """kind: image|video, ig_type: reel|story|post.
    notify=True: Buffer telefona bildirim yollar, Kursat Instagram'da trend muzigi ekleyip paylasir
    (Instagram muzikli Story'nin otomatik paylasilmasina izin vermiyor). note: bildirimde gorunen ses onerisi."""
    asset = {"image": {"id": asset_id}} if kind == "image" else {"video": {"id": asset_id}}
    meta = {"type": ig_type, "shouldShareToFeed": ig_type == "reel"}
    if audio and ig_type == "reel":
        meta["audio"] = audio
    inp = {"channelId": channel["id"], "schedulingType": notify_scheduling() if notify else "automatic",
           "mode": "shareNow", "assets": [asset], "metadata": {"instagram": meta}}
    if ig_type != "story" and caption:
        inp["text"] = caption
    elif notify and note:
        inp["text"] = note
    res = gql(MUTATION, {"input": inp})["createPost"]
    if res.get("__typename") != "PostActionSuccess":
        raise BufferError(f"{res.get('__typename')}: {res.get('message')}")
    return res["post"]["id"]


_TYPE_Q = """query($n: String!) { __type(name: $n) { name kind
  fields { name args { name type { ...T } } type { ...T } } inputFields { name type { ...T } }
  possibleTypes { name } enumValues { name } } }
fragment T on __Type { name kind ofType { name kind ofType { name kind ofType { name kind } } } }"""
_type_cache = {}


def _itype(name):
    if name not in _type_cache:
        _type_cache[name] = gql(_TYPE_Q, {"n": name})["__type"] or {}
    return _type_cache[name]


def _unwrap(t):
    is_list = False
    while t and t.get("name") is None:
        if t.get("kind") == "LIST":
            is_list = True
        t = t.get("ofType")
    return (t or {}).get("name"), (t or {}).get("kind"), is_list


AUDIO_KEYS = ["audioId", "id", "title", "duration", "durationMs", "type", "displayArtist", "artist",
              "creatorUsername"]


def _audio_list_path(type_name, depth=0):
    """Basarili cevapta ses listesini bul: [alan, (alan2)] ve oge tipinin alanlari."""
    t = _itype(type_name)
    for f in t.get("fields") or []:
        name, kind, is_list = _unwrap(f["type"])
        if kind != "OBJECT":
            continue
        sub = {x["name"] for x in (_itype(name).get("fields") or [])}
        if is_list and ("audioId" in sub or ("id" in sub and "title" in sub)):
            return [f["name"]], [k for k in AUDIO_KEYS if k in sub]
        if depth < 1:
            r = _audio_list_path(name, depth + 1)
            if r:
                return [f["name"]] + r[0], r[1]
    return None


def trending_audio(channel_id, rng, avoid=()):
    """Instagram'in trend seslerinden birini secer (Buffer API). Olmazsa None + sebep."""
    try:
        q = next((f for f in _itype("Query").get("fields") or [] if f["name"].lower() == "trendinginstagramaudio"), None)
        if not q:
            return None, "Buffer API'de trend ses sorgusu yok"
        arg = q["args"][0]
        arg_type = _unwrap(arg["type"])[0]
        ret_name, ret_kind, _ = _unwrap(q["type"])
        rt = _itype(ret_name)
        members = [p["name"] for p in (rt.get("possibleTypes") or [])] or [ret_name]
        success = next((m for m in members if "success" in m.lower()), members[0])
        found = _audio_list_path(success)
        if not found:
            return None, "trend ses listesi okunamadi"
        path, keys = found
        enum_vals = [e["name"] for e in (_itype("InstagramAudioType").get("enumValues") or [])]
        order = sorted(enum_vals, key=lambda v: 0 if "music" in v.lower() else 1)
        sel = " ".join(keys)
        inner = sel
        for fld in reversed(path):
            inner = f"{fld} {{ {inner} }}"
        query = (f"query($input: {arg_type}!) {{ {q['name']}({arg['name']}: $input) {{ __typename "
                 f"... on {success} {{ {inner} }} }} }}")
        for av in order or ["music"]:
            d = gql(query, {"input": {"audioType": av, "channelId": channel_id}})[q["name"]]
            if d.get("__typename") != success:
                return None, f"{d.get('__typename')}: Instagram'i Buffer'a Facebook ile baglamak gerekebilir"
            items = d
            for fld in path:
                items = items.get(fld) if isinstance(items, dict) else None
            items = [x for x in (items or []) if (x.get("audioId") or x.get("id")) not in set(avoid)]
            if not items:
                continue
            it = rng.choice(items[:10])
            dur = int(it.get("duration") or it.get("durationMs") or 30000)
            if dur < 1000:
                dur *= 1000
            audio = {"audioId": str(it.get("audioId") or it.get("id")), "title": it.get("title") or "Trend ses",
                     "duration": dur, "type": it.get("type") or av}
            if it.get("displayArtist") or it.get("artist"):
                audio["displayArtist"] = it.get("displayArtist") or it.get("artist")
            if it.get("creatorUsername"):
                audio["creatorUsername"] = it["creatorUsername"]
            return audio, None
        return None, "trend ses bulunamadi"
    except Exception as e:
        return None, f"trend ses alinamadi: {str(e)[:200]}"


def wanted_services(services=None):
    if services:
        return [s.strip().lower() for s in services]
    raw = os.environ.get("BUFFER_SERVICES", "").strip() or DEFAULT_SERVICES
    return [s.strip().lower() for s in raw.split(",") if s.strip()]


def post_all(video_path, meta, services=None):
    services = wanted_services(services)
    org = get_org_id()
    chans = [c for c in get_channels(org) if c["service"] in services]
    if not chans:
        raise BufferError(f"Buffer'da bagli kanal yok (aranan: {services})")
    results = {}
    for ch in chans:
        label = f"{ch['service']}:{ch.get('displayName') or ch.get('name')}"
        try:
            aid = upload_video(video_path, org)
            pid = create_post(ch, aid, meta)
            results[label] = {"ok": True, "post_id": pid}
            print(f"  OK  {label} -> {pid}")
        except Exception as e:  # bir kanal patlarsa digerleri devam etsin
            results[label] = {"ok": False, "error": str(e)[:600]}
            print(f"  HATA {label}: {e}")
    return results


def check(json_path=None):
    """Baglanti testi: hesap + kanallar. Panel bu sonucu data dalindan okur."""
    import datetime
    out = {"ok": False, "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "channels": [], "error": None}
    try:
        org = get_org_id()
        out["org"] = org
        for c in get_channels(org):
            out["channels"].append({"service": c["service"], "name": c.get("displayName") or c.get("name"),
                                    "id": c["id"], "paused": c.get("isQueuePaused")})
        out["ok"] = True
    except Exception as e:
        out["error"] = str(e)[:600]
    if json_path:
        with open(json_path, "w") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Baglantiyi ve kanallari listele")
    ap.add_argument("--json", help="Sonucu bu dosyaya yaz (panel icin)")
    a = ap.parse_args()
    if a.check:
        r = check(a.json)
        if not r["ok"]:
            print("HATA:", r["error"])
        else:
            print("Organizasyon:", r["org"])
            for c in r["channels"]:
                print(f"  {c['service']:10s} {c['name']}  (queuePaused={c['paused']})")
