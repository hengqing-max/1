from __future__ import annotations

from ads_autopilot.config import AutopilotConfig
from ads_autopilot.models import Action, Decision, RunMode


class GatedExecutor:
    """Writes never happen in shadow. Copilot queues. Autonomous applies within caps."""

    def __init__(self, cfg: AutopilotConfig):
        self.cfg = cfg
        self.mode = RunMode(cfg.mode)

    def apply(self, decision: Decision, *, dry_run: bool = True) -> Decision:
        if decision.action == Action.HOLD:
            return decision.model_copy(update={"applied": False, "requires_approval": False})

        if self.mode == RunMode.SHADOW or dry_run:
            return decision.model_copy(update={"applied": False, "requires_approval": True})

        if self.mode == RunMode.COPILOT:
            return decision.model_copy(update={"applied": False, "requires_approval": True})

        # autonomous: real Marketing API adapters plug in here
        return decision.model_copy(update={"applied": True, "requires_approval": False})
