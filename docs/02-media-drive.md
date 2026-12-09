# 2. Media drive at `/mnt/media`

**Goal:** the 1 TB data drive mounts at boot to a fixed path, owned by your user.

Don't rely on the desktop's automount under `/run/media/...`. It only appears after someone logs in, and the path can change. A server needs a fixed path that exists before any container starts.

## Find the drive and your IDs

```bash
lsblk -f            # find the partition
sudo blkid          # copy its UUID="..."
id                  # uid=1000 gid=1000 on this machine
```

## Add it to fstab

```bash
sudo mkdir -p /mnt/media
sudo nano /etc/fstab
```

Add one line (this drive is NTFS so it still works on Windows):

```fstab
UUID=<your-uuid>  /mnt/media  ntfs3  rw,relatime,uid=1000,gid=1000,dmask=0022,fmask=0022,iocharset=utf8,prealloc  0  0
```

`uid`/`gid` make your user the owner of every file on the drive. They must match `PUID`/`PGID` in `stacks/arr-stack/.env`, or Sonarr and Radarr can't move files.

> On a Linux-only server, formatting the drive as **ext4** is simpler: no uid/gid options, native permissions. Use `UUID=<uuid> /mnt/media ext4 defaults,nofail 0 2` and `sudo chown -R 1000:1000 /mnt/media` once.

## Mount and create the folders

```bash
sudo systemctl daemon-reload
sudo mount -a
findmnt /mnt/media   # should show the drive with uid=1000,gid=1000
make setup           # creates Movies/, TV Shows/, downloads/{movies,tv}
```

Resulting layout:

```text
/mnt/media/
├── Movies/
├── TV Shows/
└── downloads/
    ├── movies/
    └── tv/
```

✅ **Check:** after `sudo reboot`, `findmnt /mnt/media` still shows the drive *before* you log in to the desktop.
