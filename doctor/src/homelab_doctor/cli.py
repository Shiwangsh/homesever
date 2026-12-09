"""Command-line entry point.

Exit codes follow the Nagios plugin convention so the tool drops into any
monitoring system: 0 OK, 1 WARNING, 2 CRITICAL (failing), 3 UNKNOWN (bad config).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .checks import CHECKS, run_checks
from .config import load_config
from .models import CheckResult, Status, overall
from .notify import diff, load_state, notify, save_state
from .report import render_json, render_text
from .system import RealSystem, System

EXIT_CODES = {Status.OK: 0, Status.SKIP: 0, Status.WARN: 1, Status.FAIL: 2}
EXIT_UNKNOWN = 3
DEFAULT_CONFIG = Path("~/.config/homelab-doctor/config.toml").expanduser()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="homelab-doctor",
        description="Health checks for a self-hosted media server: containers, VPN leak test, "
        "GPU, media drive, web UIs and remote access.",
    )
    parser.add_argument("-c", "--config", help=f"TOML config file (default: {DEFAULT_CONFIG} if it exists)")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--notify", action="store_true", help="send a notification when results change")
    parser.add_argument("--only", nargs="+", metavar="CHECK", choices=list(CHECKS), help="run only these checks")
    parser.add_argument("--list", action="store_true", help="list available checks and exit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def resolve_config_path(arg: str | None) -> Path | None:
    if arg:
        return Path(arg)
    env = os.environ.get("HOMELAB_DOCTOR_CONFIG")
    if env:
        return Path(env)
    return DEFAULT_CONFIG if DEFAULT_CONFIG.exists() else None


def main(argv: list[str] | None = None, host: System | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.list:
        for name, check in CHECKS.items():
            print(f"{name:<14} {(check.__doc__ or '').strip().splitlines()[0]}")
        return 0

    try:
        cfg = load_config(resolve_config_path(args.config))
    except (OSError, ValueError) as exc:
        print(f"homelab-doctor: config error: {exc}", file=sys.stderr)
        return EXIT_UNKNOWN

    if args.notify and not cfg.notify_url:
        print("homelab-doctor: --notify needs notify_url in the config", file=sys.stderr)
        return EXIT_UNKNOWN

    host = host or RealSystem()
    results = run_checks(cfg, host, only=args.only)

    if args.json:
        print(render_json(results))
    else:
        print(render_text(results, color=sys.stdout.isatty() and "NO_COLOR" not in os.environ))

    if args.notify:
        previous = load_state(cfg.state_path)
        changes = diff(previous, results)
        if changes and not notify(host, cfg.notify_url, changes, cfg.timeout_seconds):
            print("homelab-doctor: notification failed to send", file=sys.stderr)
        # Partial runs (--only) must not overwrite state for checks they skipped.
        save_state(cfg.state_path, results if not args.only else _merge(previous, results))

    return EXIT_CODES[overall(results)]


def _merge(previous: dict[str, str], results: list[CheckResult]) -> list[CheckResult]:
    merged = {name: CheckResult(name, Status[status], "") for name, status in previous.items()}
    merged.update({r.name: r for r in results})
    return list(merged.values())


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
