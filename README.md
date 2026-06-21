# French Learning Discord Review

Local-first study automation for turning image cards into a scheduled Discord review feed.

This project grew out of a personal French-learning workflow based on Duolingo review screenshots, but the pattern is reusable:

- pick review cards from a local image corpus
- avoid short-term repeats
- read text from a prebuilt local OCR index
- generate or reuse local speech audio
- send `image -> matching .ogg` into Discord
- back up the workflow state to Google Drive

## Start Here

If you only want the current main path, start with these:

- [README.md](./README.md)
- [docs/recovery-guide-discord-daily-review.md](./docs/recovery-guide-discord-daily-review.md)
- [tools/one_card_voice_wrapper.py](./tools/one_card_voice_wrapper.py)

## Why This Exists

Telegram was fine for image delivery, but the tested study flow kept auto-playing the next audio item. Discord behaved better for this specific `image + separate audio attachment` review pattern, so the workflow moved daily audio-backed review to Discord while keeping selection and state management simple.

## Current System

- card selection is random with recent-history exclusion
- Discord selection now matches the Telegram-style selection rule
- Discord repeat-avoidance state is isolated from Telegram state
- each selected card is checked against a local OCR index
- if a selected card has unusable OCR text, it is skipped and replaced from the remaining pool
- audio is generated locally with macOS `say` and transcoded locally with `ffmpeg`
- the daily Discord command sends one image followed by its matching `.ogg`

## Main Architecture

Treat this as the current production-shaped path:

- entrypoint: `python3 tools/one_card_voice_wrapper.py send-discord-review`
- source of truth for current recovery and operations: `docs/recovery-guide-discord-daily-review.md`
- active Discord state shape: `state/discord-review/`
- scheduler shape: macOS `launchd` with separate review and backup jobs
- transport: Discord Bot HTTP API implemented directly in `tools/one_card_voice_wrapper.py`

## Historical Material

The repo still contains older exploration that is useful for provenance, but not for understanding the current system:

- early Telegram voice and callback experiments under `state/voice-wrapper-one-card/`
- prototype-only Discord planning under `state/discord-prototype/`
- the older Chrome authenticated-session Discord prototype documented in the 2026-06-14 and 2026-06-15 reports

If a document conflicts with the recovery guide plus the current `send-discord-review` command, treat the recovery guide and current code as canonical.

## Repository Layout

- [tools/one_card_voice_wrapper.py](./tools/one_card_voice_wrapper.py): main workflow script
- [tools/backup_to_google_drive.sh](./tools/backup_to_google_drive.sh): daily Google Drive backup script
- [docs/recovery-guide-discord-daily-review.md](./docs/recovery-guide-discord-daily-review.md): recovery and failure triage
- [docs/google-drive-backup-guide.md](./docs/google-drive-backup-guide.md): backup scope and schedule
- [docs/README.md](./docs/README.md): broader design and validation notes
- [state/discord-review/config.example.json](./state/discord-review/config.example.json): local config shape
- [state/discord-review/README.md](./state/discord-review/README.md): Discord state directory intent
- [examples/launchd/](./examples/launchd): example launchd jobs for review delivery and backup

## Requirements

- macOS
- `python3`
- `ffmpeg`
- `ffprobe`
- a local image corpus
- a prebuilt local OCR index
- a Discord bot token stored outside the repo
- Google Drive desktop app if you want the included cloud-backup flow

## Quick Start

1. Prepare a local image corpus.
2. Build or supply a local OCR index matching those images.
3. Copy `state/discord-review/config.example.json` to a local `config.json` beside it.
4. Export `DISCORD_BOT_TOKEN` or wire your token through your local secret system.
5. If your OpenClaw automation lives somewhere non-default, override paths with `FRENCH_LEARNING_WORKSPACE`, `DUOLINGO_REVIEW_AUTOMATION_DIR`, `DUOLINGO_REVIEW_AUTOMATION_CONFIG`, or `DUOLINGO_REVIEW_AUTOMATION_STATE`.
6. Run a dry run:

```bash
python3 tools/one_card_voice_wrapper.py send-discord-review --dry-run --count 10
```

7. Run a real send:

```bash
python3 tools/one_card_voice_wrapper.py send-discord-review --count 10
```

## Scheduling

The production shape in this workspace uses macOS `launchd`:

- one morning job for Discord review delivery
- one midnight job for Google Drive backup

The checked-in docs describe the workflow, but local machine plist files, tokens, and active state stay out of the repo.

## Security And Privacy

This repo intentionally excludes:

- real Discord channel IDs and live machine config
- secrets and tokens
- personal run history
- local logs
- OCR scratch directories
- large local image corpora
- generated audio cache

If you adapt this project, keep those boundaries.

## Notes For Reuse

Although this repo comes from a Duolingo-based workflow, the same pattern can be used for:

- language flashcards
- screenshot-based study decks
- textbook sentence cards
- any local image set with stable OCR text

## Related Docs

- [Docs Index](./docs/README.md)
- [Recovery Guide: Discord Daily Review](./docs/recovery-guide-discord-daily-review.md)
- [Google Drive Backup Guide](./docs/google-drive-backup-guide.md)
