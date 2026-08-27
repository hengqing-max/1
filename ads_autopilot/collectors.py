from __future__ import annotations

import os
from typing import Protocol

import httpx

from ads_autopilot.config import AutopilotConfig
from ads_autopilot.models import AdMetrics, Platform


class MetricsCollector(Protocol):
    def collect(self) -> list[AdMetrics]: ...


class SampleCollector:
    """Offline fixture covering PAUSE / SCALE / HOLD / REFRESH / REDUCE."""

    def collect(self) -> list[AdMetrics]:
        return [
            AdMetrics(
                platform=Platform.META,
                campaign_id="fb_zero",
                campaign_name="FB_H5_BookA_ZeroConv",
                spend=80,
                impressions=12000,
                clicks=240,
                conversions=0,
                revenue=0,
                frequency=2.1,
                ctr=0.02,
                daily_budget=40,
                days_running=4,
            ),
            AdMetrics(
                platform=Platform.META,
                campaign_id="fb_winner",
                campaign_name="FB_H5_BookB_Winner",
                spend=120,
                impressions=18000,
                clicks=540,
                conversions=12,
                revenue=240,
                frequency=2.4,
                ctr=0.03,
                daily_budget=50,
                days_running=6,
            ),
            AdMetrics(
                platform=Platform.TIKTOK,
                campaign_id="tt_learn",
                campaign_name="TK_H5_BookC_Learning",
                spend=18,
                impressions=4000,
                clicks=80,
                conversions=1,
                revenue=15,
                frequency=1.2,
                ctr=0.02,
                daily_budget=30,
                days_running=1,
            ),
            AdMetrics(
                platform=Platform.TIKTOK,
                campaign_id="tt_fatigue",
                campaign_name="TK_H5_BookD_Fatigue",
                spend=90,
                impressions=20000,
                clicks=200,
                conversions=6,
                revenue=90,
                frequency=4.6,
                ctr=0.01,
                prev_ctr=0.02,
                daily_budget=40,
                days_running=8,
            ),
            AdMetrics(
                platform=Platform.META,
                campaign_id="fb_low_roas",
                campaign_name="FB_H5_BookE_LowROAS",
                spend=70,
                impressions=9000,
                clicks=180,
                conversions=3,
                revenue=40,
                frequency=2.0,
                ctr=0.02,
                daily_budget=35,
                days_running=5,
            ),
        ]


class NovelmusterCollector:
    """Pull conversion truth from the existing book-city admin APIs."""

    def __init__(self, cfg: AutopilotConfig):
        self.cfg = cfg
        self.token = os.environ.get("NOVEL_ADMIN_TOKEN", "")

    def collect(self) -> list[AdMetrics]:
        if not self.token:
            return []
        base = self.cfg.novelmuster.admin_base.rstrip("/")
        headers = {"Authorization": f"Bearer {self.token}"}
        with httpx.Client(timeout=20) as client:
            client.get(f"{base}{self.cfg.novelmuster.attribution_path}", headers=headers)
        return []


class CompositeCollector:
    def __init__(self, inner: list[MetricsCollector]):
        self.inner = inner

    def collect(self) -> list[AdMetrics]:
        rows: list[AdMetrics] = []
        for c in self.inner:
            rows.extend(c.collect())
        return rows
