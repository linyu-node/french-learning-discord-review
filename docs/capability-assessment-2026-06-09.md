# Capability Assessment

Date: 2026-06-09
Scope: French-learning phase 1 planning only

## Current Baseline

Facts:
- Existing Duolingo review automation already works locally.
- Current config points to `~/Pictures/Duolingo-French-Review`.
- Current config uses `daily_count = 10` and `recent_limit = 60`.
- Current history file and log file both exist and show real prior sends.
- Telegram channel is enabled in `openclaw.json`.

## Installed Capability Inventory

### Existing Duolingo Review Capability

- Present now: yes
- Evidence:
  - `~/.openclaw/workspace/automation/duolingo-review/send_duolingo_review.py`
  - `~/.openclaw/workspace/automation/duolingo-review/config.json`
  - `~/.openclaw/workspace/automation/duolingo-review/state.json`
  - `~/Library/LaunchAgents/ai.openclaw.duolingo-french-review.plist`

Verdict:
- The first-version functional requirement is already substantially implemented in the existing automation.

### TTS Capability

- Azure Speech plugin installed: yes
- Evidence:
  - `plugins/installs.json` lists bundled plugin `azure-speech`
  - manifest path: `/opt/homebrew/lib/node_modules/openclaw/dist/extensions/azure-speech/openclaw.plugin.json`
  - manifest description explicitly says: Azure AI Speech text-to-speech with MP3, native Ogg/Opus voice notes, and PCM telephony

Credential/config status:
- No Azure Speech config or credential evidence was found in:
  - `~/.openclaw/openclaw.json`
  - `~/.openclaw/secrets.json`
  - `~/.openclaw/service-env`

Verdict:
- TTS capability is installed at the platform level, but it should not be treated as directly usable yet because current credential/config evidence was not found.

### Telegram Voice Message Support

- Telegram plugin installed and enabled: yes
- Evidence:
  - `plugins/installs.json` lists bundled plugin `telegram`
  - `openclaw.json` has `channels.telegram.enabled = true`
  - Telegram type definitions include media fields for `audio`, `voice`, `video_note`, `document`, and `photo`

Verdict:
- Telegram media support is broad enough that voice-message delivery appears supported by the installed stack.
- This is a capability assessment, not a live end-to-end validation of French voice-note sending.

## Direct Answers To The Requested Questions

### 1. 是否已有可直接使用的 TTS 能力

Answer:
- Partially.
- Installed TTS provider capability exists.
- But based on current local evidence, Azure Speech credentials/config are not yet present, so it should not be called “ready to use right now” without setup.

### 2. 是否支援 Telegram 語音訊息

Answer:
- Likely yes.
- The installed stack explicitly models Telegram `voice` media and Azure Speech explicitly mentions native Ogg/Opus voice notes.
- However, this has not been exercised in the current phase.

### 3. 未來若加入法語朗讀，是否可直接利用現有插件

Answer:
- Very likely yes.
- The cleanest future path is to use the already installed Azure Speech plugin, configure credentials, choose a French voice, and generate Telegram-compatible voice-note output.
- This future path does not require introducing OCR or a database first.

## Recommendation

- For phase 1, do not touch TTS.
- When phase 2 or later reaches French read-aloud, start with the existing Azure Speech plugin rather than adding another speech stack first.
