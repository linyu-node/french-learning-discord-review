# Discord Prototype Provenance Report 2026-06-15

Date: 2026-06-15
Scope: audit the successful Discord prototype send from 2026-06-14
Question: which identity and credential actually sent the successful Discord prototype messages?

## Verdict

The successful Discord prototype messages were not sent by a Discord bot token and were not sent by a webhook.

They were sent as the logged-in Discord user session already open in Chrome, by extracting the user's Discord auth token from the browser's local storage through the Chrome DevTools websocket, then calling Discord's normal channel message HTTP API.

## Findings

### 1. Actual sender mechanism

Observed mechanism:

- Chrome was opened with remote debugging enabled.
- OpenClaw browser automation attached to the existing signed-in Chrome `user` profile.
- A Node script connected to the page DevTools websocket.
- That script read the active Discord session credential from browser storage.
- The same script used that credential against:
  - `https://discord.com/api/v9/channels/<channel_id>/messages`

This proves the prototype used:

- not a Bot Token
- not a Webhook
- yes: authenticated user session credential

## Evidence

Existing signed-in browser profile attach:

- a local session export shows `browser action=open target=host profile=user url=https://discord.com/developers/applications`

Prototype channel page:

- the same session shows a browser target at a Discord channel URL

Credential extraction and send path:

- the same session contains a Node command that:
  - opens DevTools websocket `ws://127.0.0.1:9222/devtools/page/...`
  - calls `DOMStorage.getDOMStorageItems`
  - reads the active Discord session credential from browser storage
  - sends an authenticated request to the Discord channel messages API

## 2. Was it a Bot?

No.

I found no evidence that the successful prototype used a bot token.

There is also direct contrary evidence in the earlier prototype report:

- [discord-audio-behavior-prototype-report-2026-06-14.md](./discord-audio-behavior-prototype-report-2026-06-14.md) says the prototype used the user's authenticated Discord session
- [discord-audio-behavior-prototype-report-2026-06-14.md](./discord-audio-behavior-prototype-report-2026-06-14.md) says bot-token retrieval was blocked by Discord MFA

Because it was not a bot-driven send, there is no bot name to recover for that successful message path.

## 3. Was it a Webhook?

No evidence of webhook usage was found.

I did not find:

- a Discord webhook URL
- a `webhooks/...` API path
- stored webhook configuration in project state, docs, or logs

So:

- webhook existence for the successful prototype path: not found
- webhook reusable for that path: no evidence, effectively no

## 4. Source identity of the successful messages

The successful prototype messages were sent as the logged-in human Discord account visible in the browser session logs.

That means the source identity was:

- not a bot name
- not a webhook name
- yes: the logged-in Discord user account

## Supporting message evidence

The audited session captured returned message payloads for the prototype sends, including:

- message ids for the prototype send pair

Those payload previews include the `author` object for the sending identity and match the prototype report's observed message ids.

## Conclusion

The successful Discord prototype on 2026-06-14 was sent by the logged-in human Discord account in Chrome, using that session's user auth token extracted from browser local storage via DevTools.

It was not sent by:

- a Discord bot token
- a Discord webhook

So before creating any new bot or token, the correct provenance answer is:

- sender type: authenticated user session
- sender identity: the logged-in human Discord account from that browser session
