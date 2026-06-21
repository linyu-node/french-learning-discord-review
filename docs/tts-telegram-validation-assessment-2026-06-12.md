# TTS to Telegram Validation Assessment

Date: 2026-06-12
Task: `FL-20260609-PHASE2-01`
Scope: technical validation only. Do not modify the live `08:00` image-card workflow, `launchd`, or `automation/duolingo-review`.

## 1. Executive conclusion

Current verdict:
- The end-to-end architecture `French text -> TTS -> Telegram voice note` is technically viable in the installed stack.
- Telegram delivery capability is already live and the installed OpenClaw stack explicitly supports Telegram voice-note sends.
- The bundled Azure Speech plugin is installed and enabled, but it is not yet locally ready for a real run because no Azure Speech credential evidence was found.
- Based on Microsoft official documentation, Azure French neural voices are suitable for learning-oriented playback, but a short human ear test is still needed before calling the voice choice final.

Practical conclusion:
- Phase 2 can proceed without Azure Speech.
- The accepted MVP path is local `Thomas (Enhanced)` plus `ffmpeg` plus Telegram Ogg/Opus voice note delivery.
- Azure-backed TTS is now an optional later upgrade, not a prerequisite.

## 2. What is already present

### 2.1 Telegram delivery path is already operational

Facts:
- The current live card sender already sends media to Telegram.
- Current live automation config targets a Telegram direct-user destination.
- `openclaw.json` has `channels.telegram.enabled = true`.
- Telegram bot token is resolved via `secrets.json`.

Evidence:
- local automation config at `~/.openclaw/workspace/automation/duolingo-review/config.json`
- local OpenClaw config at `~/.openclaw/openclaw.json`

### 2.2 Azure Speech plugin is installed

Facts:
- `plugins/installs.json` lists bundled plugin `azure-speech`.
- The plugin is enabled.
- The manifest description explicitly says it supports MP3, native Ogg/Opus voice notes, and PCM telephony.

Evidence:
- local plugin install registry at `~/.openclaw/plugins/installs.json`
- [azure-speech manifest](/opt/homebrew/lib/node_modules/openclaw/dist/extensions/azure-speech/openclaw.plugin.json:1)

## 3. Azure Speech plugin readiness

### 3.1 Can the Azure Speech plugin be used in principle?

Yes.

Why:
- The plugin is installed and enabled.
- Its manifest exposes provider ids `azure-speech` and `azure`.
- Its config schema supports `apiKey`, `region`, `voice`, `lang`, `outputFormat`, and `voiceNoteOutputFormat`.
- The documented default voice-note format is Ogg/Opus, which matches Telegram voice-note expectations well.

Evidence:
- [azure-speech manifest](/opt/homebrew/lib/node_modules/openclaw/dist/extensions/azure-speech/openclaw.plugin.json:1)
- local OpenClaw TTS docs at `~/.openclaw/node_modules/openclaw/docs/tools/tts.md`

### 3.2 Are usable credentials already present?

No evidence found.

Checked locations:
- `openclaw.json`
- `secrets.json`
- `service-env/ai.openclaw.gateway.env`
- current process environment

Findings:
- Telegram bot token path exists in `secrets.json`.
- No `AZURE_SPEECH_KEY`, `AZURE_SPEECH_API_KEY`, `SPEECH_KEY`, `AZURE_SPEECH_REGION`, or `SPEECH_REGION` evidence was found.
- No nested `azure-speech` or `azure` secret block was found in `secrets.json`.
- `openclaw.json` currently has no `messages.tts` block configured.

Evidence:
- local OpenClaw config at `~/.openclaw/openclaw.json`
- [azure-speech manifest](/opt/homebrew/lib/node_modules/openclaw/dist/extensions/azure-speech/openclaw.plugin.json:8)
- local gateway env at `~/.openclaw/service-env/ai.openclaw.gateway.env`

Conclusion:
- Azure Speech is installed but not locally configured for immediate use.
- The current blocker is credential/config availability, not transport or plugin installation.

## 4. Minimal Telegram voice-message send flow

### 4.1 Smallest transport path

The smallest future send path is:

1. Produce a local audio file in Ogg/Opus format.
2. Send it to Telegram with `asVoice: true`.

