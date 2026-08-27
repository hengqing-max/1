from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class Targets(BaseModel):
    cpa_usd: float = 20
    roas: float = 1.5
    min_conversions_for_scale: int = 5
    min_spend_for_decision_usd: float = 30
    learning_spend_usd: float = 40


class Fatigue(BaseModel):
    frequency: float = 4.0
    ctr_drop_ratio: float = 0.35


class Guardrails(BaseModel):
    max_scale_budget_pct: float = 0.20
    max_reduce_budget_pct: float = 0.30
    daily_account_spend_cap_usd: float = 500
    max_actions_per_run: int = 20
    create_campaigns_paused: bool = True


class Schedule(BaseModel):
    interval_minutes: int = 60


class Novelmuster(BaseModel):
    admin_base: str = "https://ddadmin.novelmuster.com"
    attribution_path: str = "/api/attribution"
    order_path: str = "/api/order"


class AutopilotConfig(BaseModel):
    mode: str = "shadow"
    targets: Targets = Field(default_factory=Targets)
    fatigue: Fatigue = Field(default_factory=Fatigue)
    guardrails: Guardrails = Field(default_factory=Guardrails)
    schedule: Schedule = Field(default_factory=Schedule)
    novelmuster: Novelmuster = Field(default_factory=Novelmuster)


def load_config(path: str | Path | None = None) -> AutopilotConfig:
    cfg_path = Path(path or Path(__file__).resolve().parents[1] / "config" / "autopilot.yaml")
    raw: dict[str, Any] = {}
    if cfg_path.exists():
        raw = yaml.safe_load(cfg_path.read_text()) or {}
    return AutopilotConfig.model_validate(raw)
