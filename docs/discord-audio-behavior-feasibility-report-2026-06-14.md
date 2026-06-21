# Discord Audio Behavior Feasibility Report 2026-06-14

Date: 2026-06-14
Task: `TASK-20260614-DISCORD-AUDIO-BEHAVIOR-SPIKE-01`
Status: feasibility study complete

## Question

Is Discord a better transport channel than Telegram for French Learning card delivery when the core product need is:

`multiple card image + matching audio pairs should appear naturally, without the client forcing continuous next-item playback`

## Constraints respected

- did not modify the existing French Learning production flow
- did not modify the Telegram bot
- did not create a production Discord bot
- did not add a new long-term dependency
- did not perform a migration

## Summary verdict

## Verdict: PARTIAL

Question: Is Discord promising enough to justify a second-phase prototype for card image plus audio delivery?

Evidence:
- Discord officially supports file attachments and posting messages with file uploads to guild text or DM channels.
- Discord officially distinguishes voice messages from uploaded files, and says uploaded audio files cannot be made to look like native voice messages.
- Discord officially supports DM, guild channels, and threads as message surfaces.
- I did not find official evidence that Discord builds the same kind of forced next-track queue for uploaded audio attachments that Telegram does.
- I also did not find a clean official guarantee that Discord desktop and mobile will provide uniform inline playback for regular uploaded audio files.
- Community evidence points to rough edges around normal audio attachments on mobile, which weakens the UX case.

Recommendation: worth a narrow prototype only if the goal is to validate real client playback on the user's actual Discord desktop and phone before any migration work.

## Official capability findings

### Bot and message delivery

Discord's message API can post to a guild text channel or a DM channel, and supports file uploads via `multipart/form-data` for attachments:

