# 6. The automation stack

**Goal:** six containers running: the VPN tunnel, the download client inside it, and the library managers.

Compose file: [`stacks/arr-stack/docker-compose.yml`](../stacks/arr-stack/docker-compose.yml)

| App | Job | Web UI |
|---|---|---|
| gluetun | WireGuard tunnel, kill switch, port forwarding | — |
| qBittorrent | Download client, lives *inside* gluetun's network | http://localhost:8090 |
| Prowlarr | Manages content sources, syncs them to Sonarr/Radarr | http://localhost:9696 |
| Sonarr | TV library: watch list, fetches episodes, renames, files them | http://localhost:8989 |
| Radarr | Movie library: same job for films | http://localhost:7878 |
| Bazarr | Subtitles for everything Sonarr and Radarr manage | http://localhost:6767 |

## Configure and start

```bash
cd ~/homeserver/stacks/arr-stack
nano .env        # PUID/PGID (from `id`), TZ, WIREGUARD_PRIVATE_KEY
docker compose up -d
```

`.env` rules: no spaces around `=`, no quotes. Files starting with a dot are hidden in Dolphin (Ctrl+H shows them).

## Check the tunnel

```bash
docker logs gluetun 2>&1 | grep -i "port forward" | tail -5   # "port forwarded is <number>"
docker exec gluetun wget -qO- https://ipinfo.io                # must show a Proton IP, not your ISP
```

Or run the leak test from the health checker: `make check` (the `vpn` line must say the exit IP differs from the home IP).

## Why the compose file looks like this

- **`network_mode: "service:gluetun"`**: qBittorrent shares gluetun's network stack. Its web UI port is therefore published on *gluetun*. If the tunnel drops, qBittorrent has no route out at all (kill switch).
- **`depends_on: condition: service_healthy`**: qBittorrent waits until gluetun's built-in health check passes.
- **`PORT_FORWARD_ONLY=on`**: gluetun only picks servers that support port forwarding.
- **`VPN_PORT_FORWARDING_UP_COMMAND`**: Proton assigns a random port on every connect. This command pushes it into qBittorrent's settings each time. It runs inside gluetun, which ships `wget` but not `curl`.
- **`qmcgaw/gluetun:v3`** is pinned: `:latest` follows the v4 development branch, where port-forwarding internals are changing.
- **`${MEDIA_ROOT}:/data` on every app that touches files**: the same path everywhere makes hardlinks work (see [architecture](architecture.md#design-decisions)).
- **Port 8090** for qBittorrent avoids clashing with other web UIs on 8080.
- **`x-linuxserver` anchor**: shared `PUID`/`PGID`/`TZ`/restart settings, defined once.

✅ **Check:** `make ps` shows all six containers Up, and gluetun shows `(healthy)`.
