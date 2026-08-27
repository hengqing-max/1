from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from ads_autopilot.models import AuditEvent


class JsonlAudit:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path or Path(__file__).resolve().parents[1] / "data" / "audit.jsonl")
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, event: AuditEvent) -> None:
        row = event.model_dump(mode="json")
        row["ts"] = datetime.now(timezone.utc).isoformat()
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def tail(self, n: int = 50) -> list[dict]:
        if not self.path.exists():
            return []
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return [json.loads(x) for x in lines[-n:]]
