# Credential Audit 2026-06

Date: 2026-06-19
Scope: French Learning close-out audit
Purpose: confirm how production credentials survive restart, whether schedulers can use them, and what blocks unattended execution.

## Summary

Current confirmed credential paths:

- Telegram bot tokens: persisted via OpenClaw `SecretRef` -> `~/.openclaw/secrets.json`
- Gateway auth token: persisted via OpenClaw `SecretRef` -> `~/.openclaw/secrets.json`
- OpenAI OAuth: persisted in OpenClaw auth state on the gateway host
- Discord bot token for French Learning: now persisted via OpenClaw `SecretRef` -> `~/.openclaw/secrets.json`

Current French Learning Discord conclusion:

- Discord sender works in manual tests
- `DISCORD_BOT_TOKEN` no longer needs shell export for French Learning review sends
- the launchd scheduler can use the same persisted token after restart
- the formal workflow is `python3 tools/one_card_voice_wrapper.py send-discord-review`
- the sender path is the Discord Bot HTTP API in `tools/one_card_voice_wrapper.py`, not OpenClaw `message send` multi-attachment delivery and not the earlier Chrome prototype path

## Audit Scope

Checked only:

- `~/.zshrc`
- `~/.zprofile`
- `~/.openclaw/service-env/`
- `~/Library/LaunchAgents/`
- `~/.openclaw/secrets.json`
- `~/.openclaw/openclaw.json`

Out of scope:

- other shells
- Keychain
- other secret managers
- external systems

## Credential Matrix

### Telegram

Source:
- OpenClaw channel credential

Storage location:
- `~/.openclaw/secrets.json`
- referenced from `~/.openclaw/openclaw.json`

Persistence:
- yes

Scheduler-usable:
- yes

How scheduler gets it:
- French Learning Telegram launchd job runs `send_duolingo_review.py`
- that script calls `openclaw.mjs message send`
- OpenClaw resolves Telegram bot token from configured `SecretRef`

Rebuild path:
- restore `~/.openclaw/openclaw.json`
- restore `~/.openclaw/secrets.json`
- restore OpenClaw state directory

Recovery confidence:
- high

### Discord

Source:
- OpenClaw channel-style secret for French Learning sender

Storage location:
- `~/.openclaw/secrets.json`
- referenced from `~/.openclaw/openclaw.json`

Persistence:
- yes

Scheduler-usable:
- yes

How scheduler gets it:
- `tools/one_card_voice_wrapper.py` first checks `DISCORD_BOT_TOKEN`
- if missing, it falls back to OpenClaw `SecretRef` config in this order:
  - `channels.discord.accounts.default.token`
  - `channels.discord.accounts.default.botToken`
- the resolved token is read from `~/.openclaw/secrets.json`

Rebuild path:
- restore `~/.openclaw/openclaw.json`
- restore `~/.openclaw/secrets.json`
- restore French Learning workspace

Recovery confidence:
- high

Notes:
- Discord sender no longer depends on one-off shell export
- channel id is stored separately in `state/discord-review/config.json`
- real env-free validation passed on 2026-06-19 after `unset DISCORD_BOT_TOKEN`
- run log: `state/discord-review/runs/20260619T135811.json`
- image message id: `1517528932469969056`
- audio message id: `1517528935548584038`

### OpenAI

Source:
- OpenClaw auth profile using OAuth

Storage location:
- OpenClaw auth state on the gateway host
- profile metadata in config; runtime auth state in OpenClaw state store

Persistence:
- yes

Scheduler-usable:
- yes for OpenClaw-managed model access

Rebuild path:
- migrate full OpenClaw state directory, not only config

Recovery confidence:
- medium to high

### Azure TTS

Source:
- not confirmed in this close-out audit

Storage location:
- not confirmed in this close-out audit

Persistence:
- unknown

Scheduler-usable:
- unknown

Rebuild path:
- unknown

Recovery confidence:
- unknown

## Findings

### 1. Telegram and Discord now use the same credential pattern

Both production senders now survive restart through OpenClaw-managed persisted secrets rather than shell-only env vars.

### 2. Discord production blocker is closed

The remaining blocker was token persistence.

That blocker is now resolved by:

- adding Discord token storage under `~/.openclaw/secrets.json`
- wiring `~/.openclaw/openclaw.json` to the Discord token via `SecretRef`
- teaching the French Learning Discord sender to fall back to that `SecretRef`

### 3. Scheduler can now run unattended

Because both token and channel configuration are now persisted, the launchd job no longer depends on an interactive shell session.

## Production Readiness Verdict

Telegram daily review:
- production credential path exists

Discord daily review:
- production credential path exists

Result:
- French Learning Discord review is now ready for unattended launchd scheduling

## Failure Modes

### Discord 403

First check:
- token validity

### Discord 404

First check:
- `channel_id`

### No audio found

First check:
- cached `.ogg` exists for selected cards

Action:
- rebuild or prewarm cache before production runs

### Launchd not firing

Check:
- `launchctl list`
- plist loaded state
- stdout/stderr logs
- working directory
- PATH

### Token lookup drift after OpenClaw migration

Check:
- `read_discord_token()` in `tools/one_card_voice_wrapper.py`
- `state/discord-review/config.json`
