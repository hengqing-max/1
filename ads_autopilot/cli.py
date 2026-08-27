from __future__ import annotations

import argparse
import json

from ads_autopilot.config import load_config
from ads_autopilot.pipeline import run_once


def main() -> None:
    parser = argparse.ArgumentParser(description="AI + automated ad placement")
    parser.add_argument("command", choices=["run", "show-config"])
    parser.add_argument("--config", default=None)
    parser.add_argument("--apply", action="store_true", help="leave shadow/dry-run off (still gated by mode)")
    args = parser.parse_args()
    cfg = load_config(args.config)

    if args.command == "show-config":
        print(json.dumps(cfg.model_dump(), ensure_ascii=False, indent=2))
        return

    result = run_once(cfg, dry_run=not args.apply)
    print(json.dumps(_brief(result), ensure_ascii=False, indent=2))


def _brief(result: dict) -> dict:
    rows = []
    for d in result["decisions"]:
        rows.append(
            {
                "campaign": d["campaign_name"],
                "action": d["action"],
                "confidence": d["confidence"],
                "reason": d["reason"],
                "rules": d["rule_chain"],
                "budget_delta_pct": d["budget_delta_pct"],
                "applied": d["applied"],
                "needs_approval": d["requires_approval"],
            }
        )
    return {
        "run_id": result["run_id"],
        "mode": result["mode"],
        "dry_run": result["dry_run"],
        "account_spend": result["account_spend"],
        "decisions": rows,
    }


if __name__ == "__main__":
    main()
