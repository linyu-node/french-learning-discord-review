# Duolingo Review V2 Wrapper Design

Date: 2026-06-11
Task: `FL-20260609-PHASE1-01`
Phase boundary: reverse engineering and technical design only. Do not modify the existing `automation/duolingo-review`.

## 1. Scope and constraints

Facts:
- The current V1 automation is live and sends 10 Duolingo French screenshots to Telegram every day at 08:00.
- V1 currently does not do OCR, TTS, translation, LLM calls, or database storage.
- This design keeps V1 as the production sender and adds a separate V2 wrapper for future French-only read-aloud capability.

Constraints:
- Preserve the existing 08:00 push of 10 cards.
- Do not replace `send_duolingo_review.py`.
- OCR must prefer local/offline processing and must not use LLM vision or token-consuming analysis.
- TTS should be designed around the existing Azure Speech plugin first, but not implemented in this phase.

## 2. Reverse-engineered V1 flow

Code references:
- Scheduler: `~/Library/LaunchAgents/ai.openclaw.duolingo-french-review.plist`
- Main script: `~/.openclaw/workspace/automation/duolingo-review/send_duolingo_review.py`
- Runtime config: `~/.openclaw/workspace/automation/duolingo-review/config.json`
- State file: `~/.openclaw/workspace/automation/duolingo-review/state.json`

### 2.1 V1 flow chart

```mermaid
flowchart TD
    A[launchd at 08:00] --> B[python3 send_duolingo_review.py config.json]
    B --> C[Load config.json]
    C --> D[Scan image_dir recursively]
    D --> E[Load state.json]
    E --> F[Choose 10 images not in recent_sent when possible]
    F --> G[Copy each chosen image to staging/]
    G --> H[Call OpenClaw CLI message send for Telegram]
    H --> I{All sends succeeded?}
    I -- yes --> J[Append recent_sent and history]
    J --> K[Write state.json atomically]
    K --> L[Print sent summary to stdout log]
    I -- no --> M[Raise RuntimeError and exit non-zero]
```

### 2.2 V1 behavior by concern

How V1 chooses images:
- `scan_images()` recursively scans `image_dir` and keeps files with image extensions (`.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`).
- `choose_images()` reads `state["recent_sent"]`, takes the first `recent_limit` paths as the exclusion set, and builds an eligible pool from all non-recent images.
- If eligible images are at least `count`, it uses `random.sample(pool, count)`.
- If eligible images are fewer than `count`, it falls back to the full corpus, so repeats become possible by design instead of failing the run.

How V1 avoids repeats:
- `config.json` sets `daily_count = 10` and `recent_limit = 60`.
- After a successful run, the new sent paths are prepended into `recent_sent` and truncated to 60.
- This effectively avoids repeats across roughly the last 6 days at the current volume.

How V1 calls Telegram:
- Each image is copied into `staging/` first.
- The script shells out to OpenClaw CLI via:
  - `node <openclaw.mjs> message send --channel telegram --target <telegram_target> --media <staged_path> --message <caption>`
- Current config target is a Telegram direct-user destination.
- Caption is currently `法語複習`.

How V1 records state:
- `state.json` currently holds:
  - `recent_sent`
  - `history`
  - `last_run`
  - `last_count`
- `history` stores `path`, `staged_path`, `sent_at`, and OpenClaw CLI output such as Telegram message IDs.
- `save_json()` writes to `state.json.tmp` and then replaces the real file atomically.
- Current observed state size:
  - `recent_sent`: 60 entries
  - `history`: 260 entries

How V1 handles failures:
- There is no retry loop around Telegram sending.
- There is no per-image exception handling.
- A single `send_image()` failure aborts the whole run immediately with `RuntimeError`.
- Because state is only written after the full send loop completes, partial success is not checkpointed.
- If image 1..N were sent and image N+1 fails, the next run has no record of the already-sent images from that failed run.
- `duolingo-review.err.log` shows real failures from:
  - `GatewayTransportError: gateway timeout after 10000ms`
  - OpenClaw version mismatch between config writer `2026.6.1` and running command `2026.5.27`

Operational implication:
- V1 is intentionally simple, but partial-send failure can cause re-sends on the next successful run because `state.json` is not updated for incomplete runs.

## 3. V1 dependency chain

```text
launchd plist
  -> /usr/bin/env python3
  -> send_duolingo_review.py
  -> config.json
  -> image_dir: ~/Pictures/Duolingo-French-Review
  -> state.json
  -> staging/
  -> node
  -> ~/.openclaw/node_modules/openclaw/openclaw.mjs
  -> OpenClaw gateway
  -> Telegram channel delivery
```

Runtime notes:
- The production schedule is owned by `launchd`, not by the Python script.
- The sender depends on local OpenClaw CLI and local gateway health.
- V1 has no OCR dependency and no TTS dependency.

## 4. V1 state mechanism

Observed structure:

