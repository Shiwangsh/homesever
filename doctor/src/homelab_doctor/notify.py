"""Change-based alerting.

Running every 15 minutes and alerting on every failing run would spam the phone.
Instead the last run's statuses are saved, and a notification is sent only when
something *changes*: a check starts failing, gets worse, or recovers.

Notifications are a plain-text POST with ntfy-style headers, which works with
ntfy.sh / a self-hosted ntfy, and with most generic webhooks.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .models import CheckResult, Status
from .system import System

PROBLEM = {Status.WARN, Status.FAIL}


@dataclass
class Changes:
    problems: list[CheckResult] = field(default_factory=list)
    recovered: list[str] = field(default_factory=list)

    def __bool__(self) -> bool:
        return bool(self.problems or self.recovered)


def load_state(path: Path) -> dict[str, str]:
    try:
        data = json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_state(path: Path, results: list[CheckResult]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({r.name: r.status.name for r in results}, indent=2))
    tmp.replace(path)  # atomic: a crash mid-write never leaves a corrupt state file


def diff(previous: dict[str, str], results: list[CheckResult]) -> Changes:
    changes = Changes()
    for result in results:
        before = Status[previous[result.name]] if result.name in previous else None
        if result.status in PROBLEM and before != result.status:
            changes.problems.append(result)
        elif result.status == Status.OK and before in PROBLEM:
            changes.recovered.append(result.name)
    return changes


def format_message(changes: Changes) -> tuple[str, str, str]:
    """Return (title, body, priority)."""
    lines = [f"{r.status.symbol} {r.name}: {r.detail}" for r in changes.problems]
    lines += [f"✓ {name}: recovered" for name in changes.recovered]
    body = "\n".join(lines)

    if any(r.status == Status.FAIL for r in changes.problems):
        return "Home server: problem detected", body, "high"
    if changes.problems:
        return "Home server: warning", body, "default"
    return "Home server: recovered", body, "low"


def notify(host: System, url: str, changes: Changes, timeout: float = 10.0) -> bool:
    title, body, priority = format_message(changes)
    headers = {"Title": title, "Priority": priority, "Tags": "homelab", "Content-Type": "text/plain; charset=utf-8"}
    return host.http_post(url, body, headers, timeout)
