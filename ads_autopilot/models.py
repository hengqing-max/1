from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Platform(str, Enum):
    META = "meta"
    TIKTOK = "tiktok"


class TrafficLight(str, Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


class Action(str, Enum):
    SCALE = "SCALE"
    PAUSE = "PAUSE"
    HOLD = "HOLD"
    REDUCE = "REDUCE"
    REFRESH = "REFRESH"


class RunMode(str, Enum):
    SHADOW = "shadow"
    COPILOT = "copilot"
    AUTONOMOUS = "autonomous"


class AdMetrics(BaseModel):
    platform: Platform
    campaign_id: str
    campaign_name: str
    adset_id: str | None = None
    ad_id: str | None = None
    spend: float = 0
    impressions: int = 0
    clicks: int = 0
    conversions: int = 0
    revenue: float = 0
    frequency: float = 0
    ctr: float = 0
    prev_ctr: float | None = None
    daily_budget: float = 0
    days_running: int = 1
    status: str = "ACTIVE"

    @property
    def cpa(self) -> float | None:
        if self.conversions <= 0:
            return None
        return self.spend / self.conversions

    @property
    def roas(self) -> float | None:
        if self.spend <= 0:
            return None
        return self.revenue / self.spend

    @property
    def cvr(self) -> float | None:
        if self.clicks <= 0:
            return None
        return self.conversions / self.clicks


class Signal(BaseModel):
    name: str
    value: float | None
    light: TrafficLight
    note: str


class Decision(BaseModel):
    platform: Platform
    campaign_id: str
    campaign_name: str
    action: Action
    confidence: float = Field(ge=0, le=1)
    reason: str
    signals: list[Signal] = Field(default_factory=list)
    budget_delta_pct: float = 0
    rule_chain: list[str] = Field(default_factory=list)
    requires_approval: bool = True
    applied: bool = False
    extra: dict[str, Any] = Field(default_factory=dict)


class AuditEvent(BaseModel):
    run_id: str
    mode: RunMode
    decision: Decision
    dry_run: bool
    applied: bool
    error: str | None = None
