from __future__ import annotations

import json
from dataclasses import dataclass, field

import pytest

from homelab_doctor.config import Config
from homelab_doctor.system import CommandResult, DiskUsage, HttpResponse

HOME_IP = "203.0.113.10"  # documentation-range addresses (RFC 5737)
VPN_IP = "198.51.100.7"


def container(name: str, running: bool = True, health: str | None = None, restarting: bool = False) -> dict:
    state = {"Running": running, "Restarting": restarting, "Status": "running" if running else "exited", "ExitCode": 0}
    if health:
        state["Health"] = {"Status": health}
    return {"Name": f"/{name}", "State": state}


@dataclass
class FakeSystem:
    """In-memory stand-in for Docker, the network and the disk."""

    containers: list[dict] = field(default_factory=list)
    commands: dict[tuple[str, ...], CommandResult] = field(default_factory=dict)
    http: dict[str, HttpResponse | None] = field(default_factory=dict)
    mounted: bool = True
    disk: DiskUsage = field(default_factory=lambda: DiskUsage(total=1000 * 10**9, free=400 * 10**9))
    posts: list[tuple[str, str, dict]] = field(default_factory=list)
    post_ok: bool = True

    def run(self, args: list[str], timeout: float) -> CommandResult:
        if args[:2] == ["docker", "inspect"]:
            wanted = set(args[2:])
            found = [c for c in self.containers if c["Name"].lstrip("/") in wanted]
            return CommandResult(0 if len(found) == len(wanted) else 1, json.dumps(found))
        for prefix, result in self.commands.items():
            if tuple(args[: len(prefix)]) == prefix:
                return result
        return CommandResult(127, "", f"{args[0]}: command not found")

    def http_get(self, url: str, timeout: float) -> HttpResponse | None:
        return self.http.get(url)

    def http_post(self, url: str, body: str, headers: dict[str, str], timeout: float) -> bool:
        self.posts.append((url, body, headers))
        return self.post_ok

    def is_mount(self, path: str) -> bool:
        return self.mounted

    def disk_usage(self, path: str) -> DiskUsage:
        return self.disk


@pytest.fixture
def cfg(tmp_path) -> Config:
    return Config(state_file=str(tmp_path / "state.json"), notify_url="https://ntfy.example/test")


@pytest.fixture
def healthy(cfg: Config) -> FakeSystem:
    """A fully working server."""
    return FakeSystem(
        containers=[container(n, health="healthy" if n == "gluetun" else None) for n in cfg.containers],
        commands={
            ("docker", "exec", "gluetun", "wget"): CommandResult(0, VPN_IP + "\n"),
            ("docker", "exec", "gluetun", "cat"): CommandResult(0, "51820\n"),
            ("docker", "exec", "jellyfin", "nvidia-smi"): CommandResult(0, "NVIDIA GeForce RTX 3060 Laptop GPU\n"),
            ("tailscale", "status", "--json"): CommandResult(
                0, json.dumps({"BackendState": "Running", "Self": {"DNSName": "predator.tail1234.ts.net."}})
            ),
        },
        http={
            cfg.ip_echo_url: HttpResponse(200, HOME_IP),
            **{u: HttpResponse(200, "") for u in cfg.endpoints.values()},
        },
    )
