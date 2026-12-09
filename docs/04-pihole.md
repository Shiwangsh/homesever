# 4. Pi-hole for the TV

**Goal:** the smart TV gets ad-free DNS. The rest of the network is unaffected.

Pi-hole blocks ads by answering DNS lookups for ad domains with nothing. Only the TV points at it. The router keeps normal DNS, so if the laptop is off, only the TV notices.

Compose file: [`stacks/pihole/docker-compose.yml`](../stacks/pihole/docker-compose.yml)

## Free port 53

Ubuntu's own DNS stub (systemd-resolved) already listens on port 53. Turn the stub off once:

```bash
sudo sed -i 's/^#\?DNSStubListener=.*/DNSStubListener=no/' /etc/systemd/resolved.conf
sudo systemctl restart systemd-resolved
```

## Configure and start

```bash
cd ~/homeserver/stacks/pihole
nano .env                 # set PIHOLE_PASSWORD (created by `make setup`)
docker compose up -d
```

Admin page: `http://localhost:8081/admin`. To reset a forgotten password: `docker exec -it pihole pihole setpassword`.

## Point the TV at it

1. In the **Spectrum app**, give the laptop a **reserved (static) IP**. Do this first, or the address can change and the TV loses DNS.
2. In the TV's network settings, set **DNS** to the laptop's IP. Leave the router's DNS on automatic.

YouTube serves ads from the same domains as the videos, so DNS can't block them. The TV uses **SmartTube** for YouTube instead.

✅ **Check:** the Pi-hole dashboard shows queries from the TV's IP, and the blocked count grows while you use the TV.
