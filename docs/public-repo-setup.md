# Public Repo Setup Notes

This repository is meant to share the workflow design and implementation without exposing live machine state.

## Local-Only Files

Do not commit:

- `state/discord-review/config.json`
- `state/discord-review/recent-sent.json`
- `state/discord-review/runs/`
- `logs/`
- `memory/`
- `.tmp/`
- `state/audio-cache/`
- any token or secret file
- the source image corpus

## Minimum Local Setup

1. Place your image corpus somewhere local.
2. Build or copy in a matching OCR index.
3. Create `state/discord-review/config.json` from the example file.
4. Provide a Discord bot token locally.
5. Confirm `say`, `ffmpeg`, and `ffprobe` work on your Mac.
6. Run a dry run before scheduling.

## Suggested GitHub Presentation

- public repository for code, examples, and docs
- screenshots or sample diagrams only if you are comfortable sharing them
- no real study corpus
- no live Discord metadata

## Suggested Follow-Up Files

If you want to make the repo even more reusable later, add:

- a sample launchd plist under `examples/`
- a short `LICENSE`
- a tiny mock OCR index for demonstration
