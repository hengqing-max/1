from ads_autopilot.collectors import SampleCollector
from ads_autopilot.config import AutopilotConfig
from ads_autopilot.engine import decide
from ads_autopilot.models import Action
from ads_autopilot.pipeline import run_once


def test_sample_actions():
    cfg = AutopilotConfig()
    by_id = {m.campaign_id: decide(m, cfg) for m in SampleCollector().collect()}
    assert by_id["fb_zero"].action == Action.PAUSE
    assert by_id["fb_winner"].action == Action.SCALE
    assert by_id["tt_learn"].action == Action.HOLD
    assert by_id["tt_fatigue"].action == Action.REFRESH
    assert by_id["fb_low_roas"].action == Action.REDUCE


def test_shadow_never_writes():
    result = run_once(dry_run=True)
    assert result["dry_run"] is True
    assert all(not d["applied"] for d in result["decisions"])
    assert {d["action"] for d in result["decisions"]} >= {"PAUSE", "SCALE", "HOLD", "REFRESH", "REDUCE"}
