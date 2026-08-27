from __future__ import annotations

from ads_autopilot.config import AutopilotConfig
from ads_autopilot.models import Action, AdMetrics, Decision, Signal, TrafficLight


def _light(ok: bool, warn: bool) -> TrafficLight:
    if not ok:
        return TrafficLight.RED
    if warn:
        return TrafficLight.YELLOW
    return TrafficLight.GREEN


def score_signals(m: AdMetrics, cfg: AutopilotConfig) -> list[Signal]:
    t = cfg.targets
    f = cfg.fatigue
    cpa = m.cpa
    roas = m.roas
    ctr_drop = None
    if m.prev_ctr and m.prev_ctr > 0:
        ctr_drop = (m.prev_ctr - m.ctr) / m.prev_ctr

    return [
        Signal(
            name="spend",
            value=m.spend,
            light=_light(m.spend < cfg.guardrails.daily_account_spend_cap_usd, m.spend >= t.learning_spend_usd),
            note="消耗",
        ),
        Signal(
            name="conversions",
            value=float(m.conversions),
            light=_light(m.conversions > 0 or m.spend < t.min_spend_for_decision_usd, m.conversions < t.min_conversions_for_scale),
            note="转化",
        ),
        Signal(
            name="cpa",
            value=cpa,
            light=_light(cpa is None or cpa <= t.cpa_usd * 3, cpa is not None and cpa > t.cpa_usd),
            note="获客成本",
        ),
        Signal(
            name="roas",
            value=roas,
            light=_light(roas is None or roas >= t.roas * 0.5, roas is not None and roas < t.roas),
            note="回报",
        ),
        Signal(
            name="ctr",
            value=m.ctr,
            light=_light(ctr_drop is None or ctr_drop < f.ctr_drop_ratio, bool(ctr_drop and ctr_drop >= f.ctr_drop_ratio * 0.6)),
            note="点击率",
        ),
        Signal(
            name="frequency",
            value=m.frequency,
            light=_light(m.frequency < f.frequency, m.frequency >= f.frequency * 0.75),
            note="频次",
        ),
        Signal(
            name="cvr",
            value=m.cvr,
            light=TrafficLight.YELLOW if m.cvr is None else _light(m.cvr >= 0.01, m.cvr < 0.02),
            note="点击转化率",
        ),
        Signal(
            name="headroom",
            value=(m.spend / m.daily_budget) if m.daily_budget else None,
            light=TrafficLight.YELLOW if not m.daily_budget else _light(m.spend < m.daily_budget * 1.2, m.spend >= m.daily_budget * 0.9),
            note="预算使用",
        ),
    ]


def decide(m: AdMetrics, cfg: AutopilotConfig, *, account_spend: float = 0) -> Decision:
    """Rules first, model later. Thin sample stays HOLD."""
    t = cfg.targets
    g = cfg.guardrails
    f = cfg.fatigue
    signals = score_signals(m, cfg)
    chain: list[str] = []

    if account_spend >= g.daily_account_spend_cap_usd and m.status == "ACTIVE":
        chain.append("account_spend_cap")
        return _out(m, Action.PAUSE, 0.95, "账户日消耗触顶，熔断暂停", signals, chain, 0)

    if m.spend < t.min_spend_for_decision_usd:
        chain.append("thin_sample")
        return _out(m, Action.HOLD, 0.35, "样本不足，继续观察，不改预算", signals, chain, 0)

    if m.spend >= t.min_spend_for_decision_usd * 2 and m.conversions == 0:
        chain.append("zero_conversion")
        return _out(m, Action.PAUSE, 0.9, "消耗已过学习门槛仍 0 转化，关停止损", signals, chain, 0)

    cpa = m.cpa
    if cpa is not None and cpa > t.cpa_usd * 3:
        chain.append("cpa_3x")
        return _out(m, Action.PAUSE, 0.88, f"CPA {cpa:.2f} 超过目标 3 倍，关停", signals, chain, 0)

    ctr_drop = 0.0
    if m.prev_ctr and m.prev_ctr > 0:
        ctr_drop = (m.prev_ctr - m.ctr) / m.prev_ctr
    if m.frequency >= f.frequency and ctr_drop >= f.ctr_drop_ratio:
        chain.append("creative_fatigue")
        return _out(m, Action.REFRESH, 0.8, "频次高且 CTR 下滑，换素材不关计划", signals, chain, 0)

    roas = m.roas
    if roas is not None and roas < t.roas * 0.5 and m.conversions >= 1:
        chain.append("roas_half")
        return _out(
            m,
            Action.REDUCE,
            0.75,
            f"ROAS {roas:.2f} 低于目标一半，降预算 {g.max_reduce_budget_pct:.0%}",
            signals,
            chain,
            -g.max_reduce_budget_pct,
        )

    if (
        roas is not None
        and roas >= t.roas
        and m.conversions >= t.min_conversions_for_scale
        and m.days_running >= 3
        and m.frequency < f.frequency
    ):
        chain.append("winner_scale")
        return _out(
            m,
            Action.SCALE,
            0.85,
            f"ROAS {roas:.2f} 达标且转化充足，加预算 {g.max_scale_budget_pct:.0%}",
            signals,
            chain,
            g.max_scale_budget_pct,
        )

    if cpa is not None and cpa > t.cpa_usd:
        chain.append("cpa_over_target")
        return _out(m, Action.REDUCE, 0.6, "CPA 偏高但未到关停线，小幅降预算", signals, chain, -min(0.15, g.max_reduce_budget_pct))

    chain.append("default_hold")
    return _out(m, Action.HOLD, 0.55, "指标未触发关停或扩量，维持观察", signals, chain, 0)


def _out(
    m: AdMetrics,
    action: Action,
    confidence: float,
    reason: str,
    signals: list[Signal],
    chain: list[str],
    budget_delta_pct: float,
) -> Decision:
    return Decision(
        platform=m.platform,
        campaign_id=m.campaign_id,
        campaign_name=m.campaign_name,
        action=action,
        confidence=confidence,
        reason=reason,
        signals=signals,
        budget_delta_pct=budget_delta_pct,
        rule_chain=chain,
        requires_approval=action != Action.HOLD,
    )


def cap_actions(decisions: list[Decision], cfg: AutopilotConfig) -> list[Decision]:
    mutating = [d for d in decisions if d.action != Action.HOLD]
    mutating.sort(key=lambda d: d.confidence, reverse=True)
    kept_ids = {id(d) for d in mutating[: cfg.guardrails.max_actions_per_run]}
    out: list[Decision] = []
    for d in decisions:
        if d.action == Action.HOLD or id(d) in kept_ids:
            out.append(d)
            continue
        skipped = d.model_copy(
            update={
                "action": Action.HOLD,
                "reason": f"超过单轮动作上限 {cfg.guardrails.max_actions_per_run}，本轮跳过",
                "budget_delta_pct": 0,
                "rule_chain": [*d.rule_chain, "max_actions_cap"],
                "requires_approval": False,
                "confidence": min(d.confidence, 0.4),
            }
        )
        out.append(skipped)
    return out
