# 3. Jellyfin with Nvidia transcoding

**Goal:** Jellyfin running in Docker, using the GPU for transcoding, playing on the Android TV.

Compose file: [`stacks/jellyfin/docker-compose.yml`](../stacks/jellyfin/docker-compose.yml)

Key choices:
- `network_mode: host`: TV apps discover the server on the LAN, and Tailscale clients reach it without extra port mapping.
- The **whole drive** is mounted at `/media`. Adding a new library type later (music, home videos) needs no compose change.
- The `runtime: nvidia` + `deploy` block hands the GPU to the container. The file has comments on removing it for Intel or CPU-only machines.

## Remove an old native install

If Jellyfin was ever installed with apt, remove it so it doesn't hold port 8096:

```bash
sudo systemctl stop jellyfin
sudo apt purge -y jellyfin jellyfin-server jellyfin-web
sudo apt autoremove -y
```

## Start it

```bash
cd ~/homeserver/stacks/jellyfin
docker compose up -d
docker exec jellyfin nvidia-smi    # GPU must be visible inside the container
```

## First-run setup at http://localhost:8096

1. Create the admin user.
2. Add libraries: **Movies** → `/media/Movies`, **Shows** → `/media/TV Shows`.
3. **Dashboard → Playback → Transcoding**: Hardware acceleration **Nvidia NVENC**, tick the codecs your GPU supports, Save.

## TV

Install the Jellyfin app on Android TV, enter `http://<laptop-LAN-IP>:8096`, sign in. Find the IP with `hostname -I`.

Most files play directly without transcoding. The GPU matters when a client can't play a format, or when streaming remotely at a lower bitrate (page 9).

## Subtitles

Subtitles are handled by Bazarr (page 8), which writes `.srt` files next to each video. Jellyfin picks them up on the next library scan. The OpenSubtitles plugin inside Jellyfin is no longer needed.

✅ **Check:** play something on the TV, and during playback open **Dashboard → Activity**: a transcoded stream shows the NVENC encoder.
