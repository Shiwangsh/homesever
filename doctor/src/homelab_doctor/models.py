"""Core result types shared by every check."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import IntEnum


class Status(IntEnum):
    """Ordered by severity so the worst result is simply ``max()``."""

    OK = 0
    SKIP = 1
    WARN = 2
    FAIL = 3

    @property
    def symbol(self) -> str:
        return {Status.OK: "✓", Status.SKIP: "–", Status.WARN: "!", Status.FAIL: "✗"}[self]


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: Status
    detail: str

    def to_dict(self) -> dict[str, str]:
        data = asdict(self)
        data["status"] = self.status.name
        return data


def overall(results: list[CheckResult]) -> Status:
    """Worst status across all results; SKIP alone counts as OK."""
    worst = max((r.status for r in results), default=Status.OK)
    return Status.OK if worst == Status.SKIP else worst
