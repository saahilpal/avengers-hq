"""Deterministic circuit breaker and single-use pause receipts."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class CircuitBreaker:
    """Deterministic loop & denial breaker (3 identical=nudge, 6=stop, 3 consec/20 total denials=halt)."""

    nudge_at: int = 3
    stop_at: int = 6
    consec_denial_halt: int = 3
    total_denial_halt: int = 20
    call_counts: dict[str, int] = field(default_factory=dict)
    consec_denials: int = 0
    total_denials: int = 0

    def record_call(self, tool: str, args: dict[str, Any]) -> str:
        fp = hashlib.sha256(
            f"{tool}:{json.dumps(args, sort_keys=True)}".encode()
        ).hexdigest()[:16]
        cnt = self.call_counts.get(fp, 0) + 1
        self.call_counts[fp] = cnt
        return (
            "STOP"
            if cnt >= self.stop_at
            else ("NUDGE" if cnt >= self.nudge_at else "OK")
        )

    def record_denial(self, allowed: bool) -> bool:
        if allowed:
            self.consec_denials = 0
            return False
        self.consec_denials += 1
        self.total_denials += 1
        return (
            self.consec_denials >= self.consec_denial_halt
            or self.total_denials >= self.total_denial_halt
        )


def _receipt_binding(tool: str, args: dict[str, Any]) -> str:
    return hashlib.sha256(
        f"{tool}:{json.dumps(args, sort_keys=True)}".encode()
    ).hexdigest()


def issue_pause_receipt(repo_root: Path, tool: str, args: dict[str, Any]) -> str:
    rid = f"rcpt-{uuid.uuid4().hex[:8]}"
    rdir = repo_root / ".workrig" / "receipts"
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / f"{rid}.json").write_text(
        json.dumps({"receipt_id": rid, "binding": _receipt_binding(tool, args)}),
        encoding="utf-8",
    )
    return rid


def consume_pause_receipt(
    repo_root: Path, receipt_id: str, tool: str, args: dict[str, Any]
) -> bool:
    p = repo_root / ".workrig" / "receipts" / f"{receipt_id}.json"
    if not p.is_file():
        return False
    ok = json.loads(p.read_text(encoding="utf-8")).get("binding") == _receipt_binding(
        tool, args
    )
    if ok:
        p.unlink(missing_ok=True)
    return ok
