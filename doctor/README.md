# homelab-doctor

A small, dependency-free health checker for this home server. It answers one question, *"is everything actually working?"*, and pings your phone when the answer changes.

```text
$ homelab-doctor
✓ container:jellyfin     running
✓ container:gluetun      running, healthy
✓ container:qbittorrent  running
...
✓ vpn                    exit IP 198.51.100.7 (differs from home IP)
✓ port-forward           port 51820
✓ gpu                    NVIDIA GeForce RTX 3060 Laptop GPU visible in jellyfin
✓ media                  412 GB free (44%)
✓ http:jellyfin          HTTP 200
✓ tailscale              online as predator.tail1234.ts.net

OK: 20 ok, 0 warning, 0 failing
```

## What it checks

| Check | Catches |
|---|---|
| `containers` | A container that is missing, exited, in a restart loop, or reporting `unhealthy` |
| `vpn` | **Leak test**: the download client's traffic leaving through the home IP. Also tells "tunnel down (safe)" apart from "leaking (unsafe)" |
| `port-forward` | No forwarded port from the VPN (transfers silently become slow) |
| `gpu` | Jellyfin losing the Nvidia GPU, e.g. after a kernel update unloads the driver |
| `media` | The media drive not mounted (apps would write to an empty folder on the system disk), or low free space |
| `endpoints` | A web UI that runs but no longer answers HTTP |
| `tailscale` | Remote access down: logged out or offline |

Every failure message includes the next step to try, for example `run nvidia-smi on the host; after a kernel update: sudo ubuntu-drivers install && reboot`.

## Design

- **Standard library only.** Runs on any machine with Python 3.11+. Nothing to install into a server you want to keep clean.
- **Testable by construction.** Checks never call Docker or the network directly. They talk to a small `System` protocol (`run`, `http_get`, `is_mount`, ...). Tests swap in an in-memory fake, so the whole suite runs in well under a second with no Docker.
- **Concurrent.** Checks run in a thread pool (they are I/O-bound) and results keep a stable order.
- **Alerts on change, not on state.** The last run is saved to a state file, and a notification goes out only when a check starts failing, gets worse, or recovers. A broken GPU at 3 a.m. sends one alert, not one every 15 minutes. State is written atomically.
- **Privacy-aware output.** The VPN check compares IPs but never prints the home IP, because output ends up in notifications and screenshots.
- **Monitoring-friendly.** `--json` output, plus exit codes that follow the Nagios convention (0 OK, 1 warning, 2 critical, 3 unknown).
- **Fault isolation.** A check that crashes is reported as failing; it can't hide the others.

## Install and run

```bash
pipx install ./doctor          # or: pip install --user ./doctor
homelab-doctor                 # run all checks
homelab-doctor --only vpn gpu  # run a subset
homelab-doctor --json          # machine-readable
homelab-doctor --list          # describe every check
```

## Phone alerts every 15 minutes

1. Install the [ntfy](https://ntfy.sh) app on your phone and subscribe to a long random topic name.
2. `mkdir -p ~/.config/homelab-doctor && cp doctor/config.example.toml ~/.config/homelab-doctor/config.toml`, then set `notify_url`.
3. Install the systemd timer:

```bash
mkdir -p ~/.config/systemd/user
cp doctor/systemd/homelab-doctor.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now homelab-doctor.timer
sudo loginctl enable-linger "$USER"     # keep user timers running without a desktop login
systemctl --user list-timers            # confirm it's scheduled
```

## Development

```bash
cd doctor
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
pytest
ruff check . && ruff format --check .
```
