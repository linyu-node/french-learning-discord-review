# Azure Speech Credentials Setup Instructions

Date: 2026-06-12
Task: `FL-20260609-PHASE2-01`
Scope: setup planning only. Do not modify the live `08:00` card workflow, `launchd`, or `automation/duolingo-review`.

## 1. Create this Azure resource

Create an **AI Services resource for Speech** in Azure.

Why this one:
- Microsoft’s Azure Speech text-to-speech quickstart says to create an **AI Services resource for Speech**.
- OpenClaw’s installed `azure-speech` plugin expects Azure Speech credentials and region.

Choose a region that supports Azure Speech text-to-speech.

## 2. Values you need to collect

Collect these values from Azure after the Speech resource is created:

- `AZURE_SPEECH_KEY`
- `AZURE_SPEECH_REGION`

Optional but useful for debugging:
- resource endpoint

Important:
- Microsoft says Speech keys are region-scoped, so the key and region must match.

## 3. Where to store them

Recommended for this workspace:
- store the secret key in `~/.openclaw/secrets.json`
- keep the non-secret region either in `secrets.json` too, or in `openclaw.json` later if you want it explicit

Why this is the safest fit here:
- this OpenClaw install already resolves Telegram secrets through `secrets.json`
- it keeps credentials out of repo files and project documents
- it avoids putting long-lived secrets directly into shell history or one-off commands

Less preferred:
- `service-env`

Reason:
- environment-based secrets are workable, but broader in process scope and easier to leak through debugging or service inspection

## 4. How to avoid leaking the key

Do:
- keep the key only in `secrets.json` or another secret store
- reference the key from config; do not paste it into code
- treat logs, screenshots, and copied terminal output as potentially sensitive
- redact the key if you need to share config snippets

Do not:
- hardcode the key in Python, Swift, shell scripts, or markdown
- commit the key into the workspace or any repo file
- echo the key in shell commands that might land in history
- print full config objects after secrets are added

## 5. One-shot test after credentials are ready

Use one fixed French sentence, for example:

`Je voudrais un cafe, s'il vous plait.`

Recommended one-shot flow:

1. Configure OpenClaw TTS temporarily to use:
   - provider: `azure-speech`
   - language: `fr-FR`
   - voice: start with `fr-FR-DeniseNeural`
   - voice-note output format: `ogg-24khz-16bit-mono-opus`
2. Run one manual synthesis for the fixed sentence.
3. Confirm the generated file is Ogg/Opus.
4. Send that file to Telegram as a voice note with `asVoice: true`.
5. Listen to the delivered note on Telegram.

This stays fully outside the existing `08:00` image-card path.

## 6. Success criteria for the one-shot test

The one-shot test passes if all three are true:

- an **Ogg/Opus** voice-note file is generated
- Telegram receives it as a **voice note**, not a generic file attachment
- the French pronunciation is **acceptable for study use**

Practical listening bar:
- clearly intelligible
- natural enough for repetition/shadowing
- no obvious wrong-locale accent if `fr-FR` is the intended target

## 7. Notes for first voice choice

A sensible first pass is:
- `fr-FR-DeniseNeural`

If that sounds off for your use case, A/B test one alternate `fr-FR` voice next.

## Sources

- Microsoft Learn: Azure Speech text-to-speech quickstart
  https://learn.microsoft.com/en-us/azure/ai-services/speech-service/get-started-text-to-speech
- Microsoft Learn: Azure Speech supported regions
  https://learn.microsoft.com/en-us/azure/ai-services/speech-service/regions
- Microsoft Learn: Azure Speech language and voice support
  https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support
- Local Azure Speech plugin manifest
  [openclaw.plugin.json](/opt/homebrew/lib/node_modules/openclaw/dist/extensions/azure-speech/openclaw.plugin.json:1)
