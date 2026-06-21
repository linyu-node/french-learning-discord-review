# Recovery Guide: Discord Daily Review

## Scope

This guide restores the French Learning Discord daily review path:

- card selection
- OCR index lookup
- local `.ogg` generation or reuse
- Discord image send
- Discord audio send
- Discord-only run history

It does not rebuild OCR or redesign the pipeline.

Formal workflow:

- `python3 tools/one_card_voice_wrapper.py send-discord-review`

Transport:

- Discord Bot HTTP API from `tools/one_card_voice_wrapper.py`
- not OpenClaw `message send` multi-attachment delivery
- not the earlier Chrome authenticated-session prototype

## Required Assets

- French Learning workspace
- image corpus at `~/Pictures/Duolingo-French-Review`
- OpenClaw config at `~/.openclaw/openclaw.json`
- OpenClaw secrets at `~/.openclaw/secrets.json`
- launchd plist at `~/Library/LaunchAgents/ai.openclaw.french-learning-discord-review.plist`

## Restore Procedure

1. Restore the workspace.
2. Restore the image source folder.
3. Restore `~/.openclaw/openclaw.json`.
4. Restore `~/.openclaw/secrets.json`.
5. Confirm `state/discord-review/config.json` contains the correct Discord `channel_id`.
6. Load the launch agent.
7. Run one manual validation send.
8. Confirm the next scheduled run appears in `launchctl`.

## Validation Checklist

- `state/discord-review/config.json` exists
- Discord token exists in `~/.openclaw/secrets.json`
- Discord SecretRef exists in `~/.openclaw/openclaw.json`
- OCR index exists at `.tmp/openclaw-spikes/index-builder-c1/full-index-dry-run.jsonl`
- local `say`, `ffmpeg`, and `ffprobe` are available
- one-card send passes
- ten-card send passes
- `state/discord-review/recent-sent.json` updates
- `state/discord-review/runs/` receives a new run log

Known token lookup order:

1. `DISCORD_BOT_TOKEN`
2. `channels.discord.accounts.default.token`
3. `channels.discord.accounts.default.botToken`

## Current Selection And Audio Behavior

- Discord now selects cards with the same random-plus-recent-exclusion rule as Telegram.
- Discord recent exclusion remains isolated in `state/discord-review/recent-sent.json`; it does not share Telegram sent history.
- After selection, the wrapper reads the existing local OCR index for each chosen card.
- If a chosen card has no usable OCR entry, the wrapper skips it and refills from the remaining selection pool until it prepares the requested count or runs out of candidates.
- For each prepared card, the wrapper either reuses an existing local `.ogg` cache entry or generates one locally with macOS `say`, then transcodes it with `ffmpeg`.
- Discord run logs now record `selection_summary` and `skipped_candidates` so refill behavior is visible after the run.

## Failure Modes

### Discord 403

Likely cause:
- invalid or revoked bot token

First action:
- check Discord token in `~/.openclaw/secrets.json`

### Discord 404

Likely cause:
- wrong `channel_id`

First action:
- check `state/discord-review/config.json`

### Discord token not found after credential migration

Likely cause:
- `read_discord_token()` no longer matches the active OpenClaw `SecretRef` structure

First action:
- inspect `read_discord_token()` in `tools/one_card_voice_wrapper.py`
- then check `state/discord-review/config.json`

### OCR index missing

Likely cause:
- OCR index file was not restored

First action:
- restore `.tmp/openclaw-spikes/index-builder-c1/full-index-dry-run.jsonl`

### Card skipped during preparation

Likely cause:
- selected card has missing index entry
- selected card OCR status is not usable
- selected card extracted text is empty

First action:
- inspect `skipped_candidates` in the latest Discord run log
- allow refill behavior to replace the skipped card unless the pool is exhausted

### Local audio generation failed

Likely cause:
- macOS `say` failed
- `ffmpeg` failed
- `ffprobe` failed

First action:
- run a manual `send-discord-review --dry-run --count 1`
- confirm `say`, `ffmpeg`, and `ffprobe` resolve in the current environment

### Launchd not firing

Likely cause:
- launch agent not loaded or plist path changed

First action:
- run `launchctl list | rg french-learning-discord-review`

### Python path mismatch

Likely cause:
- launchd PATH does not resolve `python3`

First action:
- inspect `~/Library/LaunchAgents/ai.openclaw.french-learning-discord-review.plist`

### Image corpus missing

Likely cause:
- source folder not restored

First action:
- verify `~/Pictures/Duolingo-French-Review`

## Triage Order

1. Confirm launch agent is loaded
2. Confirm token exists
3. Confirm channel id is correct
4. Confirm image folder exists
5. Confirm OCR index exists
6. Confirm local audio tools work
7. Check the latest run log

## Known Good Baseline

- Discord sender hotfix validated on 2026-06-17
- SecretRef token persistence validated on 2026-06-19
- config-based channel resolution validated on 2026-06-19
- env-free token lookup validation passed on 2026-06-19 with `unset DISCORD_BOT_TOKEN`
- run log `state/discord-review/runs/20260619T135811.json` recorded image message `1517528932469969056` and audio message `1517528935548584038`
- real ten-card batch validated on 2026-06-19
- dedicated launchd schedule set to 07:30 on 2026-06-19
- selection behavior changed on 2026-06-20: Discord now matches Telegram-style random selection with Discord-only recent exclusion, then generates or reuses local `.ogg` after selection
- real ten-card batch with the new selection behavior validated on 2026-06-20 in run log `state/discord-review/runs/20260620T025005.json`
