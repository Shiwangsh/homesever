# 10. Operations

**The setup is proven when a title added in Radarr ends up playing on the TV.** This page covers keeping it that way.

## Everyday commands

All from `~/homeserver`:

```bash
make            # list every command
make ps         # every container and its status
make logs s=gluetun
make check      # health checks (see below)
make up         # apply edits to a compose file or .env
make update     # pull new images, recreate changed containers, prune old images
make backup     # snapshot all app config
```

## Health checks

[`homelab-doctor`](../doctor) checks containers, the VPN leak test, port forwarding, the GPU, the media drive, every web UI and Tailscale. Set it up once to run every 15 minutes and send phone alerts through ntfy; [doctor/README.md](../doctor/README.md#phone-alerts-every-15-minutes) has the steps.

## Updates

`make update` once or twice a month. Settings live in each stack's `config/` folder, so new images pick them up unchanged. If an update misbehaves, pin the previous version in the compose file (for example `lscr.io/linuxserver/sonarr:4.0.15`) and `make up`.

## Backups

- `make backup` stops the stacks for a few seconds, archives every `config/` folder and `.env` to `~/homeserver-backups/`, starts everything again, and keeps the last 7 archives. Copy them off the machine now and then: a backup on the same disk doesn't survive a dead disk.
- Also turn on the built-in scheduled backups in Sonarr, Radarr and Prowlarr: **System → Backup**.
- The media itself is not backed up by this repo. Decide what's worth a second copy.

## Yearly: renew the VPN key

Put the new `PrivateKey` in `stacks/arr-stack/.env`, then:

```bash
cd ~/homeserver/stacks/arr-stack
docker compose up -d gluetun && docker restart qbittorrent
```

## What recovers on its own

| Event | Recovers automatically | What to check |
|---|---|---|
| Reboot or power loss | Docker starts at boot; `restart: unless-stopped` brings every container back; fstab mounts the drive; gluetun gets a new forwarded port | `make check` |
| Internet drop | gluetun reconnects; qBittorrent is cut off meanwhile (kill switch) and resumes; Sonarr/Radarr retry on their next check (~15 min) | Nothing. Jellyfin keeps playing at home |
| VPN key expired | Nothing downloads; nothing leaks | `vpn` check fails → renew the key |
| Kernel update | Containers start | `gpu` check fails → `sudo ubuntu-drivers install`, reboot |
| Lid closed | Nothing, if lid action is "Do nothing" | Power Management settings |
| Tailscale logged out | — | `tailscale` check fails → `sudo tailscale up` |

The laptop battery doubles as a small UPS for short outages.

## Reboot test

Do this after any big change:

```bash
sudo reboot
# after boot, without logging in to the desktop if possible (SSH or Tailscale):
make check      # everything ✓
```
