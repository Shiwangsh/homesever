"""Health checks. Each check takes (Config, System) and returns one or more results.

Every failure message says what is wrong *and* what to try next, so a
notification on your phone is enough to start fixing it.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from .config import Config
from .models import CheckResult, Status
from .system import System

Check = Callable[[Config, System], list[CheckResult]]


def check_containers(cfg: Config, host: System) -> list[CheckResult]:
    """Every expected container exists, is running, and is not unhealthy."""
    if not cfg.containers:
        return []
    res = host.run(["docker", "inspect", *cfg.containers], timeout=cfg.timeout_seconds)
    if res.returncode == 127:
        return [CheckResult("docker", Status.FAIL, "docker CLI not found")]

    # `docker inspect` prints the containers it found and exits 1 for any missing ones.
    try:
        found = {c["Name"].lstrip("/"): c for c in json.loads(res.stdout or "[]")}
    except json.JSONDecodeError:
        return [CheckResult("docker", Status.FAIL, f"unexpected docker output: {res.stderr.strip()[:120]}")]

    results = []
    for name in cfg.containers:
        label = f"container:{name}"
        info = found.get(name)
        if info is None:
            results.append(CheckResult(label, Status.FAIL, "not found — is its stack up? (make up)"))
            continue

        state = info.get("State", {})
        health = (state.get("Health") or {}).get("Status")
        if state.get("Restarting"):
            results.append(CheckResult(label, Status.FAIL, f"restart loop — check `docker logs {name}`"))
        elif not state.get("Running"):
            code = state.get("ExitCode", "?")
            results.append(CheckResult(label, Status.FAIL, f"{state.get('Status', 'stopped')} (exit {code})"))
        elif health == "unhealthy":
            results.append(CheckResult(label, Status.FAIL, f"unhealthy — check `docker logs {name}`"))
        elif health == "starting":
            results.append(CheckResult(label, Status.WARN, "running, health check still starting"))
        else:
            suffix = f", {health}" if health else ""
            results.append(CheckResult(label, Status.OK, f"running{suffix}"))
    return results


def check_vpn(cfg: Config, host: System) -> list[CheckResult]:
    """The VPN container reaches the internet, and NOT through the home IP (leak test)."""
    name = "vpn"
    vpn = host.run(
        ["docker", "exec", cfg.vpn_container, "wget", "-qO-", "-T", "8", cfg.ip_echo_url],
        timeout=cfg.timeout_seconds + 5,
    )
    vpn_ip = vpn.stdout.strip() if vpn.ok else ""
    if not vpn_ip:
        return [
            CheckResult(
                name,
                Status.FAIL,
                "tunnel has no internet; kill switch is holding downloads (no leak). "
                f"Check `docker logs {cfg.vpn_container}`; expired WireGuard key?",
            )
        ]

    home = host.http_get(cfg.ip_echo_url, timeout=cfg.timeout_seconds)
    home_ip = home.body.strip() if home and home.status == 200 else ""
    if not home_ip:
        return [CheckResult(name, Status.WARN, f"tunnel up via {vpn_ip}; could not fetch home IP to compare")]
    if home_ip == vpn_ip:
        return [CheckResult(name, Status.FAIL, "LEAK: VPN container exits through the home IP. Stop the stack now.")]
    # The home IP is deliberately never printed: output may end up in screenshots or notifications.
    return [CheckResult(name, Status.OK, f"exit IP {vpn_ip} (differs from home IP)")]


def check_port_forward(cfg: Config, host: System) -> list[CheckResult]:
    """Proton handed gluetun a forwarded port (without it, few peers can connect)."""
    res = host.run(
        ["docker", "exec", cfg.vpn_container, "cat", "/tmp/gluetun/forwarded_port"],
        timeout=cfg.timeout_seconds,
    )
    first_line = res.stdout.strip().splitlines()[0] if res.ok and res.stdout.strip() else ""
    if first_line.isdigit() and int(first_line) > 0:
        return [CheckResult("port-forward", Status.OK, f"port {first_line}")]
    return [
        CheckResult(
            "port-forward",
            Status.WARN,
            "no forwarded port; transfers will be slow. Is NAT-PMP on in the Proton WireGuard config?",
        )
    ]


def check_gpu(cfg: Config, host: System) -> list[CheckResult]:
    """The media server container can see the Nvidia GPU (hardware transcoding)."""
    if not cfg.gpu_container:
        return [CheckResult("gpu", Status.SKIP, "disabled in config")]
    res = host.run(
        ["docker", "exec", cfg.gpu_container, "nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
        timeout=cfg.timeout_seconds,
    )
    gpu = res.stdout.strip().splitlines()[0] if res.ok and res.stdout.strip() else ""
    if gpu:
        return [CheckResult("gpu", Status.OK, f"{gpu} visible in {cfg.gpu_container}")]
    return [
        CheckResult(
            "gpu",
            Status.FAIL,
            f"GPU not visible in {cfg.gpu_container}; run `nvidia-smi` on the host. "
            "After a kernel update: sudo ubuntu-drivers install && reboot",
        )
    ]


def check_media(cfg: Config, host: System) -> list[CheckResult]:
    """The media drive is a real mount (not an empty folder) and has free space."""
    path = cfg.media_path
    if not host.is_mount(path):
        return [CheckResult("media", Status.FAIL, f"{path} is not mounted; check /etc/fstab, then `sudo mount -a`")]
    usage = host.disk_usage(path)
    free_pct = 100.0 * usage.free / usage.total if usage.total else 0.0
    detail = f"{usage.free / 1e9:.0f} GB free ({free_pct:.0f}%)"
    if free_pct < cfg.min_free_percent:
        return [CheckResult("media", Status.WARN, f"{detail}, below {cfg.min_free_percent:.0f}%")]
    return [CheckResult("media", Status.OK, detail)]


def check_endpoints(cfg: Config, host: System) -> list[CheckResult]:
    """Each web UI answers HTTP. Catches apps that run but are wedged."""
    results = []
    for name, url in cfg.endpoints.items():
        label = f"http:{name}"
        resp = host.http_get(url, timeout=cfg.timeout_seconds)
        if resp is None:
            results.append(CheckResult(label, Status.FAIL, f"no response from {url}"))
        elif resp.status >= 500:
            results.append(CheckResult(label, Status.FAIL, f"HTTP {resp.status} from {url}"))
        else:
            results.append(CheckResult(label, Status.OK, f"HTTP {resp.status}"))
    return results


def check_tailscale(cfg: Config, host: System) -> list[CheckResult]:
    """Remote access is up: this machine is logged in and online on the tailnet."""
    if not cfg.tailscale:
        return [CheckResult("tailscale", Status.SKIP, "disabled in config")]
    res = host.run(["tailscale", "status", "--json"], timeout=cfg.timeout_seconds)
    if res.returncode == 127:
        return [CheckResult("tailscale", Status.WARN, "not installed; see docs/09-remote-access.md")]
    try:
        status = json.loads(res.stdout)
    except json.JSONDecodeError:
        return [CheckResult("tailscale", Status.FAIL, f"could not read status: {res.stderr.strip()[:120]}")]

    state = status.get("BackendState", "unknown")
    if state != "Running":
        return [CheckResult("tailscale", Status.FAIL, f"state {state}; run `sudo tailscale up`")]
    dns_name = (status.get("Self") or {}).get("DNSName", "").rstrip(".")
    return [CheckResult("tailscale", Status.OK, f"online as {dns_name}" if dns_name else "online")]


CHECKS: dict[str, Check] = {
    "containers": check_containers,
    "vpn": check_vpn,
    "port-forward": check_port_forward,
    "gpu": check_gpu,
    "media": check_media,
    "endpoints": check_endpoints,
    "tailscale": check_tailscale,
}


def run_checks(cfg: Config, host: System, only: list[str] | None = None) -> list[CheckResult]:
    """Run checks concurrently (most time is spent waiting on I/O), keeping a stable order."""
    names = only or list(CHECKS)
    unknown = [n for n in names if n not in CHECKS]
    if unknown:
        raise ValueError(f"unknown check(s): {', '.join(unknown)}. Choose from: {', '.join(CHECKS)}")

    def safe(name: str) -> list[CheckResult]:
        try:
            return CHECKS[name](cfg, host)
        except Exception as exc:  # a buggy check must never hide the others
            return [CheckResult(name, Status.FAIL, f"check crashed: {exc!r}")]

    with ThreadPoolExecutor(max_workers=len(names)) as pool:
        batches = list(pool.map(safe, names))
    return [result for batch in batches for result in batch]
