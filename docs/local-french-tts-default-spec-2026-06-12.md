# Local French TTS Default Spec

Date: 2026-06-12
Task: `FL-20260609-PHASE2-01`
Status: confirmed default for French Learning MVP

## Default settings

- TTS engine: macOS `say`
- Voice: `Thomas (Enhanced)`
- Locale target: `fr_FR`
- Rate: `150`

User decision:
- `Thomas (Enhanced)` is the preferred voice after direct listening comparison.

## Usage rule

Always specify the voice explicitly.

Do not rely on the macOS default system voice.

Recommended command shape:

```sh
say -v "Thomas (Enhanced)" -r 150 "<French text>"
```

## Text normalization rules

Before synthesis:

- keep French accents and diacritics
- keep apostrophes
- keep standard punctuation
- prefer correct French spelling over ASCII-only fallback

Examples:

- use `café`, not `cafe`
- use `plaît`, not `plait`
- use `Ça va ?`, not `Ca va?`

## Pacing rule

For very short phrases:
- plain output is fine

For short learning sentences:
- use a small pause between clauses when it improves shadowing

Example:

```sh
say -v "Thomas (Enhanced)" -r 150 "Bonjour. [[slnc 250]] Je voudrais un café. [[slnc 300]] S'il vous plaît."
```

## MVP position

This is the preferred local TTS default for French Learning MVP unless a later A/B test clearly shows a better `fr_FR` voice.

## Dependency note

- Telegram-playable voice notes must not be sent from the raw `.m4a` output directly.
- The MVP send path requires a conversion step to Ogg/Opus.
- Current required dependency: `ffmpeg`
