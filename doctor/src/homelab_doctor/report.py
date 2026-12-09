"""Human (table) and machine (JSON) output."""

from __future__ import annotations

import json

from .models import CheckResult, Status, overall

_COLORS = {Status.OK: "32", Status.SKIP: "90", Status.WARN: "33", Status.FAIL: "31"}


def _paint(text: str, status: Status, color: bool) -> str:
    return f"\033[{_COLORS[status]}m{text}\033[0m" if color else text


def render_text(results: list[CheckResult], color: bool = False) -> str:
    width = max((len(r.name) for r in results), default=0)
    lines = [f"{_paint(r.status.symbol, r.status, color)} {r.name.ljust(width)}  {r.detail}" for r in results]
    status = overall(results)
    counts = {s: sum(r.status == s for r in results) for s in Status}
    summary = f"{counts[Status.OK]} ok, {counts[Status.WARN]} warning, {counts[Status.FAIL]} failing"
    lines += ["", _paint(f"{status.name}: {summary}", status, color)]
    return "\n".join(lines)


def render_json(results: list[CheckResult]) -> str:
    return json.dumps(
        {"status": overall(results).name, "checks": [r.to_dict() for r in results]},
        indent=2,
        ensure_ascii=False,
    )
