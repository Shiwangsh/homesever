# 11. Troubleshooting

Every problem below was hit while building this server.

| Symptom | Cause | Fix |
|---|---|---|
| gluetun log: `up command: failed: Connection refused` | qBittorrent hadn't started yet | Harmless; gluetun retries |
| gluetun log: `up command ... 403: Forbidden` | qBittorrent wants a login from gluetun | Tick **Bypass authentication for clients on localhost**, then `docker restart gluetun && docker restart qbittorrent` |
| Prowlarr test: `Connection refused (localhost:8989)` | `localhost` inside a container is that container | Use container names: `http://sonarr:8989`, `http://prowlarr:9696` |
| Sonarr: *"Allowed Hosts is required when Authentication Required is not Enabled"* | Local-address bypass needs a host list | Set Authentication Required to **Enabled**, leave Allowed Hosts empty |
| Proton config *"expires today"* | Account was on the free plan | Upgrade to Plus, delete the old config, make a new one with NAT-PMP on |
| Prowlarr: *"blocked by CloudFlare Protection"* | The source's website blocks automated tools | Use a different source |
| `.env` invisible in the file manager | Dotfiles are hidden | Dolphin: Ctrl+H, or `nano .env` |
| Docker: `permission denied` on `/var/run/docker.sock` | User not in the `docker` group yet | `sudo usermod -aG docker $USER`, then `newgrp docker` |
| Jellyfin lost the GPU after an update | Kernel update left the Nvidia driver unloaded | `nvidia-smi`; `sudo ubuntu-drivers install`; reboot |
| Drive path changed or missing after reboot | Desktop automount under `/run/media` | Mount via fstab at `/mnt/media` ([page 2](02-media-drive.md)) |
| Sonarr/Radarr imports are slow and double disk usage | Downloads and library seen through different container paths, so hardlinks are impossible | Mount the same drive as `/data` in every container (as in this repo) |
| OpenSubtitles login fails | Ad blocker broke the site's CAPTCHA, or an old `.org` account | Pause the blocker for the site; use an opensubtitles.com account |
| Pi-hole won't start: port 53 in use | systemd-resolved's stub listener | `DNSStubListener=no` ([page 4](04-pihole.md)) |
| Old Jellyfin keeps answering on 8096 | Native apt install still running | Purge it ([page 3](03-jellyfin.md)) |
| Linux kept crashing (before the rebuild) | Never pinned down; a clean reinstall fixed it | Start from [page 1](01-base-system.md) on a fresh install |

## General approach

1. `make check` shows which layer is broken: container, network, GPU or disk.
2. `make logs s=<app>` for that app.
3. Inside Docker, check addresses first: container names between apps, `localhost` only from your browser.
4. Permissions errors on files mean `PUID`/`PGID` don't match the drive's owner (`stat -c %u /mnt/media`).
