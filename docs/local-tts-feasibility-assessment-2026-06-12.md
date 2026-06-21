# Local TTS Feasibility Assessment

Date: 2026-06-12
Task: `FL-20260609-PHASE2-01`
Scope: local TTS capability survey only. No changes to the live `08:00` system, `launchd`, or `automation/duolingo-review`.

## Executive verdict

Short answer:
- **Yes**, macOS local TTS is strong enough to justify a French Learning MVP path.
- **But** the current host does **not** yet have a clean, proven Ogg/Opus conversion path.

What that means in practice:
- For **French text generation**, local TTS is already viable.
- For **Telegram voice-note packaging**, the weakest point is not `say`; it is reliable Opus output on this machine.
- If MVP is defined as "French text -> understandable voice message in Telegram", local TTS is a realistic first path.
- If MVP is defined as "strictly produce Ogg/Opus voice notes with a fully local toolchain and no extra setup", current evidence is not yet strong enough.

## 1. Does macOS `say` have usable French voices?

Yes.

Observed French voices available on this host:
- `Jacques` (`fr_FR`)
- `Thomas` (`fr_FR`)
- `Amélie` (`fr_CA`)
- multilingual system voices with French variants such as:
  - `Eddy (法文（法國）)`
  - `Flo (法文（法國）)`
  - `Grandma (法文（法國）)`
  - `Rocko (法文（法國）)`
  - `Sandy (法文（法國）)`
  - `Shelley (法文（法國）)`

Practical recommendation:
- Start with `Jacques` or `Thomas` for `fr_FR`.
- Use `Amélie` only if Canada French is actually desired.

## 2. Can `say` directly generate audio files?

Yes.

Verified:
- `say -v Jacques -o ...` successfully generated audio files.
- Successful outputs on this host included:
  - `.aiff`
  - `.caf`
  - `.m4a`

Example tested sentence:
- `Je voudrais un cafe, s'il vous plait.`

Technical note:
- A reliable local intermediate format is `.caf` with PCM, for example `LEI16@24000` or `LEI16@48000`.

## 3. Can local output be converted to Telegram voice-note Ogg/Opus?

Partially, but not yet proven reliable on this host.

Facts:
- `ffmpeg` is **not installed**.
- `sox` is **not installed**.
- Apple `afconvert` is installed.
- `afconvert -hf` shows that Ogg/Opus output is theoretically supported:
  - file format `Oggf`
  - data format `opus`

However:
- Multiple real conversion attempts from `say`-generated PCM `.caf` to Ogg/Opus failed with:
  - `ExtAudioFileWrite failed ('pck?')`

Conclusion:
- **In principle** the host advertises Ogg/Opus support.
- **In practice** the current built-in conversion path is not yet reliable enough to count as solved.

## 4. Is pronunciation quality good enough for a French Learning MVP?

Likely yes, with an important caveat.

My judgment:
- macOS `say` French voices are usually good enough for an MVP focused on:
  - phrase repetition
  - pronunciation cueing
  - shadowing short sentences
- They are likely **not** as natural or polished as Azure neural voices.

Caveat:
- I can verify voice availability and file generation technically, but not replace a human ear test for accent quality and naturalness.

Product-level read:
- For a first MVP, local voices are likely good enough if your standard is:
  - understandable
  - reasonably French-sounding
  - useful for repetition
- If your standard is:
  - highly natural rhythm
  - premium neural quality
  - better expressive prosody
  then Azure will likely win.

## 5. Local `say` vs Azure Speech

### Local `say` advantages

- No cloud dependency.
- No API key or billing setup.
- Very fast to prototype.
- Works fully outside a long-lived Codex session.
- Good fit for a low-friction MVP.

### Local `say` disadvantages

- Voice quality is older and less natural than modern neural TTS.
- Exact voice selection is limited by what macOS ships.
- Ogg/Opus packaging is not yet proven clean on this host.
- Less future headroom for tuning voice style and pronunciation controls.

### Azure Speech advantages

- Better neural voice quality.
- Stronger chance of natural French rhythm and pronunciation.
- Better future path for learner-facing polish.
- Native voice-note-oriented output is explicitly part of the plugin design.

### Azure Speech disadvantages

- Needs Azure setup and credentials.
- Adds external dependency and eventual cost.
- Slightly more operational overhead than local-only TTS.

## 6. MVP recommendation

My recommendation:
- **Prioritize local TTS for MVP if the goal is to validate user value quickly.**
- Treat Azure as the likely quality upgrade path, not the mandatory first step.

But there is one condition:
- local MVP is strongest if Telegram accepts a directly generated local audio format such as `.m4a` as a voice note, or if a stable Opus conversion tool is added

So the realistic decision tree is:

1. If Telegram accepts local `say` output as a voice note with acceptable UX:
   - use local TTS first for MVP
2. If Telegram requires a stable Ogg/Opus path and built-in tools keep failing:
   - either add a reliable local transcoder
   - or move straight to Azure Speech for the first end-to-end voice-note prototype

## 7. Bottom line

Bottom line:
- `say` is **good enough to keep on the table for French Learning MVP**
- but the **voice-note packaging layer is the current risk**, not the French voice availability itself

If you want the fastest MVP path:
- try local `say` first

If you want the cleanest likely path to polished Telegram voice notes:
- Azure Speech is still the safer long-term answer
