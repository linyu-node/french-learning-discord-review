# OCR Spike Report 2026-06-11 100 Sample

## Verdict: VALIDATED

Question: With Vision OCR bounding boxes and confidence, can simple post-processing rules reliably recover the French line from 100 Duolingo screenshots?
Evidence: 100 sampled images from `~/Pictures/Duolingo-French-Review`; raw OCR output saved to `<repo>/.tmp/openclaw-spikes/ocr-spike-2026-06-11/sample_results_100.json`.

## Vision fields available

- `text`: yes
- `bounding box`: yes
- `confidence`: yes

## OCR method

- Engine: Apple Vision Framework via Swift.
- Extra install required for this method: none beyond existing Command Line Tools.
- Tesseract required: no.

## Aggregate observations

- Sample size: 100
- Samples where Vision saw `duolingo`: 100/100
- Samples where Vision saw Chinese text: 0/100

## Rule comparison

| Rule | Success | Rate |
| --- | --- | --- |
| Ignore exact `duolingo` text | 100/100 | 100.0% |
| Ignore bottom region (`y < 0.12`) | 100/100 | 100.0% |

## Interpretation

- Ignoring exact `duolingo` text is above the 95% threshold and is good enough to move into formal Index Builder design.
- Ignoring the bottom region is also above 95%, but should still be treated as weaker than exact logo filtering because one earlier sample showed anomalous logo geometry.
- The safest next production rule is: crop or rank for the speech-bubble text area first, and also explicitly drop OCR lines equal to `duolingo`.

## Failure review

### Ignore exact `duolingo` text
- No failures in the 100-sample run.

### Ignore bottom region
- No failures in the 100-sample run.

## Recommendation

- Proceed to formal Index Builder design now.
- Use Vision OCR as the primary local engine.
- In the builder design, include both explicit `duolingo` line rejection and future crop-based refinement.
