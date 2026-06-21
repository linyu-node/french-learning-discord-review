# Telegram Audio Behavior Spike Report 2026-06-14

Date: 2026-06-14
Task: `TASK-20260614-FRENCH-VIDEO-CARD-SPIKE-01`
Status: complete

## Problem background

French Learning currently wants a simple review flow where each card is immediately followed by its matching audio:

1. card 1
2. audio 1
3. card 2
4. audio 2
5. card 3
6. audio 3

The intent is that the learner can tap the audio directly without pressing a separate read-aloud button and without waiting for real-time TTS generation.

In real Telegram testing, sequential audio messages were added into a playback queue by the client. Starting the first item caused Telegram to continue into the following audio items automatically.

## Validation goal

Confirm whether Telegram Bot API delivery choices can avoid:

- automatic audio continuation
- automatic playback queue construction for sequential study items

## Test set and source data

The Telegram behavior tests on 2026-06-14 used the wrapper-owned cache and test runs recorded under:

- [state/voice-wrapper-one-card/sequential-batch-runs/20260614T055222.json](../state/voice-wrapper-one-card/sequential-batch-runs/20260614T055222.json:1)
- [state/voice-wrapper-one-card/guided-batch-runs/20260614T065017.json](../state/voice-wrapper-one-card/guided-batch-runs/20260614T065017.json:1)
- [memory/2026-06-14.md](../memory/2026-06-14.md:1)

The relevant cached audio source remained:

- `state/audio-cache/one-card-voice-wrapper-v1/.../voice.ogg`

No OCR rerun and no new TTS generation were required for the `document` and `mp4` variants.

## `sendVoice` test result

### Test method

- Delivery order: `photo -> matching voice -> next photo`
- Telegram Bot API method: `sendVoice`
- Wrapper path: sequential batch mode
- Test run id: `20260614T055222`
- Message ids:
  - `1089 -> 1090`
  - `1091 -> 1092`
  - `1093 -> 1094`

### Client behavior

- The learner tapped the first audio item.
- Telegram continued playing the following audio items automatically.
- This created an unwanted sequential playback experience for study cards.

### Conclusion

`sendVoice` does not solve the autoplay problem for this workflow. Telegram still treats consecutive voice messages as a play queue from the learner's point of view.

## `sendDocument(.ogg)` test result

### Test method

- Same three cards and same cached `.ogg` files as the `sendVoice` test
- Telegram Bot API method: `sendDocument`
- Wrapper delivery switch: `--delivery-format document`
- Message ids:
  - `1095 -> 1096`
  - `1097 -> 1098`
  - `1099 -> 1100`

### Client behavior

- The learner could tap and hear clear French audio.
- Telegram still continued from the first audio file into the second and third.

### Conclusion

Changing the API method from `sendVoice` to `sendDocument(.ogg)` did not stop the client-side queue behavior. The issue appears to remain in Telegram client playback behavior, not in the specific Bot API audio endpoint.

## `mp4 + sendVideo` test result

### Test method

- Combined each card image and its cached `.ogg` audio into a short `.mp4`
- Local packaging tool: `ffmpeg`
- Telegram Bot API method: `sendVideo`
- Spike artifacts and measurements:
  - [.tmp/openclaw-spikes/french-video-card-spike-01/README.md](../.tmp/openclaw-spikes/french-video-card-spike-01/README.md:1)
  - [.tmp/openclaw-spikes/french-video-card-spike-01/run-report.json](../.tmp/openclaw-spikes/french-video-card-spike-01/run-report.json:1)
- Telegram message ids:
  - `1111`
  - `1112`
  - `1113`

### Telegram behavior

Observed in user testing:

- Telegram displayed each study item as a video rather than an audio bubble.
- Telegram did not auto-play the next study item.
- Telegram looped the current video.

### Conclusion

`mp4 + sendVideo` appears to avoid the specific "play next audio item" problem, but it introduces a different client behavior and a different UI shape.

## Option comparison

### `sendVoice`

Pros:

- Best fit for the intended "tap audio bubble and listen" interaction
- Reuses current wrapper flow directly
- Reuses current Ogg/Opus cache directly

Cons:

- Telegram auto-continues into the next item
- Creates a study flow that is too playlist-like for per-card review

### `sendDocument(.ogg)`

Pros:

- Reuses the same current cache
- Minimal implementation change
- Preserves raw audio attachment without repackaging

Cons:

- Still auto-continues into the next item in Telegram
- Loses some of the natural voice-note presentation while not solving the core issue

### `sendVideo(mp4)`

Pros:

- Avoids automatic playback of the next study item
- Can still reuse existing TTS cache as source input
- Lightweight local packaging step with `ffmpeg`

Cons:

- Telegram loops the current video
- Card image becomes smaller inside the video frame
- Reading experience is worse than a plain image card
- Playback experience becomes "watch a looping clip" rather than "tap a clean study audio"

## Why `mp4` is not adopted for production now

`mp4 + sendVideo` is not rejected because of technical failure.

It is rejected for now because the UX does not match the current French Learning study goal:

- the video loops
- the image is visually reduced
- the reading experience gets worse
- the interaction becomes more media-player-like than flashcard-like

The core learning need is not just "prevent autoplay." It is "show a readable card and let the learner hear one matching audio clip naturally." The current `mp4` presentation does not satisfy that well enough.

## Final conclusion

Current decision:

- do not adopt the `mp4` solution for production now

Reason:

- not a technical failure
- UX does not fit the desired French Learning study experience

## Next step

The next research direction is Discord feasibility, specifically whether Discord can offer a better combination of:

- image readability
- audio playback behavior
- non-queueing or less queue-heavy listening behavior
- a more natural per-card learning flow
