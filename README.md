# homeserver

[![CI](https://github.com/Shiwangsh/homeserver/actions/workflows/ci.yml/badge.svg)](https://github.com/Shiwangsh/homeserver/actions/workflows/ci.yml)
![Docker Compose](https://img.shields.io/badge/Docker%20Compose-3%20stacks-2496ED?logo=docker&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green)

A self-hosted media server on an old gaming laptop, built as code. It streams a personal library to the TV with GPU transcoding, organizes and subtitles new titles automatically, blocks ads on the TV, and is reachable from anywhere without opening a single router port. A small health checker I wrote watches all of it and alerts my phone when something breaks.

Everything is reproducible: clone, run `make setup`, fill in two `.env` files, run `make up`.

<!-- Screenshots to add to docs/images/ and link here:
     jellyfin-tv.jpg (library on the TV), radarr.png (library view),
     doctor.png (homelab-doctor output), tailscale-phone.jpg (streaming over mobile data) -->

## What it does

- **Streams** a movie and TV library to an Android TV and any device with **Jellyfin**, using the laptop's **Nvidia GPU (NVENC)** for transcoding.
- **Organizes the library automatically**: **Sonarr** and **Radarr** track titles, rename files and file them into the library; **Bazarr** fetches subtitles in my languages.
- **Routes only the download client through a VPN** (WireGuard via **gluetun**) with a structural kill switch and automatic port forwarding. Streaming and everything else use the normal connection.
- **Blocks ads on the TV** with **Pi-hole**, without risking the whole home network's DNS.
- **Works from anywhere** over **Tailscale**: a private WireGuard mesh, no ports exposed, no domain or certificates to manage.
- **Monitors itself** with [`homelab-doctor`](doctor/), a dependency-free Python CLI that checks every layer (including a **VPN leak test**) and sends a phone notification when the result changes.

## Architecture

```mermaid
flowchart LR
    TV[Android TV] --> Jellyfin
    TV -. DNS .-> Pihole[Pi-hole]
    Phone[Phone, anywhere] -- Tailscale --> Jellyfin
    Phone -- Tailscale --> Arr
    subgraph Arr[Library automation]
        Prowlarr --> Sonarr & Radarr
        Bazarr
    end
    Arr --> QB
    subgraph VPN[gluetun namespace]
        QB[qBittorrent] --> WG[WireGuard]
    end
    WG --> Proton((Proton VPN))
    QB --> Drive[(/mnt/media)]
    Arr -- hardlink --> Drive
    Jellyfin --> Drive
```

The full diagram and the reasoning behind each decision are in **[docs/architecture.md](docs/architecture.md)**.

## Engineering highlights

| Decision | Why |
|---|---|
| Download client shares gluetun's network namespace | If the VPN drops, the client has *no* network at all, so it can't leak. A kill switch by construction, not by firewall rule |
| One mount path (`/data`) in every container that touches files | Imports are **hardlinks**: instant, zero extra disk. Mismatched paths silently turn every import into a full copy |
| Three independent Compose stacks | Breaking or restarting the download side never interrupts playback or the TV's DNS |
| Containers address each other by name | No hard-coded IPs; nothing breaks when the host's IP changes |
| Drive mounted by UUID in fstab | Desktop automounts only exist after a login, and their paths drift |
| Secrets only in git-ignored `.env`, templates in `.env.example` | CI runs a secret scanner as a second line of defense |
| Alerts on *change*, not on state | A failure at 3 a.m. sends one notification, not one every 15 minutes |

## homelab-doctor

```text
$ make check
✓ container:jellyfin     running
✓ container:gluetun      running, healthy
✓ vpn                    exit IP 198.51.100.7 (differs from home IP)
✓ port-forward           port 51820
✓ gpu                    NVIDIA GeForce RTX 3060 Laptop GPU visible in jellyfin
✓ media                  412 GB free (44%)
✓ http:sonarr            HTTP 200
✓ tailscale              online as predator.tail1234.ts.net

OK: 20 ok, 0 warning, 0 failing
```

Standard library only, tested against an injected fake system (no Docker needed in CI), concurrent checks, JSON output, Nagios-style exit codes, and atomic state for change-based alerts. Every check exists because of a real failure during the build: the GPU disappearing after a kernel update, the drive not mounting, the VPN key expiring. More in [doctor/README.md](doctor/README.md).

## Repository layout

```text
homeserver/
├── stacks/
│   ├── jellyfin/      docker-compose.yml, .env.example
│   ├── pihole/        docker-compose.yml, .env.example
│   └── arr-stack/     docker-compose.yml, .env.example   (gluetun, qBittorrent, Prowlarr, Sonarr, Radarr, Bazarr)
├── doctor/            homelab-doctor: Python package, tests, systemd timer
├── scripts/
│   ├── setup.sh       idempotent preflight + first-time setup
│   └── backup.sh      consistent config snapshots with rotation
├── docs/              step-by-step build guide (12 pages)
├── Makefile           make up / down / update / check / backup / validate
└── .github/workflows/ CI: tests on 3 Python versions, ruff, compose validation, ShellCheck, gitleaks
```

## Quick start

Prerequisites: a Linux machine with Docker; an Nvidia GPU is optional ([what to change without one](docs/12-migration.md#what-changes-per-target)).

```bash
git clone https://github.com/Shiwangsh/homeserver.git ~/homeserver
cd ~/homeserver
make setup                       # checks the host, creates folders and .env files
nano stacks/arr-stack/.env       # VPN key, user IDs
nano stacks/pihole/.env          # admin password
make up
make check
```

Then follow the **[build guide](docs/README.md)** to connect the apps. It starts from a blank laptop and ends with remote access.

## Lessons learned

- **`localhost` inside a container is the container.** The most common mistake when wiring services together.
- **Paths are architecture.** Getting the volume layout right up front is the difference between instant hardlinks and doubled disk usage.
- **Kernel updates can silently remove the GPU from containers.** Monitor it rather than discovering it mid-movie.
- **Pin what's moving.** gluetun's `:latest` tracks a major-version development branch, so it's pinned to `v3`.
- **Desktop conveniences aren't server infrastructure.** Automounts, lid-close sleep and a desktop VPN app all broke the server in different ways.

## Legal use

This project automates organizing, transcoding and streaming a media library. Use it only with content you have the right to download and keep: your own recordings and digitized discs, public-domain films, Creative Commons releases, Linux distributions. **No indexers, trackers or content sources are included or recommended.** The VPN is there for privacy, keeping the home IP out of public peer-to-peer swarms, not to evade anything.

## Roadmap

- [x] Jellyfin with NVENC transcoding
- [x] Pi-hole for the TV
- [x] VPN-isolated download client with port forwarding
- [x] Sonarr / Radarr / Prowlarr with hardlinks
- [x] Health checks with phone alerts
- [ ] Bazarr subtitles (configured in the repo; first run pending)
- [ ] Remote access over Tailscale (documented; first run pending)
- [ ] Off-machine backups

## License

[MIT](LICENSE)
