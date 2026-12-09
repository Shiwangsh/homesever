#!/usr/bin/env bash
# Back up every stack's configuration (app databases, settings, .env files).
#
# The apps keep SQLite databases open, so the stacks are stopped for the few
# seconds the archive takes, then started again. Media files are NOT included:
# they live on the media drive, and Jellyfin's cache is rebuilt automatically.
#
# Usage: scripts/backup.sh [destination-dir]    (default: ~/homeserver-backups)
# Keeps the newest $KEEP archives (default 7).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${1:-$HOME/homeserver-backups}"
KEEP="${KEEP:-7}"
STACKS=(jellyfin pihole arr-stack)
ARCHIVE="$DEST/homeserver-$(date +%Y%m%d-%H%M%S).tar.gz"

mkdir -p "$DEST"

restart_stacks() {
  for stack in "${STACKS[@]}"; do
    (cd "$REPO_ROOT/stacks/$stack" && docker compose up -d --quiet-pull >/dev/null)
  done
  echo "Stacks started again."
}

echo "Stopping stacks for a consistent snapshot..."
for stack in "${STACKS[@]}"; do
  (cd "$REPO_ROOT/stacks/$stack" && docker compose stop >/dev/null)
done
trap restart_stacks EXIT   # restart even if tar fails

# sudo + -p: config folders contain files owned by container users; keep ownership as-is.
sudo tar -czpf "$ARCHIVE" \
  --exclude='stacks/jellyfin/cache' \
  -C "$REPO_ROOT" stacks
sudo chown "$(id -u):$(id -g)" "$ARCHIVE"
chmod 600 "$ARCHIVE"   # contains secrets (.env files)
echo "Backup written: $ARCHIVE ($(du -h "$ARCHIVE" | cut -f1))"

# Rotate: keep the newest $KEEP archives.
mapfile -t old < <(find "$DEST" -maxdepth 1 -name 'homeserver-*.tar.gz' -printf '%T@ %p\n' \
  | sort -rn | tail -n +"$((KEEP + 1))" | cut -d' ' -f2-)
if ((${#old[@]})); then
  rm -f -- "${old[@]}"
  echo "Removed ${#old[@]} old backup(s); keeping $KEEP."
fi
