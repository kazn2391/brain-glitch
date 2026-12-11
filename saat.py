# Saat: her 10 dakikada bir (GitHub + cron-job.org) bakar; zamani gelen is varsa sadece onu baslatir.
import json
import os
from pathlib import Path

import bg_sched
import ig_sched

ROOT = Path(__file__).resolve().parent


def main():
    cfg = bg_sched.load_json(ROOT / "config.json", {})
    ig = ig_sched.ig_config(cfg)
    ig_due = [] if ig.get("paused") else [k for _, _, k in ig_sched.due_slots(ig, bg_sched.load_json(ROOT / "ig_state.json", {}))]
    bg_due = bg_sched.due(cfg, bg_sched.load_json(ROOT / "history.json", []), bg_sched.WF.read_text())
    print("Instagram:", ", ".join(ig_due) or "yok")
    print("Brain Glitch:", ", ".join(bg_due) or "yok")
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a") as f:
        f.write(f"ig={'true' if ig_due else 'false'}\nbg={'true' if bg_due else 'false'}\n")


if __name__ == "__main__":
    main()