The installed Telegram docs show this exact pattern:

```json5
{
  action: "send",
  channel: "telegram",
  to: "123456789",
  media: "https://example.com/voice.ogg",
  asVoice: true
}
```

Evidence:
- local Telegram channel docs at `~/.openclaw/node_modules/openclaw/docs/channels/telegram.md`

### 4.2 Minimal OpenClaw-native interpretation

For this project, the real minimal send flow is:

1. Choose a French text string.
2. Synthesize local audio with a TTS provider.
3. Send the resulting `.ogg` or `.opus` file with Telegram `asVoice: true`.

This does not require:
- touching the 08:00 sender
- changing `launchd`
- changing `automation/duolingo-review`
- wiring callback buttons yet

## 5. French pronunciation quality for learning use

### 5.1 What the official docs support

Microsoft documentation says:
- Azure Speech standard neural voices are available in 100+ languages and locales.
- Text to speech uses deep neural networks and aims for human-like output with clear articulation.
- French locales are supported, including `fr-FR` and `fr-CA`.
- The language support table lists multiple French voices, including standard French voices and some French HD voices.
- SSML can adjust rate, pitch, pauses, and pronunciation behavior.

Evidence:
- Microsoft says neural voices are available in 100+ languages/locales and are highly natural: <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/text-to-speech>
- Microsoft lists French locales and voices in Azure Speech language support: <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support>
- Microsoft documents SSML pronunciation controls: <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-synthesis-markup-pronunciation>

### 5.2 Product judgment

Inference from the official docs:
- Azure French neural voices are strong enough to justify a learning-use prototype.
- This is especially true for short Duolingo-style phrases and sentences.
- The remaining unknown is not baseline intelligibility, but voice preference:
  - `fr-FR` vs `fr-CA`
  - male vs female
  - whether some liaison or rhythm patterns feel natural enough for this specific learning workflow

Recommendation:
- Start with a France French voice for this project's default prototype, unless the corpus is intentionally Canada French.
- A likely first-pass candidate is `fr-FR-DeniseNeural` or another `fr-FR` standard neural voice available in the target Azure region.
- Keep one alternate `fr-FR` voice ready for A/B listening.

## 6. Minimal prototype design

Goal:
- Validate `French text -> TTS -> Telegram voice note` once, manually, without integration.

### 6.1 Prototype boundary

Do:
- use one fixed French sentence from the validated corpus
- synthesize one voice-note audio file
- send one Telegram voice note to the existing direct target
- inspect whether the output sounds suitable for study use

Do not:
- change the live 08:00 workflow
- add buttons
- change `launchd`
- modify `automation/duolingo-review`
- require any OCR rerun

### 6.2 Recommended prototype path

Preferred path if Azure credentials are provided:

1. Temporary TTS config or one-shot provider selection:
   - provider: `azure-speech`
   - lang: `fr-FR`
   - voice: a France French neural voice
   - voice-note format: `ogg-24khz-16bit-mono-opus`
2. Input one short French sentence from the corpus.
3. Generate local Ogg/Opus output.
4. Send to Telegram with `asVoice: true`.
5. Listen and score:
   - intelligibility
   - naturalness
   - usefulness for repetition/shadowing

### 6.3 Fallback path

If the immediate goal is to validate only the Telegram voice-note transport before Azure credentials exist:

1. Use another installed no-key or already-configured TTS provider only as a transport smoke test.
2. Still send as Telegram voice note.

Important:
- This fallback validates transport only.
- It does not validate the Azure path itself.

## 7. Suggested acceptance criteria

Prototype passes if:
- one French text string can be turned into one audio artifact without touching the live card sender
- Telegram receives it as a voice note, not a generic file
- pronunciation is understandable and natural enough for short-form study playback
- the process can be described as a small manual or CLI flow that does not depend on a long-lived Codex session

Prototype is blocked if:
- Azure credentials remain unavailable
- the chosen voice does not sound acceptable for learner use
- Telegram receives only a generic attachment instead of a voice note

## 8. Recommended next action

The next concrete step should be:
- obtain or confirm Azure Speech credentials
- then run one manual one-shot prototype with a fixed French sentence and Telegram `asVoice: true`

That is the smallest validation step that answers the remaining product question without touching the live 08:00 system.
