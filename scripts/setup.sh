#!/usr/bin/env bash
# Preflight check + first-time setup for the home server.
#
# Safe to run any number of times: it only checks the host, creates missing
# folders, and creates .env files from the templates if they don't exist yet.
# It never installs drivers or edits system files; docs/01-base-system.md and
# docs/02-media-drive.md cover those steps.
#
# Usage: scripts/setup.sh [--no-gpu]
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STACKS=(jellyfin pihole arr-stack)
CHECK_GPU=1
[[ "${1:-}" == "--no-gpu" ]] && CHECK_GPU=0

failures=0
if [[ -t 1 ]]; then GREEN=$'\e[32m'; YELLOW=$'\e[33m'; RED=$'\e[31m'; RESET=$'\e[0m'; else GREEN=""; YELLOW=""; RED=""; RESET=""; fi
ok()   { printf '%s✓%s %s\n' "$GREEN" "$RESET" "$1"; }
warn() { printf '%s!%s %s\n' "$YELLOW" "$RESET" "$1"; }
fail() { printf '%s✗%s %s\n' "$RED" "$RESET" "$1"; failures=$((failures + 1)); }

# Read a KEY=value from an env file without sourcing it (never execute config).
env_value() {
  local file=$1 key=$2 default=$3 value=""
  [[ -f "$file" ]] && value=$(grep -E "^${key}=" "$file" | tail -n1 | cut -d= -f2-)
  printf '%s' "${value:-$default}"
}

echo "== Host =="
# shellcheck source=/dev/null
if [[ "$(uname -s)" == "Linux" ]]; then ok "Linux ($(. /etc/os-release && echo "$PRETTY_NAME"))"; else fail "Linux required"; fi

if command -v docker >/dev/null; then
  if docker info >/dev/null 2>&1; then
    ok "Docker $(docker version --format '{{.Server.Version}}')"
  else
    fail "Docker installed but not usable by $(id -un). Run: sudo usermod -aG docker \$USER && newgrp docker"
  fi
  if docker compose version >/dev/null 2>&1; then ok "Docker Compose $(docker compose version --short)"; else fail "Docker Compose v2 plugin missing"; fi
else
  fail "Docker not installed (docs/01-base-system.md)"
fi

if [[ -c /dev/net/tun ]]; then ok "/dev/net/tun present (needed by the VPN container)"; else fail "/dev/net/tun missing"; fi

if [[ $CHECK_GPU -eq 1 ]]; then
  echo "== GPU =="
  if nvidia-smi >/dev/null 2>&1; then
    ok "Nvidia driver loaded: $(nvidia-smi --query-gpu=name --format=csv,noheader | head -n1)"
  else
    fail "nvidia-smi failed. After a kernel update: sudo ubuntu-drivers install && sudo reboot (or rerun with --no-gpu)"
  fi
  if command -v nvidia-ctk >/dev/null; then ok "Nvidia Container Toolkit installed"; else fail "nvidia-container-toolkit missing"; fi
  if docker info --format '{{json .Runtimes}}' 2>/dev/null | grep -q nvidia; then
    ok "Docker has the nvidia runtime"
  else
    fail "Docker lacks the nvidia runtime. Run: sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker"
  fi
fi

echo "== Media drive =="
ARR_ENV="$REPO_ROOT/stacks/arr-stack/.env"
MEDIA_ROOT=$(env_value "$ARR_ENV" MEDIA_ROOT /mnt/media)
PUID=$(env_value "$ARR_ENV" PUID 1000)
if mountpoint -q "$MEDIA_ROOT"; then
  ok "$MEDIA_ROOT is mounted"
  owner=$(stat -c %u "$MEDIA_ROOT")
  if [[ "$owner" == "$PUID" ]]; then ok "$MEDIA_ROOT owned by uid $PUID (matches PUID)"; else fail "$MEDIA_ROOT owned by uid $owner but PUID=$PUID; apps won't be able to move files"; fi
  for dir in "Movies" "TV Shows" "downloads/movies" "downloads/tv"; do mkdir -p "$MEDIA_ROOT/$dir"; done
  ok "library folders ready: Movies, TV Shows, downloads/{movies,tv}"
else
  fail "$MEDIA_ROOT is not a mount point. Add it to /etc/fstab (docs/02-media-drive.md); otherwise apps fill the system disk"
fi
if [[ "$(id -u)" != "$PUID" ]]; then warn "you are uid $(id -u) but PUID=$PUID"; fi

echo "== DNS port for Pi-hole =="
if docker ps --format '{{.Names}}' 2>/dev/null | grep -qx pihole; then
  ok "Pi-hole already running on port 53"
elif ss -Hlntu 2>/dev/null | awk '{print $5}' | grep -qE '[:.]53$'; then
  fail "port 53 is taken (usually systemd-resolved). See docs/04-pihole.md to free it"
else
  ok "port 53 free"
fi

echo "== Config files =="
for stack in "${STACKS[@]}"; do
  dir="$REPO_ROOT/stacks/$stack"
  [[ -f "$dir/.env.example" ]] || continue
  if [[ -f "$dir/.env" ]]; then
    ok "$stack/.env exists"
  else
    cp "$dir/.env.example" "$dir/.env"
    chmod 600 "$dir/.env"
    warn "created $stack/.env from template; edit it before starting ($dir/.env)"
  fi
done
if grep -qE '^WIREGUARD_PRIVATE_KEY=$' "$ARR_ENV" 2>/dev/null; then fail "WIREGUARD_PRIVATE_KEY is empty in arr-stack/.env (docs/05-vpn.md)"; fi
if grep -qE '^PIHOLE_PASSWORD=change-me$' "$REPO_ROOT/stacks/pihole/.env" 2>/dev/null; then warn "Pi-hole still uses the template password"; fi

echo
if [[ $failures -eq 0 ]]; then
  ok "Ready. Start everything with: make up"
else
  fail "$failures problem(s) above. Fix them and rerun scripts/setup.sh"
  exit 1
fi
