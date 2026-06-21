# Local TTS to Telegram Voice One-Shot Report

Date: 2026-06-12
Task: `FL-20260609-PHASE2-01`
Goal: validate `French text -> Thomas (Enhanced) -> audio file -> Telegram voice note`

## Constraints respected

- did not modify the existing `08:00` card system
- did not modify `launchd`
- did not modify `automation/duolingo-review`
- did not use Azure Speech

## Prototype design

One-shot path:

1. fixed French text
2. local macOS `say`
3. voice `Thomas (Enhanced)`
4. local source audio file
5. Telegram send with `asVoice: true`

## Test input

Sentence:

`Je voudrais réserver une chambre.`

Synthesis command:

```sh
say -v "Thomas (Enhanced)" -r 150 -o .tmp/one-shot-telegram-voice/thomas-enhanced-one-shot.m4a "Je voudrais réserver une chambre."
```

Generated file:
- [thomas-enhanced-one-shot.m4a](../.tmp/one-shot-telegram-voice/thomas-enhanced-one-shot.m4a)

Observed file facts:
- exists: yes
- size: `86476` bytes
- format: `ISO Media, Apple iTunes ALAC/AAC-LC (.M4A) Audio`

## Incident finding

First attempt used local `.m4a` directly:

- file format: `ISO Media, Apple iTunes ALAC/AAC-LC (.M4A) Audio`
- Telegram send succeeded with message id `946`
- user reported Telegram playback stayed at `0:00`

Conclusion:
- direct local `.m4a` is not a reliable Telegram-playable voice-note format for this MVP path

## Ogg/Opus fix validation

Local source file for the playback fix:
- [thomas-source.caf](../.tmp/voice-note-incident/thomas-source.caf)

Conversion tool:
- Homebrew `ffmpeg` installed locally for this voice-note playback validation

Conversion command:

```sh
ffmpeg -y -i <repo>/.tmp/voice-note-incident/thomas-source.caf -c:a libopus -b:a 64k -vbr on -compression_level 10 -ar 48000 -ac 1 <repo>/.tmp/voice-note-incident/thomas-source-telegram.ogg
```

Converted output:
- [thomas-source-telegram.ogg](../.tmp/voice-note-incident/thomas-source-telegram.ogg)

Observed output facts:
- format: `Ogg data, Opus audio`
- channels: `1`
- sample rate: `48000`
- duration: `1.874521` seconds
- measured bitrate: about `81 kb/s`

## Telegram send

Second send method:
- OpenClaw `message` tool
- channel: `telegram`
- target: project Telegram test target
- media: local `.ogg` Opus file
- `asVoice: true`

Observed result:
- send success: yes
- Telegram message id was returned

## Validation result

Validated successfully:
- French text was synthesized locally with `Thomas (Enhanced)`
- a local source audio file was created
- a stable local Ogg/Opus file was produced with `ffmpeg`
- Telegram accepted the Ogg/Opus send request as a voice-note style send path

Operational conclusion:
- the MVP path `French text -> local Thomas (Enhanced) -> Ogg/Opus -> Telegram voice note` is viable without Azure Speech and without touching the live image-card system

## Remaining note

Telegram-side user validation result:
- test message plays normally
- Telegram displays duration as `0:01`
- actual playback still completes the full sentence

Interpretation:
- playback compatibility is solved
- Telegram duration display appears rounded or truncated for this short clip
- this is acceptable for MVP and does not block the local voice-note path

## Final MVP conclusion

Accepted findings:
- Azure Speech is not a necessary condition for the French Learning MVP audio path
- `Thomas (Enhanced)` is the accepted default local French voice
- `ffmpeg` is a required dependency for reliable Telegram-playable voice notes
- Telegram voice notes must use Ogg/Opus; direct local `.m4a` is not acceptable as the final send format
