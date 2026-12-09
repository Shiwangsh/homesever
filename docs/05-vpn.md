# 5. VPN: Proton VPN WireGuard key

**Goal:** a WireGuard private key with port forwarding, ready for gluetun.

**Why a VPN:** peer-to-peer transfers publish your IP address to every peer in a swarm, and some ISPs throttle P2P traffic. Routing only the download client through a VPN keeps the home IP private without slowing down anything else.

**Why Proton VPN Plus:** gluetun has built-in support for it, and the paid plan offers **port forwarding** (NAT-PMP). Without a forwarded port, other peers can't open connections to you, and transfers crawl. The free plan can't forward ports, and its configs expired the same day in testing.

No Proton app is installed on the server. **gluetun is the VPN client.**

## Generate the key

1. Sign in at account.protonvpn.com → **Downloads** → **WireGuard configuration**.
2. Platform **Linux**, toggle **NAT-PMP (Port Forwarding)** ON, pick any P2P server, **Create**.
3. From the file, copy only the `PrivateKey = ...` value. It ends in `=`, so keep that character.
4. Put it in `~/homeserver/stacks/arr-stack/.env` as `WIREGUARD_PRIVATE_KEY=...`.
5. Note the expiry date Proton shows (about a year out) and set a reminder a few days before it.

## Rules for the key

- **It is a password.** Never paste it into chats, screenshots or Git. `.env` is git-ignored, and CI runs a secret scanner as a second line of defense. If it leaks, delete that config on Proton's site (this revokes it) and make a new one.
- The key belongs to your **account**, not to a server. gluetun picks servers itself, so one key is enough.

## Everyday browsing on the server

Use the Proton VPN **browser extension**, which covers only the browser. Don't run the full Proton desktop app on the server: it would route the Docker containers too, and can cut the TV off from Jellyfin.

✅ **Check:** `grep -c WIREGUARD_PRIVATE_KEY=. ~/homeserver/stacks/arr-stack/.env` prints `1`.
