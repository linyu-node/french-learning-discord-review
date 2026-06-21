# Duolingo Review Index Builder Design

Date: 2026-06-11
Prerequisite status: Vision OCR spike validated on a 100-image sample.
Phase boundary: design only. Do not modify the live sender, launchd schedule, or Telegram push path.

## 1. Decision

Proceed with a formal Index Builder design based on local Apple Vision OCR.

Validation basis:
- Vision OCR returns:
  - `text`
  - `bounding box`
  - `confidence`
- 100-sample spike result:
  - ignore exact `duolingo` text: `100/100`
  - ignore bottom region (`y < 0.12`): `100/100`
- Chinese text was not detected in the tested configuration, which is acceptable for a French-only playback pipeline.

Primary design choice:
- Use Apple Vision as the default local OCR engine.
- Reject OCR lines equal to `duolingo`.
- Keep crop-first refinement in the design, but do not require it for v1 of the builder.

## 2. Builder goal

Create a local metadata index that maps each screenshot to French-only text for future Telegram `🔊 朗讀法語` actions.

The builder is responsible for:
- reading the screenshot corpus
- running local OCR
- selecting the French text line(s)
- storing stable metadata for later lookup
- recording OCR provenance and confidence

The builder is not responsible for:
- daily sending
- launchd schedule
- Telegram image delivery
- TTS synthesis
- modifying the screenshot corpus

## 3. Inputs and outputs

Input:
- screenshot root: `~/Pictures/Duolingo-French-Review`

Primary output:
- `state/ocr-index.json`

Optional support outputs:
- `state/ocr-index-build-state.json`
- `state/ocr-index-failures.json`
- `.tmp/openclaw-spikes/...` or later `tmp/ocr-debug/` cropped preview images for debugging

## 4. Proposed schema

```json
{
  "version": 1,
  "engine": {
    "name": "apple-vision",
    "mode": "swift-cli",
    "recognition_languages": ["fr-FR", "zh-Hans", "en-US"]
  },
  "generated_at": "2026-06-11T00:00:00Z",
  "source_root": "~/Pictures/Duolingo-French-Review",
  "entries": [
    {
      "card_id": "ff-5650",
      "image_path": "~/Pictures/Duolingo-French-Review/FF - 5650.jpeg",
      "image_rel": "FF - 5650.jpeg",
      "image_size": 123456,
      "image_mtime": 1780992000,
      "image_sha256": "optional-but-preferred",
      "ocr_status": "ok",
      "selected_text": "avec lui",
      "selected_confidence": 1.0,
      "selection_rule": {
        "drop_exact_text": ["duolingo"],
        "drop_bottom_below_y": 0.12
      },
      "selected_bbox": {
        "x": 0.13,
        "y": 0.64,
        "width": 0.30,
        "height": 0.05
      },
      "observations": [
        {
          "text": "avec lui",
          "confidence": 1.0,
          "bbox": {
            "x": 0.13,
            "y": 0.64,
            "width": 0.30,
            "height": 0.05
          }
        },
        {
          "text": "duolingo",
          "confidence": 0.5,
          "bbox": {
            "x": 0.06,
            "y": 0.05,
            "width": 0.25,
            "height": 0.06
          }
        }
      ]
    }
  ]
}
```

## 5. Card identity

Recommended `card_id` rule:
- derive from filename stem when stable and unique
- example:
  - `FF - 5650.jpeg` -> `ff-5650`

Fallback if future duplicates appear:
- append short hash suffix from relative path or file hash
- example:
  - `ff-5650-a1b2c3`

## 6. Selection algorithm

### 6.1 OCR collection

For each image:
1. load image
2. run Vision OCR
3. collect all observations with:
   - text
   - confidence
   - bounding box

### 6.2 French-line selection

Recommended v1 selection rules:
1. discard empty text
2. discard exact text `duolingo` case-insensitively
3. optionally discard observations with `bbox.y < 0.12`
4. rank remaining observations by:
   - French-likeness
   - confidence
   - preferred speech-bubble geometry
5. choose the top-ranked observation or merge adjacent top lines when a sentence spans multiple OCR lines

### 6.3 Ranking heuristics

Positive signals:
- contains French accents or apostrophes
- contains common French function words
- confidence is high
- bbox lies in the speech-bubble region
- line length is non-trivial

Negative signals:
- exact match `duolingo`
- mostly numeric or garbage text
- mostly CJK characters
- bbox sits in the lower logo zone

### 6.4 Multi-line merge

Some screenshots split one sentence across 2-3 lines.

Recommended rule:
- if top-ranked neighboring lines are vertically close and both look French, merge them in top-to-bottom reading order

Example:
- `J'ai proposé à mes collègues de`
- `prendre l'apéro et de manger à`
- `la maison ce soir.`

Stored `selected_text` becomes:
- `J'ai proposé à mes collègues de prendre l'apéro et de manger à la maison ce soir.`

## 7. Build modes

### Full rebuild

Use when:
- schema changes
- OCR engine changes
- ranking rules change materially

Behavior:
- rescan whole corpus
- regenerate every entry

### Incremental rebuild

Use when:
- only new screenshots were added
- only a subset of files changed

Behavior:
- compare `mtime`, `size`, and optionally `sha256`
- rebuild only changed or missing entries

## 8. Build state and failure tracking

Use a separate build-state file:

```json
{
  "last_build_at": "2026-06-11T00:00:00Z",
  "engine_version": "apple-vision-v1",
  "image_count_seen": 5962,
  "entries_ok": 5900,
  "entries_failed": 62
}
```

Use a separate failure file for manual review:

```json
[
  {
    "image_path": "...",
    "reason": "no_reliable_french_candidate",
    "observations": ["duolingo", "..."]
  }
]
```

This keeps the main index compact and keeps manual-review work explicit.

## 9. Recommended file layout

- `state/ocr-index.json`
- `state/ocr-index-build-state.json`
- `state/ocr-index-failures.json`
- `scripts/vision_ocr.swift`
- `scripts/build_ocr_index.py`

Note:
- these are design targets only for now
- no implementation or live integration is proposed in this document

## 10. Integration with the future wrapper

Future wrapper lookup flow:
1. image send path resolves the source image
2. wrapper maps image path to `card_id`
3. wrapper looks up `selected_text` from `ocr-index.json`
4. wrapper passes `selected_text` to TTS
5. wrapper sends a French-only voice reply

## 11. Quality gates before implementation

Before building the real indexer:
- confirm whether storing full `observations` for every card is acceptable in file size
- decide whether `sha256` is required or optional
- decide whether multi-line merge ships in v1 or v1.1
- confirm whether debug crops should be emitted only on failures

## 12. Recommended implementation milestones

### Milestone C1

Build a non-production indexer CLI that:
- scans images
- calls Vision OCR
- stores one selected French text per image

### Milestone C2

Add:
- multi-line merge
- incremental rebuild
- failure file output

### Milestone C3

Validate:
- full-corpus run time
- file size
- failure review burden

### Milestone C4

Connect the finished index format to the Telegram button/TTS wrapper design.
