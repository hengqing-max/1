from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from ads_autopilot.audit import JsonlAudit
from ads_autopilot.pipeline import run_once

app = FastAPI(title="Ads Autopilot", version="0.1.0")


@app.post("/runs")
def create_run(apply: bool = False) -> dict:
    return run_once(dry_run=not apply)


@app.get("/audit")
def audit(n: int = 50) -> list[dict]:
    return JsonlAudit().tail(n)


@app.get("/", response_class=HTMLResponse)
def review() -> str:
    result = run_once(dry_run=True)
    rows = []
    for d in result["decisions"]:
        rows.append(
            f"<tr><td>{d['campaign_name']}</td><td><b>{d['action']}</b></td>"
            f"<td>{d['confidence']:.2f}</td><td>{d['reason']}</td>"
            f"<td>{', '.join(d['rule_chain'])}</td></tr>"
        )
    table = "\n".join(rows)
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>投放自动驾驶审核</title>
<style>
body {{ font-family: sans-serif; margin: 32px; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
th {{ background: #111; color: #fff; }}
</style></head>
<body>
<h1>AI + 自动化投放 · 本轮决策（shadow / dry-run）</h1>
<p>run {result['run_id']} · 账户消耗 {result['account_spend']} · 模式 {result['mode']}</p>
<table>
<thead><tr><th>计划</th><th>动作</th><th>置信度</th><th>原因</th><th>规则链</th></tr></thead>
<tbody>{table}</tbody>
</table>
<p>写入默认关闭。确认后用 <code>python -m ads_autopilot.cli run --apply</code> 且把 mode 改为 copilot/autonomous。</p>
</body></html>"""


def static_review_path() -> Path:
    return Path(__file__).resolve().parents[1] / "data" / "review.html"
