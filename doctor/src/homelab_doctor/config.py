"""Configuration: sensible defaults for this repo's stacks, overridable via TOML."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONTAINERS = [
    "jellyfin",
    "pihole",
    "gluetun",
    "qbittorrent",
    "prowlarr",
    "sonarr",
    "radarr",
    "bazarr",
]

# Unauthenticated health endpoints. Any HTTP response below 500 means "the app is up";
# a login redirect (302) or 401 still proves the web server answered.
DEFAULT_ENDPOINTS = {
    "jellyfin": "http://localhost:8096/health",
    "sonarr": "http://localhost:8989/ping",
    "radarr": "http://localhost:7878/ping",
    "prowlarr": "http://localhost:9696/ping",
    "bazarr": "http://localhost:6767/",
    "qbittorrent": "http://localhost:8090/",
    "pihole": "http://localhost:8081/admin/",
}


@dataclass
class Config:
    containers: list[str] = field(default_factory=lambda: list(DEFAULT_CONTAINERS))
    endpoints: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_ENDPOINTS))
    media_path: str = "/mnt/media"
    min_free_percent: float = 10.0
    vpn_container: str = "gluetun"
    ip_echo_url: str = "https://api.ipify.org"
    gpu_container: str | None = "jellyfin"
    tailscale: bool = True
    notify_url: str | None = None
    state_file: str = "~/.local/state/homelab-doctor/last.json"
    timeout_seconds: float = 10.0

    @property
    def state_path(self) -> Path:
        return Path(self.state_file).expanduser()


def load_config(path: str | Path | None) -> Config:
    """Load a TOML config. Missing keys fall back to defaults; unknown keys are rejected."""
    config = Config()
    if path is None:
        return config

    with open(path, "rb") as fh:
        data = tomllib.load(fh)

    known = set(Config.__dataclass_fields__)
    unknown = set(data) - known
    if unknown:
        raise ValueError(f"unknown config key(s): {', '.join(sorted(unknown))}")

    for key, value in data.items():
        setattr(config, key, value)

    # TOML has no null: an empty string disables the GPU check / notifications.
    if config.gpu_container == "":
        config.gpu_container = None
    if config.notify_url == "":
        config.notify_url = None
    return config
