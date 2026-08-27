from __future__ import annotations

import uuid
from typing import Any

from ads_autopilot.audit import JsonlAudit
from ads_autopilot.config import AutopilotConfig, load_config
from ads_autopilot.collectors import CompositeCollector, SampleCollector
from ads_autopilot.engine import cap_actions, decide
from ads_autopilot.executor import GatedExecutor
from ads_autopilot.models import AuditEvent, Decision, RunMode


def run_once(
    cfg: AutopilotConfig | None = None,
    *,
    dry_run: bool = True,
    collector=None,
) -> dict[str, Any]:
    cfg = cfg or load_config()
    run_id = uuid.uuid4().hex[:12]
    metrics = (collector or CompositeCollector([SampleCollector()])).collect()
    account_spend = sum(m.spend for m in metrics)
    decisions = [decide(m, cfg, account_spend=account_spend) for m in metrics]
    decisions = cap_actions(decisions, cfg)

    executor = GatedExecutor(cfg)
    audit = JsonlAudit()
    applied: list[Decision] = []
    for d in decisions:
        result = executor.apply(d, dry_run=dry_run)
        applied.append(result)
        audit.append(
            AuditEvent(
                run_id=run_id,
                mode=RunMode(cfg.mode),
                decision=result,
                dry_run=dry_run,
                applied=result.applied,
            )
        )

    return {
        "run_id": run_id,
        "mode": cfg.mode,
        "dry_run": dry_run,
        "account_spend": account_spend,
        "decisions": [d.model_dump(mode="json") for d in applied],
    }
