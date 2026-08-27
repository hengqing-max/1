from __future__ import annotations

from ads_autopilot.config import load_config
from ads_autopilot.pipeline import run_once


def tick() -> dict:
    cfg = load_config()
    return run_once(cfg, dry_run=cfg.mode == "shadow")


if __name__ == "__main__":
    print(tick()["run_id"])