```json
{
  "recent_sent": [
    { "path": "...", "sent_at": "..." }
  ],
  "last_run": "...",
  "history": [
    {
      "path": "...",
      "staged_path": "...",
      "sent_at": "...",
      "output": "✅ Sent via telegram. Message ID: 916"
    }
  ],
  "last_count": 10
}
```

Semantics:
- `recent_sent` drives short-term deduplication.
- `history` is a rolling audit trail capped at 500 entries.
- `last_run` is the last fully successful run timestamp.
- `last_count` is the number of cards sent in the last fully successful run.

Limitations:
- No state for per-run UUID, partial completion, retries, or failure journal.
- No mapping between source image and Telegram `message_id` beyond parsing the raw output string stored in `history`.
- No structured metadata for future button callbacks or OCR text lookup.

## 5. Screenshot layout findings relevant to OCR

Observed sample screenshots are 640x640 and visually consistent:
- Top-left: French flag icon
- Upper text line(s): French phrase or sentence
- Lower text line(s): Chinese translation
- Bottom-left: `duolingo` brand text
- Bottom-right: character illustration

OCR design implication:
- A deterministic crop of the speech bubble's upper text region should capture French text.
- A lower crop or full-frame OCR would likely include Chinese and the `duolingo` logo, so V2 should crop before OCR rather than post-filter only.

Recommended first-pass crop strategy:
- Normalize all screenshots to the existing 640x640 coordinate system.
- Crop the upper portion of the speech bubble only, excluding:
  - bottom Chinese line area
  - bottom-left `duolingo` logo
  - character art
- Keep a debug mode in the future indexer to save crop previews for manual validation.

## 6. V2 wrapper architecture

Design goal:
- Keep V1 as the image sender of record.
- Add a parallel metadata layer that can later support a `🔊 朗讀法語` button per card.

### 6.1 Proposed architecture

```mermaid
flowchart TD
    A[V1 launchd 08:00 sender stays unchanged] --> B[V1 sends image to Telegram]
    C[V2 wrapper indexer] --> D[Local OCR on cropped French text area]
    D --> E[Wrapper OCR index JSON]
    E --> F[V2 wrapper send metadata lookup]
    B --> F
    F --> G[Future Telegram message with inline button]
    G --> H[Callback handler receives image/card key]
    H --> I[Lookup French text in OCR index]
    I --> J[Synthesize audio via Azure Speech plugin]
    J --> K[Send voice message or audio reply in Telegram]
```

### 6.2 Wrapper ownership model

V1 remains responsible for:
- daily schedule
- random selection
- short-term deduplication
- Telegram media send
- baseline operational continuity

V2 wrapper becomes responsible for:
- OCR text indexing per source image
- stable card identity for callback lookup
- future Telegram button/callback handling
- future TTS generation and audio reply send
- additional state that should not pollute V1 state

### 6.3 Wrapper storage proposal

Use separate wrapper-owned files under this workspace, for example:
- `state/ocr-index.json`
- `state/wrapper-state.json`
- `state/button-callback-state.json`
- `docs/duolingo-review-v2-wrapper-design.md`

Do not overload V1 `state.json` with V2 metadata.

## 7. OCR index build design

### 7.1 Goal

For each image, produce a stable mapping:
- source image path
- source image fingerprint
- extracted French text only
- OCR confidence and extraction status
- crop metadata used to obtain the text

### 7.2 Suggested index schema

```json
{
  "version": 1,
  "generated_at": "2026-06-11T00:00:00Z",
  "entries": [
    {
      "image_path": "~/Pictures/Duolingo-French-Review/FF - 5650.jpeg",
      "image_rel": "FF - 5650.jpeg",
      "image_mtime": 0,
      "image_size": 0,
      "image_sha256": "optional",
      "card_id": "ff-5650",
      "crop": {
        "x": 70,
        "y": 105,
        "w": 470,
        "h": 110
      },
      "ocr_engine": "tbd-local",
      "ocr_status": "ok",
      "french_text": "avec lui",
      "confidence": 0.98,
      "review_status": "auto"
    }
  ]
}
```

### 7.3 Build flow

```mermaid
flowchart TD
    A[Enumerate source screenshots] --> B[Normalize image size and path]
    B --> C[Crop French-only text region]
    C --> D[Run local OCR]
    D --> E[Normalize whitespace and punctuation]
    E --> F[Reject obvious non-French-only results]
    F --> G[Write index entry]
    G --> H[Flag low-confidence items for later manual review]
```

### 7.4 Local OCR options to evaluate

Priority order:
1. `tesseract` with French language data
2. macOS native OCR path if available through local frameworks or system APIs
3. Other offline CLI OCR engines already installable locally

Current evidence:
- `tesseract` is not currently installed.
- `ocrmypdf` is not currently installed.
- No local OCR CLI is presently visible in PATH.

Design recommendation:
- Keep the OCR indexer behind a pluggable engine interface so V2 can start with one local engine and swap later without changing wrapper state format.

### 7.5 French-only extraction rule

Recommended rule order:
1. Crop to the French text zone only.
2. Run OCR with French language bias where available.
3. Normalize output.
4. Reject or flag results containing mostly CJK characters.
5. Strip any residual `duolingo` token if it appears.