- [Message Resource](https://docs.discord.com/developers/resources/message)

Discord permissions include `ATTACH_FILES`, and denying `SEND_MESSAGES` implicitly denies `ATTACH_FILES`:

- [Permissions](https://docs.discord.com/developers/topics/permissions)

Discord uses bot tokens for bot authentication, and those tokens must be treated like passwords:

- [OAuth2 and Permissions](https://docs.discord.com/developers/platform/oauth2-and-permissions)

### DM, channel, and thread options

Discord supports:

- DMs
- guild channels
- public threads
- private threads

Relevant docs:

- [Channels Resource](https://docs.discord.com/developers/resources/channel)
- [User Resource: Create DM](https://docs.discord.com/developers/resources/user)
- [Threads FAQ](https://support.discord.com/hc/en-us/articles/4403205878423-Threads-FAQ)

Important nuance:

- Discord's developer docs explicitly warn that bots should not open large numbers of DMs quickly and that DMs should generally be user-initiated.
- Private threads require a boosted-server feature level and explicit thread permissions.
- Threads auto-close after inactivity by default.

These constraints make DMs possible but somewhat policy-sensitive, and threads possible but not ideal as a simple one-user study inbox.

### Voice messages vs uploaded files

Discord's support article for Voice Messages says:

- voice messages can be listened to on any device
- they can only be sent from the mobile app
- uploaded audio files cannot be made to look like native voice messages

Relevant doc:

- [Voice Messages](https://support.discord.com/hc/en-us/articles/13091096725527-Voice-Messages)

That matters because a bot-driven French Learning flow would almost certainly rely on normal file attachments, not native Discord voice messages.

### Attachment type assessment

For the specific French Learning artifact types:

- image cards: supported as normal file attachments
- `.ogg` audio: technically sendable as a file attachment through the generic message upload path
- `.mp3` audio: technically sendable as a file attachment through the generic message upload path
- image plus audio pairing: technically straightforward as adjacent messages or a message-plus-follow-up pattern

Important limitation:

- "can be sent" is not the same as "will have the exact inline player UX we want on every client"

So Discord passes the transport-capability check for image, `.ogg`, and `.mp3`, but not yet the playback-UX check.

## Playback behavior findings

### What I could verify

- Discord has official controls for auto-embed behavior for uploaded media in general.
- I did not find official documentation describing an automatic "play next audio attachment" queue for uploaded audio files.
- Community discussion is more focused on two different issues:
  - requests for better inline audio-file playback
  - video autoplay or embed autoplay settings

Relevant references:

- [How do I disable auto-embed?](https://support.discord.com/hc/en-us/articles/206342858--How-do-I-disable-auto-embed)
- [Embedded MP3 Support](https://support.discord.com/hc/en-us/community/posts/360030039871-Embedded-MP3-Support)
- [Play audio files on Mobile](https://support.discord.com/hc/en-us/community/posts/18869106766231-Play-audio-files-on-Mobile)

### What I infer from that evidence

Inference:

- Discord does not look like it has Telegram's exact "tap one uploaded audio item and keep going through the next items" study failure mode as a well-documented client behavior.
- However, Discord's normal uploaded-audio UX appears less mature and less consistent than its image and video UX, especially on mobile.

This is an inference from the documentation and community evidence above, not a direct device test.

### Desktop vs mobile consistency

I could not fully verify desktop and mobile consistency without a real Discord test account and device-based playback test.

What the evidence suggests:

- desktop likely handles uploaded files and embeds more gracefully
- mobile may be weaker for regular uploaded audio-file playback
- native voice messages are not available as a bot-send equivalent

That makes the Discord path plausible, but not yet proven for the exact French Learning UX.

## Telegram vs Discord comparison

| Dimension | Telegram | Discord |
|---|---|---|
| Image readability | Strong when cards are sent as plain images | Likely acceptable, but depends on channel layout and attachment rendering |
| Audio behavior | Confirmed sequential autoplay problem for tested `sendVoice` and `sendDocument(.ogg)` flows | No equivalent forced next-item queue confirmed from docs, but not proven absent by device test |
| Audio bubble UX | Strong with `sendVoice`, but queues sequential items | Bot cannot create native Discord voice messages; likely relies on normal file attachments |
| Sequential audio autoplay problem | Confirmed problem for `sendVoice` and `sendDocument(.ogg)` | Not confirmed from docs; appears less likely, but not proven |
| Bot capability | Already implemented and validated in this workspace | Technically feasible through generic message attachments, but not implemented here yet |
| Development cost | Already paid for the existing wrapper path | Moderate new setup: app, token, destination surface, minimal sender path, manual client testing |
| Maintenance cost | Already part of the known system | Medium if adopted in parallel with Telegram because it adds a second transport surface |
| Video workaround | Works technically, but loops and shrinks the card | Might avoid queue issues too, but would still be a media-style UI |
| Learning-flow fit | Good image presentation, bad audio queue behavior | Potentially better if attachments stay isolated, but audio UX may be weaker |
| Mobile risk | Known behavior already tested | Attachment audio on mobile has unresolved uncertainty |
| Overall UX for this use case | Fails the per-card audio-isolation requirement | Uncertain, but promising enough to justify a bounded prototype |

## Bot architecture options

### Private DM

Feasibility:

- technically possible
- likely best fit for a one-user French Learning inbox

Risks:

- bot-opened DMs are explicitly something Discord says should generally be user-initiated
- DM routing and acceptance may be more fragile than a server-owned channel

### Guild channel

Feasibility:

- technically straightforward
- simplest bot permission model

Risks:

- noisier UX
- weaker privacy
- less natural for personal study unless the user keeps a dedicated private server or private channel

### Thread

Feasibility:

- technically possible in a server
- can organize study runs into contained conversations

Risks:

- more permissions complexity
- inactivity auto-close behavior
- private threads depend on server setup and features
- more moving parts than needed for a single-user study stream

## Technical cost

### If OpenClaw stays as-is

Current local evidence:

- no existing Discord integration is exposed in this workspace or current OpenClaw toolchain
- no Discord token or bot config is present locally in this project

Implication:

- a Discord prototype would require custom bot setup rather than flipping an existing French Learning integration

### Estimated work shape

Minimum prototype cost:

- create a Discord application and bot
- store a bot token safely
- choose a destination surface: DM or a private server channel
- add a minimal sender path for image plus audio attachments
- test desktop and mobile playback behavior manually

This is moderate setup work, but still smaller than a full migration.

### Maintenance outlook

If Discord only becomes a research prototype:

- low long-term burden

If Discord becomes a second production transport:

- medium operational burden from dual-channel support
- additional auth, permission, and support surface

## Existing ecosystem signals

There are open-source Discord language-learning bots and language-study bots on GitHub, which suggests Discord is a plausible study surface in general:

- [Ansh74284/language-learning-discord-bot](https://github.com/Ansh74284/language-learning-discord-bot)
- [warm-oats/k-learn](https://github.com/warm-oats/k-learn)
- [PTK12/discord-language-bot](https://github.com/PTK12/discord-language-bot)
- [ridafkih/francois](https://github.com/ridafkih/francois)

But these examples mostly validate that Discord is used for language-learning bots at all. They do not directly validate the exact "flashcard image plus one matching audio clip, no client-forced queue" behavior we need.

## Recommendation

Discord is worth a second-phase prototype only if the prototype is kept narrow:

1. one bot
2. one user
3. one destination surface
4. a few image-plus-audio attachment tests on both desktop and phone

The main reason to continue is not that Discord is already clearly better. It is that Discord has not yet shown Telegram's exact failure mode, while Telegram has already demonstrated it repeatedly.

## Final recommendation

Recommended next step:

- proceed with a small Discord prototype

Reason:

- Telegram's core sequential-audio UX problem is already well validated
- Discord remains uncertain, but still has a credible chance of avoiding the forced next-item playback behavior
- the prototype cost is moderate and bounded if kept out of production

## Explicit non-conclusion

This study does not prove that Discord is better than Telegram in practice.

It only shows:

- Discord is technically viable enough to prototype
- Discord is not yet proven as the better study UX
- the only reliable way to answer the core question is a real desktop plus mobile prototype with the user's own clients
