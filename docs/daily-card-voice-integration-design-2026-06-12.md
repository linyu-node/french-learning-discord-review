# Daily Card Voice Integration Design

Date: 2026-06-12
Task: `FL-20260609-PHASE2-01`
Scope: design only. Do not modify the live `08:00` production flow yet.

## 1. Goal

Attach the validated local MVP audio pipeline to the existing daily 10-card workflow without rewriting the current sender.

Validated pipeline:

`French text -> Thomas (Enhanced) -> local audio file -> ffmpeg Ogg/Opus -> Telegram asVoice: true`

## 2. Design constraints

- Keep the current `08:00` production sender unchanged for now.
- Do not modify `launchd` in this step.
- Do not modify `automation/duolingo-review` in this step.
- Reuse the completed OCR index instead of rerunning OCR daily.
- Treat Azure Speech as a future quality upgrade, not a current dependency.

## 3. Proposed runtime shape

Future daily runtime shape:

1. existing daily card job selects 10 image paths
2. wrapper layer receives the same 10 image paths
3. wrapper looks up each image in OCR index
4. wrapper extracts the French text
5. wrapper checks local audio cache
6. cache hit:
   - reuse existing Ogg/Opus voice file
7. cache miss:
   - synthesize with `Thomas (Enhanced)`
   - transcode with `ffmpeg` to Ogg/Opus
   - store in cache
8. wrapper sends Telegram voice note on demand or by future product rule

## 4. Recommended ownership split

Existing production sender continues to own:
- schedule
- image selection
- current photo send behavior
- existing state continuity

Wrapper-owned voice layer should own:
- OCR index lookup
- text normalization for TTS
- local voice synthesis
- ffmpeg transcode
- audio cache
- Telegram voice-note send

This keeps the risky media-generation logic out of the current production sender.

## 5. Data inputs

Required inputs per card:
- image path
- OCR index entry
- extracted French text

Optional useful metadata:
- card id
- image fingerprint
- OCR confidence
- source text normalization version

## 6. Audio cache design

### 6.1 Cache key

Do not key only by raw sentence text.

Recommended cache key components:
- image identity or stable card id
- normalized French text hash
- voice id
- speech rate
- synthesis pipeline version

Example key idea:

`<card_id>__<text_hash>__thomas-enhanced__r150__v1`

Why:
- avoids reusing stale audio after OCR text fixes
- avoids collisions if the same sentence appears on multiple cards
- allows future migration to a new voice or rate without corrupt reuse

### 6.2 Cache payload

Store:
- source image path
- normalized French text
- voice name
- rate
- source audio path
- Ogg/Opus path
- generation timestamp
- pipeline version

## 7. Text normalization rules before TTS

Before synthesis:
- preserve accents and apostrophes
- preserve punctuation when it improves phrasing
- remove obvious OCR debris if known safe
- avoid feeding Chinese or Duolingo UI strings into TTS

This layer should remain lightweight and deterministic.

## 8. Send model options

There are two product models:

### Option A: on-demand voice

Flow:
- user receives the normal daily card image
- later taps a future voice action
- wrapper looks up text and sends the cached or newly generated voice note

Pros:
- lower daily send volume
- no extra unsolicited audio clutter
- easiest product fit with the current card-first workflow

### Option B: proactive paired send

Flow:
- each card send is followed by a voice note automatically

Pros:
- simplest implementation model

Cons:
- doubles or nearly doubles daily message volume
- noisier user experience
- higher chance of feeling spammy

Recommendation:
- prefer **Option A** for the eventual product

## 9. Integration boundary recommendation

Best first implementation boundary:
- leave `send_duolingo_review.py` unchanged
- add a separate wrapper-owned script or service that can accept selected image paths and produce voice notes

Future integration choices:

1. read the 10 selected cards from the existing sender state or a thin handoff artifact
2. or factor card selection into a shared library later, once production changes are allowed

For now, do not couple the voice path directly into the current sender code.

## 10. Required dependency set

Required for the local MVP path:
- macOS `say`
- `Thomas (Enhanced)` voice installed
- `ffmpeg`
- OCR index output
- Telegram send path with `asVoice: true`

Not required for MVP:
- Azure Speech
- database
- OCR rerun during daily send

## 11. Failure handling

If OCR text lookup fails:
- skip voice generation for that card
- do not block the image-card flow

If synthesis fails:
- skip voice send for that card
- keep image-card flow intact

If ffmpeg transcode fails:
- do not send raw `.m4a` as fallback voice note
- mark cache generation failed
- keep image-card flow intact

If Telegram voice send fails:
- do not impact the image sender
- record failure separately for retry or diagnosis

## 12. Recommended next implementation step

When production changes are allowed, the safest first implementation is:

1. build a wrapper-owned CLI that takes one image path
2. resolve OCR text from index
3. generate or reuse cached Ogg/Opus
4. send one Telegram voice note

After that works, extend it to a 10-card batch companion for the daily flow.
