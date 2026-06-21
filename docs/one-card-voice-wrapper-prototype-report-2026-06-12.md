# One-Card Voice Wrapper Prototype Report

Date: 2026-06-12
Task: `FL-20260609-PHASE2-01`
Status: prototype complete

## Goal

Build a wrapper-owned one-card CLI that:

- takes one image path or image id
- reuses the existing OCR index
- extracts French text
- uses `Thomas (Enhanced)` at rate `150`
- generates Telegram-playable Ogg/Opus with `ffmpeg`
- caches the result
- can send a test card and voice note to Telegram

## Constraints respected

- did not modify the existing `08:00` production flow
- did not modify `launchd`
- did not modify `automation/duolingo-review`
- did not rerun OCR or rebuild the full index

## Implemented CLI

Script:
- [one_card_voice_wrapper.py](../tools/one_card_voice_wrapper.py)

Current interface:

```sh
python3 tools/one_card_voice_wrapper.py <image_ref> [--send-telegram] [--send-image] [--print-json]
```

Accepted `image_ref` forms:
- absolute image path
- exact image filename
- numeric image id such as `1`

Defaults:
- OCR index: `.tmp/openclaw-spikes/index-builder-c1/full-index-dry-run.jsonl`
- voice: `Thomas (Enhanced)`
- rate: `150`
- cache root: `state/audio-cache/one-card-voice-wrapper-v1/`
- history: `state/voice-wrapper-one-card/history.jsonl`

## Cache design

Implemented cache key format:

`<image_slug>__<image_hash>__<text_hash>__thomas-enhanced__r150__v1`

This satisfies the required components:
- image identity
- text hash
- voice
- rate
- pipeline version

Example:

`ff-1__e39d7bfcb45e__93839ef5e39f__thomas-enhanced__r150__v1`

Cache payload includes:
- source image path
- normalized French text
- voice
- rate
- source `.caf`
- final `.ogg`
- duration
- pipeline version

## Tested card

Prototype test input:
- image id: `1`
- resolved file: `FF - 1.jpeg`
- OCR text: `Passez-nous la carafe.`

Generated cache artifacts:
- [metadata.json](../state/audio-cache/one-card-voice-wrapper-v1/ff-1__e39d7bfcb45e__93839ef5e39f__thomas-enhanced__r150__v1/metadata.json)
- [source.caf](../state/audio-cache/one-card-voice-wrapper-v1/ff-1__e39d7bfcb45e__93839ef5e39f__thomas-enhanced__r150__v1/source.caf)
- [voice.ogg](../state/audio-cache/one-card-voice-wrapper-v1/ff-1__e39d7bfcb45e__93839ef5e39f__thomas-enhanced__r150__v1/voice.ogg)

Observed audio facts:
- format: Ogg/Opus
- sample rate: `48000`
- channels: `1`
- duration: `1.294708` seconds

## ffmpeg parameters

Current transcode settings:

```sh
ffmpeg -y -i <source.caf> -c:a libopus -b:a 64k -vbr on -compression_level 10 -ar 48000 -ac 1 <voice.ogg>
```

These are the currently validated local MVP parameters for Telegram-playable voice notes.

## Telegram test

Executed with:

```sh
python3 tools/one_card_voice_wrapper.py 1 --send-image --send-telegram --voice-caption "French Learning one-card wrapper prototype" --image-caption "French Learning one-card wrapper test" --print-json
```

Observed result:
- photo message id: `950`
- voice message id: `951`

## Error handling shape

Current behavior:
- unresolved image ref: exit non-zero
- index missing or unusable: exit non-zero
- empty OCR French text: exit non-zero
- `say` failure: exit non-zero
- `ffmpeg` failure: exit non-zero
- Telegram API failure: exit non-zero

History is appended to:
- [history.jsonl](../state/voice-wrapper-one-card/history.jsonl)

## Files changed

Added:
- [one_card_voice_wrapper.py](../tools/one_card_voice_wrapper.py)
- [one-card-voice-wrapper-prototype-report-2026-06-12.md](./one-card-voice-wrapper-prototype-report-2026-06-12.md)

Updated:
- [memory/2026-06-12.md](../memory/2026-06-12.md)
- [state/current-task.json](../state/current-task.json:1)
- [state/project-state.json](../state/project-state.json:1)
- [WORKLIST.md](../WORKLIST.md:1)

Generated prototype state:
- `state/audio-cache/one-card-voice-wrapper-v1/`
- `state/voice-wrapper-one-card/history.jsonl`

## Production impact

Production impact:
- none

Reason:
- no changes were made to the live 08:00 sender
- no changes were made to `launchd`
- no changes were made to `automation/duolingo-review`
- the wrapper prototype uses its own script, cache, and history paths
