# 9. Remote access with Tailscale

> **Status:** written ahead of setup and not yet tested on the live server. Update this page after the first run.

**Goal:** from anywhere (phone on mobile data, a friend's Wi-Fi), stream from Jellyfin and add titles in Sonarr/Radarr, without exposing anything to the internet.

## Why Tailscale

| Option | Exposed to the internet? | Router changes | Certificates / domain | Fits "just me" |
|---|---|---|---|---|
| **Tailscale** (chosen) | No | None | None | ✅ |
| Reverse proxy + port forward | Yes: every web UI's login is public | Port forward on the router | Needed | Overkill, more attack surface |
| Cloudflare Tunnel | Yes (behind Cloudflare) | None | Domain needed | Possible, but streaming video through it is a gray area of their terms |

Tailscale creates a private WireGuard mesh ("tailnet") between your devices. The server gets a stable private address (`100.x.y.z`) and name (`predator.<tailnet>.ts.net`) that work from anywhere, and only devices signed into your account can reach it. Connections go directly device to device when possible, so streams don't pass through a third-party server.

It sits alongside Proton without conflict: Proton (via gluetun) only carries the download client's traffic out, and Tailscale only carries your own devices' traffic in.

## On the server

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --accept-dns=false
tailscale ip -4          # the server's tailnet IP (100.x.y.z)
tailscale status
```

`--accept-dns=false` stops Tailscale from changing the server's own DNS settings, which were adjusted for Pi-hole (page 4). Other devices still reach the server by name.

Then in the Tailscale admin console (login.tailscale.com):
1. **Machines** → the server → **⋯ → Disable key expiry**. Otherwise the server drops off the tailnet every few months until you sign in again.
2. **DNS** → make sure **MagicDNS** is on, so you can use the machine name instead of the IP.

## On your phone and laptop

Install the Tailscale app and sign in with the same account. That's all: while it's connected, the server is reachable from any network.

| What | Address |
|---|---|
| Jellyfin (app or browser) | `http://<server-name>:8096` |
| Sonarr | `http://<server-name>:8989` |
| Radarr | `http://<server-name>:7878` |
| qBittorrent | `http://<server-name>:8090` |
| Bazarr | `http://<server-name>:6767` |

`<server-name>` is the machine name in Tailscale (e.g. `predator`). The full `predator.<tailnet>.ts.net` name or the `100.x` IP also work.

In the Jellyfin mobile app, add the tailnet address as a second server, or use it as the only one: it works at home too, as long as Tailscale is connected.

## Jellyfin network settings

Jellyfin treats addresses outside its "LAN networks" as **remote**. That matters for remote bitrate limits and some client behavior. Choose one:

- **Treat tailnet devices as local (simplest):** Dashboard → Networking → **LAN networks**: add your home subnet and `100.64.0.0/10` (Tailscale's address range), e.g. `192.168.1.0/24,100.64.0.0/10`. Save and restart Jellyfin.
- **Treat them as remote, with a bitrate cap:** leave LAN networks alone, make sure **Allow remote connections** is on, and set **Dashboard → Playback → Streaming → Internet streaming bitrate limit** to something your home upload speed can sustain (e.g. 8 Mbps). Jellyfin then transcodes on the GPU down to that bitrate when you're away.

Home internet upload speed is the real limit for remote streaming. Test from mobile data once, and lower the bitrate if playback buffers.

## Optional: ad blocking on your phone, anywhere

Pi-hole's port 53 is reachable on the server's tailnet IP as well. In Pi-hole, **Settings → DNS → Interface settings**, choose **Permit all origins** (the default only answers devices on the home subnet; the router has no port forward, so this doesn't expose Pi-hole to the internet). Then in the Tailscale admin console → **DNS** → **Add nameserver → Custom**: the server's `100.x` IP, and enable **Override local DNS**. Every device on the tailnet then uses Pi-hole while Tailscale is connected. Skip this if you want Pi-hole to stay TV-only: if the server is off, those devices lose DNS until Tailscale is disconnected.

## Security notes

- Every web UI keeps its own login (set up on pages 7 and 8). Tailscale is a second layer, not a replacement.
- Nothing is port-forwarded on the router. Verify with an external port scan: only the VPN's forwarded port (on Proton's IP, not yours) is open.
- `make check` includes a `tailscale` check, so a logged-out server sends an alert.

✅ **Check:** turn off Wi-Fi on your phone, connect Tailscale, and play something in Jellyfin over mobile data. Then add a title in Radarr from the phone.
