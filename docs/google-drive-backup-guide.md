# Google Drive Backup Guide

## Goal

Create a daily midnight backup of the French Learning Discord review workflow into the local Google Drive desktop sync folder.

Formal backup command:

- `tools/backup_to_google_drive.sh`

## What The Daily Backup Includes

- `docs/`
- `memory/`
- `logs/`
- `state/discord-review/`
- `state/project-state.json`
- `state/current-task.json` when present
- `tools/one_card_voice_wrapper.py`
- OCR index at `.tmp/openclaw-spikes/index-builder-c1/full-index-dry-run.jsonl`
- `~/.openclaw/openclaw.json`
- Discord review launchd plist
- Google Drive backup launchd plist

## What The Daily Backup Excludes

- Duolingo image corpus at `~/Pictures/Duolingo-French-Review`
- `state/audio-cache/`
- most of `.tmp/`
- `~/.openclaw/secrets.json`

## Why These Exclusions Exist

- The image corpus is the largest asset and should be backed up separately on a lower-frequency schedule.
- Audio cache is rebuildable from local OCR text plus macOS `say` and `ffmpeg`.
- `secrets.json` is sensitive and should not be copied into cloud backup by default.

## Output Location

The script auto-detects the first Google Drive desktop sync root under:

- `~/Library/CloudStorage/GoogleDrive-*/<My Drive name>/OpenClaw Backups/French Learning`

Each run writes a timestamped `.tar.gz` archive and keeps the most recent 14 archives by default.

## Manual Validation

Run:

```bash
bash tools/backup_to_google_drive.sh
```

Then confirm a new archive appears inside the Google Drive backup folder.

## Midnight Schedule

LaunchAgent:

- `~/Library/LaunchAgents/ai.openclaw.french-learning-gdrive-backup.plist`

Logs:

- `logs/google-drive-backup.log`
- `logs/google-drive-backup.err.log`

## Separate Recommended Backup

Do a separate lower-frequency backup for:

- `~/Pictures/Duolingo-French-Review`
- `~/.openclaw/secrets.json`