This keeps filtering simple and avoids using language models.

## 8. Telegram button and callback design

### 8.1 UX target

For each card message:
- show the image as today
- attach one inline button: `🔊 朗讀法語`

### 8.2 Callback payload design

Each button should carry a compact stable key such as:

```text
frread:ff-5650
```

Where `ff-5650` resolves to one OCR index entry.

### 8.3 Callback handling flow

```mermaid
flowchart TD
    A[User taps 🔊 朗讀法語] --> B[Telegram callback received]
    B --> C[Parse card_id from callback data]
    C --> D[Lookup OCR index entry]
    D --> E{French text available?}
    E -- yes --> F[Request TTS for french_text only]
    F --> G[Send voice reply to same chat]
    E -- no --> H[Send fallback text like 法語文字尚未建檔]
```

### 8.4 Message correlation design

Because V1 currently stores only raw CLI output, V2 should eventually maintain its own structured correlation record:
- `card_id`
- source image path
- Telegram chat id
- Telegram message id
- sent timestamp
- button version

This should live in wrapper state, not V1 state.

## 9. TTS and voice message design

### 9.1 TTS target behavior

When the user taps the button:
- read only the French text extracted from the image
- do not read Chinese translation
- do not read `duolingo`
- preferably return a Telegram-native voice note or audio reply

### 9.2 Azure Speech feasibility

Observed evidence:
- The bundled `azure-speech` plugin is installed and enabled.
- Plugin manifest supports:
  - `apiKey`
  - `region`
  - optional endpoint/base URL
  - `voice`
  - `lang`
  - `outputFormat`
  - `voiceNoteOutputFormat`
- Manifest description explicitly mentions MP3 and native Ogg/Opus voice notes.
- No Azure Speech credentials or config were found in `openclaw.json` or searchable local config evidence so far.

Feasibility conclusion:
- Azure Speech is a good first-choice design target for TTS output format and Telegram voice-note compatibility.
- It is not yet proven runnable in this environment because credentials/config evidence are missing.

### 9.3 TTS design contract

Proposed wrapper TTS request object:

```json
{
  "card_id": "ff-5650",
  "text": "avec lui",
  "lang": "fr-FR",
  "voice_provider": "azure-speech",
  "voice": "fr-FR-DeniseNeural",
  "output_kind": "voice_note"
}
```

### 9.4 Output design

Preferred output order:
1. Telegram voice note reply to the card message
2. Fallback Telegram audio file reply
3. Fallback text reply if synthesis is unavailable

## 10. Risks and rollback plan

### 10.1 Main risks

- OCR engine missing locally
  - There is no currently installed local OCR CLI in PATH.
- OCR crop drift
  - If screenshot layouts vary, a fixed crop may miss text or include Chinese.
- TTS credentials unavailable
  - Azure plugin exists, but credentials/region may not be configured.
- Telegram callback integration complexity
  - Inline button support may require a different send path than the current CLI call.
- V1/V2 coupling risk
  - If wrapper metadata is tightly coupled to V1 internals, changes to V1 could break callbacks later.
- Partial-send ambiguity in V1
  - Because failed runs do not checkpoint state, V2 cannot fully trust V1 history for unsaved partial runs.

### 10.2 Rollback plan

Primary rollback rule:
- V1 remains the production sender throughout V2 development.

Practical rollback plan:
- If OCR indexing fails, keep V1 image-only delivery.
- If button sending is unstable, disable buttons but keep V1 image delivery.
- If TTS fails, return a text fallback or disable the callback action.
- If wrapper state becomes inconsistent, delete or rebuild wrapper-owned state files only.
- Never require rollback of V1 `state.json`, `config.json`, or `launchd` schedule as part of V2 experiments.

## 11. Recommended milestones

### Milestone A: Reverse engineering baseline

Deliverables:
- document V1 runtime and dependency chain
- document state semantics and failure modes
- confirm screenshot layout assumptions

Exit criteria:
- this design doc is accepted as the working baseline

### Milestone B: Local OCR spike

Deliverables:
- choose a local OCR engine
- test crop geometry on a representative image sample
- produce a small OCR index prototype

Exit criteria:
- at least a sample set can extract French text without Chinese for most cards

### Milestone C: Wrapper metadata path

Deliverables:
- define `card_id` rules
- define wrapper-owned index/state schema
- define Telegram callback payload and correlation model

Exit criteria:
- one stable metadata model can connect image -> card_id -> french_text -> callback

### Milestone D: TTS integration design validation

Deliverables:
- confirm Azure Speech credential path
- choose French voice defaults
- design the callback-to-voice-note delivery path

Exit criteria:
- implementation can begin without changing V1 scheduling or sender behavior

## 12. Recommended next step

The next practical step is Milestone B:
- inspect a broader sample of screenshots
- validate whether one fixed crop works across the corpus
- decide whether local OCR should use installed macOS capabilities or a newly installed offline engine such as `tesseract`

That step can still stay fully non-invasive and does not require modifying the live sender.
