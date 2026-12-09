# Build guide

A step-by-step guide to build this server from a blank laptop. Each page ends with a check, so you know a step works before moving on.

| # | Page | Result |
|---|---|---|
| — | [Architecture](architecture.md) | How the pieces fit, and why they are built this way |
| 1 | [Base system](01-base-system.md) | Kubuntu, Nvidia driver, Docker, GPU in containers |
| 2 | [Media drive](02-media-drive.md) | The data drive mounts at `/mnt/media` on every boot |
| 3 | [Jellyfin](03-jellyfin.md) | Media server with hardware transcoding, playing on the TV |
| 4 | [Pi-hole](04-pihole.md) | DNS ad blocking for the TV |
| 5 | [VPN](05-vpn.md) | Proton VPN WireGuard key with port forwarding |
| 6 | [Automation stack](06-arr-stack.md) | VPN tunnel, download client and library managers running |
| 7 | [Configure the apps](07-configure-apps.md) | Apps connected to each other; a title added goes all the way to the TV |
| 8 | [Bazarr](08-bazarr.md) | Subtitles fetched automatically |
| 9 | [Remote access](09-remote-access.md) | Jellyfin and the dashboards reachable from anywhere, privately |
| 10 | [Operations](10-operations.md) | Daily commands, updates, backups, health checks, recovery |
| 11 | [Troubleshooting](11-troubleshooting.md) | Every problem hit during the build, and the fix |
| 12 | [Migration](12-migration.md) | Move the server to another PC, a Raspberry Pi or a NAS |

Conventions:
- The repo is cloned to `~/homeserver`. Every stack lives in `~/homeserver/stacks/<name>`.
- `<laptop-LAN-IP>` is the server's address on the home network (`hostname -I`).
- Secrets go in each stack's `.env`, which is git-ignored. Only `.env.example` templates are committed.

> **Use it legally.** This stack organizes, transcodes and streams a media library. Only use it with content you have the right to download and keep: your own recordings and digitized discs, public-domain films, Creative Commons releases, Linux ISOs. The repo includes no indexers, trackers or content sources, and recommends none.
