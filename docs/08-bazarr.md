# 8. Bazarr: automatic subtitles

> **Status:** written ahead of setup and not yet tested on the live server. Update this page after the first run.

**Goal:** every movie and episode gets subtitles in your languages automatically, including ones added later.

Bazarr watches Sonarr's and Radarr's libraries. When a new file is imported, it searches subtitle providers and saves a `.srt` next to the video (`Movie (2024).en.srt`). Jellyfin shows it as a subtitle track. It replaces the OpenSubtitles plugin inside Jellyfin, which only searched when you asked during playback.

The container is already in [`stacks/arr-stack/docker-compose.yml`](../stacks/arr-stack/docker-compose.yml). It mounts the drive at `/data`, **the same path Sonarr and Radarr use**, so Bazarr needs no path mappings.

## Start it

```bash
cd ~/homeserver/stacks/arr-stack
docker compose up -d bazarr
```

Open http://localhost:6767.

## Configure

1. **Settings → General → Security**: Authentication **Forms**, set a username and password.
2. **Settings → Languages**:
   - Under **Languages Filter**, add your languages (e.g. English).
   - **Languages Profiles → Add New Profile**: name it, add the languages, Save.
   - **Default Settings**: tick **Series** and **Movies**, choose the profile. New titles get it automatically.
3. **Settings → Providers → +**:
   - **OpenSubtitles.com**: sign in with your opensubtitles.**com** account. Accounts from the old `.org` site don't work. If the site's sign-up CAPTCHA fails, pause the ad blocker for that site.
   - Optionally add one or two more providers for better coverage.
4. **Settings → Sonarr**: Enabled, Address `sonarr`, Port `8989`, Sonarr's API key. **Test**, Save.
5. **Settings → Radarr**: Enabled, Address `radarr`, Port `7878`, Radarr's API key. **Test**, Save.
6. **Settings → Subtitles**: leave the defaults. Subtitle files are saved next to the video, which is what Jellyfin expects.

## Existing library

Titles already in the library before Bazarr was added don't have a language profile yet:

- **Series → Mass Edit** (pencil icon), select all, set the profile, Save. Same under **Movies**.
- Then **Wanted** → **Search All**.

## In Jellyfin

Jellyfin reads external `.srt` files during a library scan. With the Sonarr/Radarr → Jellyfin connection from page 7, new imports are scanned right away. For older titles, run **Dashboard → Libraries → Scan All Libraries** once.

✅ **Check:** a newly added title shows a subtitle track in the Jellyfin app on the TV within a few minutes, and `make check` lists `http:bazarr` as OK.
