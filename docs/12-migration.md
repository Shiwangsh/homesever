# 12. Migration

The whole server is three things: **this repo with its `config/` folders and `.env` files**, **the media drive**, and **a few host settings**. Copy the first two, keep the same paths (`/mnt/media`, `~/homeserver`) and the same user ID (1000), and none of the apps need reconfiguring.

## Adopting this repo on the existing server

The original setup kept each stack in its own home folder (`~/jellyfin`, `~/pihole`, `~/arr-stack`). To move them into the repo without losing any settings:

```bash
git clone https://github.com/Shiwangsh/homeserver.git ~/homeserver

for s in jellyfin pihole arr-stack; do (cd ~/$s && docker compose down); done

# Bring over state and secrets; the repo's compose files replace the old ones.
sudo mv ~/jellyfin/config ~/jellyfin/cache  ~/homeserver/stacks/jellyfin/
sudo mv ~/pihole/etc-pihole                 ~/homeserver/stacks/pihole/
sudo mv ~/arr-stack/config                  ~/homeserver/stacks/arr-stack/
cp ~/pihole/.env    ~/homeserver/stacks/pihole/.env
cp ~/arr-stack/.env ~/homeserver/stacks/arr-stack/.env
cp ~/homeserver/stacks/jellyfin/.env.example ~/homeserver/stacks/jellyfin/.env

cd ~/homeserver
diff ~/jellyfin/docker-compose.yml stacks/jellyfin/docker-compose.yml   # check for local tweaks
make setup && make up && make check
```

Keep the old folders until `make check` is all green, then delete them. `git status` must show no `config/` or `.env` files: they're git-ignored.

## Moving to a new machine

1. **Old machine:** `make backup`. It stops the stacks first, because the apps' databases can be corrupted if copied while open.
2. **New machine:** base setup ([page 1](01-base-system.md)). Nvidia driver and toolkit only if it has an Nvidia GPU. Make sure the first user is uid 1000 (`id`). Free port 53 ([page 4](04-pihole.md)).
3. **Media drive:** the easiest way is to move the drive itself and add the same fstab line ([page 2](02-media-drive.md)). To copy over the network instead:
   ```bash
   rsync -aH --info=progress2 /mnt/media/ user@new-host:/mnt/media/
   ```
   `-H` keeps hardlinks. Without it, every hardlinked file is stored twice.
4. **Restore and start:**
   ```bash
   git clone https://github.com/Shiwangsh/homeserver.git ~/homeserver
   sudo tar -xzpf homeserver-YYYYMMDD-HHMMSS.tar.gz -C ~/homeserver
   cd ~/homeserver && make setup && make up && make check
   ```
5. **Fix what points at the old machine's IP:** reserve the new IP in the Spectrum app, set it as DNS on the TV (Pi-hole), and update the server address in the TV's Jellyfin app. Install Tailscale again ([page 9](09-remote-access.md)). Container-to-container addresses need no change.

## What changes per target

| Target | Changes needed |
|---|---|
| Another PC with an Nvidia GPU | None beyond page 1 |
| PC with Intel graphics | Jellyfin: replace the GPU block with `devices: ["/dev/dri:/dev/dri"]`, choose Intel QSV in Jellyfin's transcoding settings. Set `gpu_container = ""` in the doctor config |
| PC with no usable GPU | Jellyfin: delete the GPU block; transcoding runs on the CPU. `gpu_container = ""` |
| Raspberry Pi 4/5 | 64-bit Raspberry Pi OS. Every image here also runs on arm64, so the compose files work after removing Jellyfin's GPU block. A Pi can't transcode video well, so rely on direct play (the Android TV app plays most files as-is). Power the USB drive from a powered hub; ext4 is a better format there than NTFS |
| NAS or server OS (Unraid, TrueNAS, Proxmox) | Same compose files; set `MEDIA_ROOT` in each `.env` to wherever the media share lives |
