# French Learning Architecture Proposal

Date: 2026-06-09
Status: Phase 1 proposal

## Design Intent

Keep the system extremely small and durable.

The first version should behave like an operations wrapper around an image bucket, not like a language-processing stack.

## Proposed Phase-1 Architecture

### 1. Source Layer

- Source folder: `~/Pictures/Duolingo-French-Review`
- Role: canonical screenshot archive
- Handling rule: treat as read-only review source

### 2. Selection Layer

- Baseline implementation already exists in `send_duolingo_review.py`
- Function:
  - scan images recursively
  - randomly select `daily_count` images
  - avoid paths found in the most recent `recent_limit`

### 3. Delivery Layer

- Channel: Telegram
- Delivery method: OpenClaw CLI `message send --channel telegram --target ... --media ...`
- Current behavior: one image per outbound message, optional caption

### 4. History Layer

- Current storage: JSON file at `~/.openclaw/workspace/automation/duolingo-review/state.json`
- Tracks:
  - `recent_sent`
  - `history`
  - `last_run`
  - `last_count`

### 5. Scheduling Layer

- Current scheduler: macOS `launchd`
- Existing plist path: `~/Library/LaunchAgents/ai.openclaw.duolingo-french-review.plist`

## Recommended Ownership Model

Recommended now:
- `french-learning` owns project memory, planning, and future changes
- the existing `automation/duolingo-review` runtime remains the live phase-1 execution path

Reason:
- This avoids resetting send history, avoids schedule churn, and reuses a workflow that is already operational.

## Operational Risks

- If the screenshot folder is moved, current config breaks immediately.
- If send-history is reset, short-term duplicate avoidance degrades.
- If launchd is changed too early, a working daily routine can regress for no real benefit.

## Future Extension Hooks

Possible later additions, intentionally deferred:
- OCR extraction pipeline
- TTS or voice-note generation
- phrase metadata
- spaced-repetition heuristics
- database-backed indexing

These should be added only after the simple image review loop is stably owned by the new agent.
