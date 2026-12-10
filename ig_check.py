# Instagram baglanti testi: ikinci Buffer hesabi + Claude anahtari. Panel sonucu data dalindan okur.
import argparse
import datetime
import json
import os

import post_buffer as pb
from generator.ig_text import claude_ping


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="check_ig.json")
    a = ap.parse_args()
    out = {"ok": False, "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "channels": [], "error": None}
    key = os.environ.get("BUFFER_IG_API_KEY", "").strip()
    if not key:
        out["error"] = "Instagram için Buffer anahtarı (BUFFER_IG_API_KEY) kayıtlı değil"
    else:
        os.environ["BUFFER_API_KEY"] = key
        try:
            org = pb.get_org_id()
            out["org"] = org
            for c in pb.get_channels(org):
                out["channels"].append({"service": c["service"], "name": c.get("displayName") or c.get("name"),
                                        "id": c["id"], "paused": c.get("isQueuePaused")})
            out["ok"] = True
        except Exception as e:
            out["error"] = str(e)[:600]
    out["claude"] = claude_ping()
    with open(a.json, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
