# Discord French Learning Prototype v2 Design 2026-06-14

Date: 2026-06-14
Task: `TASK-NEXT-DISCORD-FRENCH-LEARNING-PROTOTYPE-V2-PLAN-01`
Status: planning

## Goal

Design a Discord-based French Learning prototype that can run in parallel with the existing Telegram production flow, so Discord can be tested as a study surface without changing or risking the live Telegram pipeline.

## Non-goals

- no production cutover
- no Telegram production changes
- no launchd changes
- no migration of the existing 08:00 Telegram sender
- no new OCR architecture
- no second TTS system
- no long-term dual-production commitment yet

## Why v2 exists

Telegram has already been validated to fail the study requirement because sequential audio items auto-play.

Discord has now passed the narrow real-client audio behavior prototype on both desktop and mobile. The next step is not migration. The next step is to build a bounded parallel test pipeline that answers:

1. Can the current wrapper and cache outputs be delivered to Discord reliably?
2. Can Discord support repeated daily or on-demand study runs without touching Telegram production?
3. Is the operational shape simple enough to justify a later production candidate?

## Design principles

- preserve the existing Telegram production path exactly as it is
- reuse the existing wrapper-owned image selection and audio cache where possible
- keep Discord transport isolated behind a separate sender interface
- allow manual or explicit test-run triggering first
- keep state separate enough that Discord experiments cannot corrupt Telegram history

## Proposed architecture

### 1. Existing production path stays primary

Leave these assets unchanged:

- `~/.openclaw/workspace/automation/duolingo-review`
- Telegram production schedule
- Telegram target configuration
- current Telegram callback flow

### 2. New Discord prototype wrapper path

Create a separate prototype runner that consumes:

- selected card image paths
- existing cached `.ogg` audio paths
- Discord test destination config

It should send:

- image message
- matching audio message
- repeated for N cards

### 3. Shared components

Safe to reuse:

- image corpus
- random-card selection logic
- short-term repeat avoidance logic if copied read-only
- existing TTS cache outputs
- existing one-card or batch wrapper helpers that resolve image-plus-audio artifacts

Should stay isolated:

- Telegram send routines
- Telegram callback state
- Telegram message ids
- live Telegram sent-history state

## Minimal pipeline shape

### Input

- source image directory
- selection count, likely `3` for prototype runs before trying `10`
- existing cache directory under `state/audio-cache/`

### Processing

1. choose cards
2. resolve cached audio for each card
3. fail fast if a card has no cached audio in prototype mode
4. package artifact list as `[{image, audio, text?, card_id}]`

### Output

Send to one dedicated Discord test surface:

- preferred first option: one private guild text channel
- fallback: DM only if policy and routing are simpler later

### Triggering

Prototype triggers should be explicit and isolated:

- manual CLI invocation
- optionally a separate wrapper command
- later, if wanted, a separate Discord-only cron or explicit user-triggered test run

Not allowed in v2 planning scope:

- replacing Telegram's 08:00 job
- sharing one scheduler entry for both channels

## Proposed transport boundary

Introduce a transport abstraction in the prototype layer only:

- `telegram`
- `discord`

The wrapper should produce a normalized batch artifact, then hand off to one sender.

Example shape:

```text
select cards -> resolve cached audio -> build artifact batch -> send via discord sender
```

This keeps the future decision open without forcing a rewrite now.

## State strategy

### Keep separate prototype state

Suggested new state area:

- `state/discord-prototype/`

Possible files:

- `runs.jsonl`
- `config.example.json`
- `recent_sent.json`

Purpose:

- track Discord-only test runs
- avoid polluting Telegram's existing send history
- allow later comparison of repeated-card behavior on Discord

### Cache strategy

Do not duplicate audio cache generation.

Reuse:

- `state/audio-cache/one-card-voice-wrapper-v1/...`

This is one of the strongest reasons Discord is feasible without major architectural cost.

## Validation plan

### Phase A: sender hardening

Validate:

- stable Discord test destination
- repeatable image send
- repeatable `.ogg` send
- logging of message ids and send durations

Success means:

- three consecutive runs succeed without manual browser intervention

### Phase B: wrapper integration

Validate:

- wrapper can prepare a Discord artifact batch from existing local assets
- missing-cache behavior is explicit and safe
- Discord run state is recorded separately

Success means:

- one command can send a bounded Discord study batch end-to-end

### Phase C: repeated study-run UX

Validate:

- a `3-card` run
- a `10-card` run
- desktop and mobile spot checks still feel natural

Success means:

- Discord still preserves readable images and isolated audio playback at the larger batch size

## Risks

- Discord auth and bot-token setup may remain operationally fussier than Telegram
- a bot-based path may need MFA-aware setup outside the runtime sender path
- Discord attachment UX is good enough now, but larger batches still need confirmation
- dual-channel support increases complexity if this later becomes more than a prototype

## Recommended implementation boundary

Worth building next:

1. a dedicated Discord prototype sender
2. a prototype-only batch command
3. separate Discord prototype state
4. logging and run report output

Not worth building yet:

1. Discord callback interactions
2. Discord-specific OCR or TTS
3. scheduler integration with the live Telegram job
4. generalized multi-platform production abstraction

## Decision

Recommended next action:

- proceed with a bounded `Discord French Learning Prototype v2` implementation plan
- keep it manual or explicitly triggered at first
- treat it as a parallel experiment only
- do not alter Telegram production until Discord proves operationally simpler and UX-superior across repeated runs
