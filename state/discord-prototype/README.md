# Discord Prototype State

This directory is reserved for Discord prototype runs only.

Rules:

- do not write Telegram production message ids here
- do not read or write `~/.openclaw/workspace/automation/duolingo-review/state.json`
- do not store Discord tokens here
- keep all runs manual or explicitly triggered until validation passes

Expected files:

- `config.example.json`: placeholder shape for local Discord prototype config
- `recent-sent.json`: Discord-only recent-send history for repeat avoidance during prototype runs
- `runs/`: per-run records created by the future Discord prototype sender
