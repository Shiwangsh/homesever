# Architecture

One Kubuntu laptop (Acer Predator, Nvidia GPU) runs everything in Docker, split into three independent Compose stacks.

```mermaid
flowchart LR
    subgraph clients[Clients]
        TV[Android TV<br/>Jellyfin app]
        Phone[Phone / laptop<br/>anywhere]
    end

    subgraph host[Kubuntu host · Docker]
        subgraph jf[stacks/jellyfin]
            Jellyfin[Jellyfin<br/>NVENC transcoding]
        end
        subgraph ph[stacks/pihole]
            Pihole[Pi-hole<br/>DNS ad blocking]
        end
        subgraph arr[stacks/arr-stack]
            Prowlarr[Prowlarr<br/>sources]
            Sonarr[Sonarr<br/>TV]
            Radarr[Radarr<br/>Movies]
            Bazarr[Bazarr<br/>subtitles]
            subgraph vpnns[gluetun network namespace]
                Gluetun[gluetun<br/>WireGuard + kill switch]
                QB[qBittorrent]
            end
        end
        Drive[(/mnt/media<br/>Movies · TV Shows · downloads)]
        TS[Tailscale]
        Doctor[homelab-doctor<br/>every 15 min]
    end

    Proton((Proton VPN))
    Internet((Internet))

    TV -- stream --> Jellyfin
    TV -- DNS --> Pihole
    Phone -- WireGuard mesh --> TS --> Jellyfin
    TS --> Sonarr
    TS --> Radarr

    Prowlarr --> Sonarr
    Prowlarr --> Radarr
    Sonarr -- send release --> QB
    Radarr -- send release --> QB
    QB --> Gluetun --> Proton --> Internet
    QB -- writes --> Drive
    Sonarr -- hardlink + rename --> Drive
    Radarr -- hardlink + rename --> Drive
    Bazarr -- .srt next to video --> Drive
    Jellyfin -- reads --> Drive
    Doctor -. checks .-> host
```

## Design decisions

**Three stacks, not one.** Jellyfin, Pi-hole and the automation stack each have their own Compose project. Restarting or breaking the download side never interrupts playback or the TV's DNS, and each stack can move to another machine on its own.

**Only the download client goes through the VPN.** qBittorrent has no network of its own (`network_mode: service:gluetun`). Its only route out is the WireGuard tunnel. If the tunnel drops, qBittorrent has no network at all, so it cannot fall back to the home connection: a kill switch by construction, not by firewall rule. Everything else (streaming, library managers, DNS) uses the normal connection, so the VPN never slows down playback.

**One path for the media drive everywhere.** qBittorrent, Sonarr, Radarr and Bazarr all mount the drive as `/data`. A finished download in `/data/downloads/movies` and its library location in `/data/Movies` sit on the same filesystem, seen through the same path, so Radarr can **hardlink** the file instead of copying it. The import is instant, uses no extra disk space, and the original stays in place for seeding. Different mount paths per container (a common mistake) silently turn every import into a full copy.

**The drive mounts through fstab, not the desktop.** Automounts under `/run/media/<user>/...` only appear after a desktop login, and the path can change. Servers mount by UUID at a fixed path at boot.

**Containers talk by name.** Inside Docker, `localhost` means *the same container*. Apps reach each other through Docker's DNS (`http://sonarr:8989`), so no addresses are hard-coded and nothing breaks if the host's IP changes.

**Remote access without opening ports.** Tailscale builds a private WireGuard mesh between your own devices. Nothing is exposed to the internet, there is no port forwarding on the router, and there are no certificates or dynamic DNS to manage.

**Pi-hole only for the TV.** The router keeps normal DNS, and only the TV points at Pi-hole. If the laptop is off, only the TV's ad blocking is affected, not the whole home network's internet.

**Health is checked, not assumed.** [`homelab-doctor`](../doctor) runs every 15 minutes. It checks the failure modes this build actually hit (the GPU disappearing after a kernel update, a VPN leak, the drive not mounted) and sends a phone notification only when something changes.

## Ports

| App | Port | Reached from |
|---|---|---|
| Jellyfin | 8096 | LAN, Tailscale (host network) |
| Pi-hole admin | 8081 | LAN |
| Pi-hole DNS | 53 | LAN (the TV) |
| qBittorrent | 8090 | LAN, Tailscale (published by gluetun) |
| Prowlarr | 9696 | LAN, Tailscale |
| Sonarr | 8989 | LAN, Tailscale |
| Radarr | 7878 | LAN, Tailscale |
| Bazarr | 6767 | LAN, Tailscale |
