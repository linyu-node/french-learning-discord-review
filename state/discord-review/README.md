# Discord Review State

This directory powers the Discord Daily Review Pipeline v1.

Rules:

- keep Discord run state here only
- do not write into Telegram production state
- do not store Discord tokens here
- keep scheduler configuration outside repo state; launchd owns the schedule

Files:

- `config.example.json`: local config shape
- `config.json`: active local machine config for channel id and batch defaults
- `recent-sent.json`: Discord-only repeat-avoidance state
- `runs/`: per-run logs for manual review batches
