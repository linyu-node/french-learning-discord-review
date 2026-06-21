# Discord Audio Behavior Prototype Report 2026-06-14

Date: 2026-06-14
Task: `TASK-20260614-DISCORD-PROTOTYPE-01`
Status: complete

## Question

Is Discord actually better than Telegram for the French Learning study flow when the key requirement is:

`multiple card image + matching audio pairs should appear naturally, without the client auto-playing the next audio item`

## Constraints respected

- did not modify the existing French Learning production flow
- did not modify the Telegram bot or callback routing
- did not cut over any delivery path to Discord production use
- kept the work as a bounded prototype only

## Prototype setup

Test surface:

- Discord web/desktop client in a private test server and text channel
- Mobile Discord app on the user's phone

Delivery pattern tested:

1. image A
2. audio A
3. image B
4. audio B
5. image C
6. audio C

Assets used:

- `FF - 682.jpeg`
- `FF - 1778.jpeg`
- `FF - 2183.jpeg`
- existing cached `.ogg` audio files already generated for the same cards

No new OCR, TTS, or LLM step was introduced for this prototype.

## Sending method

The prototype used the user's authenticated Discord session and Discord's normal message upload path to send:

- JPEG image attachments
- Ogg audio attachments

The tested channel id was `1515636335287865366`.

Observed message ids:

- image A: `1515639244062982244`
- audio A: `1515639247317762179`
- image B: `1515639250450645103`
- audio B: `1515639254447816746`
- image C: `1515639257442811996`
- audio C: `1515639260768636968`

## Measured send results

| Item | Filename | Send time | Size | Display type |
|---|---|---:|---:|---|
| image A | `discord-cardA.jpeg` | 1144 ms | 29,362 B | inline image |
| audio A | `discord-audioA.ogg` | 494 ms | 12,189 B | audio file attachment |
| image B | `discord-cardB.jpeg` | 1058 ms | 65,980 B | inline image |
| audio B | `discord-audioB.ogg` | 570 ms | 22,118 B | audio file attachment |
| image C | `discord-cardC.jpeg` | 917 ms | 36,064 B | inline image |
| audio C | `discord-audioC.ogg` | 650 ms | 18,755 B | audio file attachment |

Audio durations reported by Discord:

- audio A: `1.107583s`
- audio B: `2.176146s`
- audio C: `1.804625s`

## Desktop result

Test:

- played the first audio attachment in Discord desktop/web
- observed the audio elements and playback state after the first clip ended

Result:

- the first audio attachment played normally
- the first audio attachment ended normally
- the second and third audio attachments did not auto-start
- no sequential autoplay queue behavior was observed

Conclusion:

- Discord desktop/web passed the no-autoplay-next-item requirement for this tested flow

## Mobile result

User validation:

- the user tested the same flow in the Discord mobile app
- the user confirmed the first audio did not chain into the next audio item

Conclusion:

- Discord mobile also passed the no-autoplay-next-item requirement for this tested flow

## UX observations

Compared with Telegram:

- image readability remained acceptable
- audio files appeared as separate playable attachments
- the study flow preserved the intended one-card/one-audio pairing
- the key Telegram failure mode, forced next-item autoplay, was not reproduced

Tradeoffs:

- Discord audio attachments do not look like Telegram voice bubbles
- the prototype relied on a private Discord test space and authenticated session setup
- this was still a prototype, not yet a maintainable production sender path

## TTS cache reuse

The prototype successfully reused the existing cached TTS `.ogg` files.

That means a future Discord study pipeline can likely share the same wrapper-owned cache layer rather than building a second audio-generation system.

## Verdict

## Verdict: VALIDATED

Question: Is Discord better than Telegram for this specific multi-card image plus audio study flow?

Evidence:

- Telegram had already been validated to auto-play the next audio item in the tested study flow.
- Discord desktop/web did not auto-play the second or third item after the first audio ended.
- The user confirmed the same no-autoplay result on mobile Discord.

What worked:

- adjacent image and audio attachments
- cache reuse from the existing `.ogg` outputs
- no forced sequential autoplay on desktop or mobile in this test

What failed or surprised us:

- bot-token retrieval through the Developer Portal was blocked by Discord MFA, so the prototype used the authenticated user session path instead of a finalized bot setup

Recommendation:

- mark the Discord audio behavior prototype successful
- keep Telegram production unchanged
- move to a bounded `Discord French Learning Prototype v2` design that creates a parallel test pipeline without any production cutover
