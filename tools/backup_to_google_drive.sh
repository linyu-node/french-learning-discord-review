#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${FRENCH_LEARNING_WORKSPACE:-$(cd "$SCRIPT_DIR/.." && pwd)}"
PREFIX="french-learning-backup"
RETENTION_COUNT="${RETENTION_COUNT:-14}"
GDRIVE_BACKUP_DIR="${GDRIVE_BACKUP_DIR:-}"

log() {
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"
}

detect_google_drive_dir() {
  local cloud_root="$HOME/Library/CloudStorage"
  local drive_root
  local my_drive

  for drive_root in "$cloud_root"/GoogleDrive-*; do
    [ -d "$drive_root" ] || continue
    my_drive="$(find "$drive_root" -mindepth 1 -maxdepth 1 -type d ! -name '.*' | head -n 1 || true)"
    if [ -n "${my_drive:-}" ]; then
      printf '%s/OpenClaw Backups/French Learning\n' "$my_drive"
      return 0
    fi
  done
  return 1
}

copy_file() {
  local src="$1"
  local rel="$2"
  local dst="$BUNDLE_DIR/$rel"

  [ -f "$src" ] || return 0
  mkdir -p "$(dirname "$dst")"
  cp -p "$src" "$dst"
}

copy_dir() {
  local src="$1"
  local rel="$2"
  local dst="$BUNDLE_DIR/$rel"

  [ -d "$src" ] || return 0
  mkdir -p "$dst"
  rsync -a "$src"/ "$dst"/
}

if [ -z "$GDRIVE_BACKUP_DIR" ]; then
  GDRIVE_BACKUP_DIR="$(detect_google_drive_dir || true)"
fi

if [ -z "$GDRIVE_BACKUP_DIR" ]; then
  log "Could not detect Google Drive desktop sync folder."
  exit 2
fi

TIMESTAMP="$(date '+%Y%m%dT%H%M%S')"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
BUNDLE_NAME="${PREFIX}-${TIMESTAMP}"
BUNDLE_DIR="$TMP_DIR/$BUNDLE_NAME"
ARCHIVE_PATH="$GDRIVE_BACKUP_DIR/${BUNDLE_NAME}.tar.gz"

mkdir -p "$BUNDLE_DIR" "$GDRIVE_BACKUP_DIR"

copy_file "$WORKSPACE/AGENTS.md" "workspace/AGENTS.md"
copy_file "$WORKSPACE/WORKLIST.md" "workspace/WORKLIST.md"
copy_file "$WORKSPACE/MEMORY.md" "workspace/MEMORY.md"
copy_file "$WORKSPACE/TOOLS.md" "workspace/TOOLS.md"
copy_file "$WORKSPACE/IDENTITY.md" "workspace/IDENTITY.md"
copy_file "$WORKSPACE/USER.md" "workspace/USER.md"
copy_file "$WORKSPACE/SOUL.md" "workspace/SOUL.md"
copy_file "$WORKSPACE/.openclaw/workspace-state.json" "workspace/.openclaw/workspace-state.json"
copy_file "$WORKSPACE/state/project-state.json" "workspace/state/project-state.json"
copy_file "$WORKSPACE/state/current-task.json" "workspace/state/current-task.json"
copy_file "$WORKSPACE/tools/one_card_voice_wrapper.py" "workspace/tools/one_card_voice_wrapper.py"
copy_file "$WORKSPACE/docs/recovery-guide-discord-daily-review.md" "workspace/docs/recovery-guide-discord-daily-review.md"
copy_file "$WORKSPACE/.tmp/openclaw-spikes/index-builder-c1/full-index-dry-run.jsonl" "workspace/.tmp/openclaw-spikes/index-builder-c1/full-index-dry-run.jsonl"

copy_dir "$WORKSPACE/docs" "workspace/docs"
copy_dir "$WORKSPACE/memory" "workspace/memory"
copy_dir "$WORKSPACE/logs" "workspace/logs"
copy_dir "$WORKSPACE/state/discord-review" "workspace/state/discord-review"

copy_file "$HOME/.openclaw/openclaw.json" "external/openclaw/openclaw.json"
copy_file "$HOME/Library/LaunchAgents/ai.openclaw.french-learning-discord-review.plist" "external/launchagents/ai.openclaw.french-learning-discord-review.plist"
copy_file "$HOME/Library/LaunchAgents/ai.openclaw.french-learning-gdrive-backup.plist" "external/launchagents/ai.openclaw.french-learning-gdrive-backup.plist"

cat > "$BUNDLE_DIR/manifest.txt" <<EOF
created_at=$(date -u '+%Y-%m-%dT%H:%M:%SZ')
workspace_name=$(basename "$WORKSPACE")
archive_parent=$(basename "$GDRIVE_BACKUP_DIR")
archive_name=$(basename "$ARCHIVE_PATH")
retention_count=$RETENTION_COUNT

included:
- workspace/docs
- workspace/memory
- workspace/logs
- workspace/state/discord-review
- workspace/state/project-state.json
- workspace/state/current-task.json
- workspace/tools/one_card_voice_wrapper.py
- workspace/.tmp/openclaw-spikes/index-builder-c1/full-index-dry-run.jsonl
- external/openclaw/openclaw.json
- external/launchagents/*.plist

excluded:
- <local image corpus>
- workspace/state/audio-cache
- workspace/.tmp except the OCR index above
- ~/.openclaw/secrets.json
EOF

tar -czf "$ARCHIVE_PATH" -C "$TMP_DIR" "$BUNDLE_NAME"

archives=()
while IFS= read -r archive; do
  archives+=("$archive")
done < <(find "$GDRIVE_BACKUP_DIR" -maxdepth 1 -type f -name "${PREFIX}-*.tar.gz" | sort)

if [ "${#archives[@]}" -gt "$RETENTION_COUNT" ]; then
  remove_count=$((${#archives[@]} - RETENTION_COUNT))
  i=0
  while [ "$i" -lt "$remove_count" ]; do
    rm -f "${archives[$i]}"
    i=$((i + 1))
  done
fi

log "Backup written to $ARCHIVE_PATH"
