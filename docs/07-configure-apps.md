# 7. Connect the apps

**Goal:** the apps talk to each other, and a title added in Radarr ends up playing on the TV.

**The one rule:** inside Docker, apps reach each other **by container name, never `localhost`**. In a container, `localhost` means that same container. Your browser on the laptop still uses `localhost:<port>`.

| From | To | Address |
|---|---|---|
| Prowlarr | Sonarr | `http://sonarr:8989` |
| Prowlarr | Radarr | `http://radarr:7878` |
| Sonarr / Radarr | Prowlarr | `http://prowlarr:9696` |
| Sonarr / Radarr | qBittorrent | host `gluetun`, port `8090` |
| Bazarr | Sonarr / Radarr | host `sonarr` / `radarr` |
| Sonarr / Radarr | Jellyfin (other stack, host network) | `http://<laptop-LAN-IP>:8096` |

## qBittorrent (http://localhost:8090)

1. Temporary password: `docker logs qbittorrent`. Log in as `admin`, then change it under **Options → Web UI**.
2. **Options → Web UI**: tick **Bypass authentication for clients on localhost**. The port-forward command runs from inside gluetun (localhost). Without this it fails with `403 Forbidden`.
3. **Options → Downloads**: default save path `/data/downloads`. Tick **Excluded file names** and add `*.exe`, `*.lnk`, `*.scr`, `*.bat`, `*.msi`, one per line. A media library should never contain executables.
4. Restart in order so the port gets pushed: `docker restart gluetun && docker restart qbittorrent`. **Options → Connection** → listening port must now match the `port forwarded is ...` number in the gluetun log (or `make check`'s `port-forward` line).

## Sonarr (:8989) and Radarr (:7878)

1. First-run login: Authentication Method **Forms (Login Page)**, Authentication Required **Enabled**, set a username and password, leave Allowed Hosts empty. Never put a port number in Allowed Hosts.
2. **Settings → Media Management → Root Folders**: Sonarr `/data/TV Shows`, Radarr `/data/Movies`. Leave **Use Hardlinks instead of Copy** on.
3. **Settings → Download Clients → + → qBittorrent**: host `gluetun`, port `8090`, your qBittorrent login, category `tv` (Sonarr) or `movies` (Radarr). Test, Save.
4. **Settings → Connect → + → Emby / Jellyfin**: host `<laptop-LAN-IP>`, port `8096`, an API key from Jellyfin (**Dashboard → API Keys**). Jellyfin then refreshes the library the moment a file is imported, instead of waiting for a scheduled scan.
5. Copy each app's **API Key** from **Settings → General** for Prowlarr and Bazarr.

Already have files you own (for example, digitized discs)? **Movies → Library Import** (Radarr) or **Series → Library Import** (Sonarr) renames and organizes them without downloading anything.

## Prowlarr (:9696)

1. Same login settings as Sonarr.
2. **Settings → Apps → + Sonarr**: Prowlarr Server `http://prowlarr:9696`, Sonarr Server `http://sonarr:8989`, Sonarr's API key. Test, Save. Repeat for Radarr with `http://radarr:7878`.
3. **Indexers → Add Indexer**: add the sources you are licensed to use, such as public-domain or Creative Commons catalogues. Test, Save. Within a minute they appear in Sonarr and Radarr under **Settings → Indexers**.

This repo doesn't ship or recommend any sources. Which ones you add is your responsibility.

## How a request flows

1. You add a title in Radarr or Sonarr.
2. It asks Prowlarr, which searches your sources. A source is a catalogue: it returns links, not files.
3. Radarr/Sonarr picks the release that best matches your quality profile and sends it to qBittorrent.
4. qBittorrent downloads it through the VPN into `/data/downloads/<category>`.
5. Radarr/Sonarr **hardlinks** the finished file into `Movies` or `TV Shows` with a clean name.
6. Jellyfin is notified and shows it immediately. Bazarr fetches subtitles.

✅ **Check:** add a title you have the rights to, and watch it go through **Activity → Queue** in Radarr to the TV.
