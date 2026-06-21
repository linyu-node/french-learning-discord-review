# OCR Spike Report 2026-06-11

## Verdict: PARTIAL

Question: Can macOS-local OCR extract the French line from Duolingo review screenshots without using LLM vision and without modifying the live sender?
Evidence: sampled 30 images from `~/Pictures/Duolingo-French-Review` with a Vision-framework Swift OCR prototype; raw results saved in `<repo>/.tmp/openclaw-spikes/ocr-spike-2026-06-11/sample_results.json`.
What worked: macOS Vision OCR can be called locally via Swift with no extra package install, and it consistently detects the French line plus bounding boxes.
What failed or surprised us: this configuration did not reliably detect the Chinese line at all, and it consistently detected the `duolingo` logo, so French-only extraction still needs layout-aware filtering or cropping.
Recommendation: proceed to a narrow crop-based OCR prototype before any formal index builder.

## OCR method

- Method used: macOS Vision Framework via a local Swift script.
- Invocation path: `swift .tmp/openclaw-spikes/ocr-spike-2026-06-11/vision_ocr.swift <image>`.
- Recognition languages: `fr-FR`, `zh-Hans`, `en-US`.
- Extra installation required for this prototype: none.
- Python/CLI access path: Python orchestrates the sample run, Swift performs OCR.

## macOS-local OCR options inventory

- Apple Vision Framework: usable locally through Swift with no extra install beyond Xcode Command Line Tools; validated in this spike.
- Python direct bridge to Vision: likely possible with PyObjC, but not used here; would probably require Python bridge packages if not already present.
- Shortcuts: may be able to orchestrate OCR-like actions, but there is no clean evidence here of a stable CLI-native text recognition workflow suitable for batch extraction.
- Live Text UI: user-facing feature, not a clean batch OCR API for this workflow.
- Tesseract avoidance: yes, this spike avoided Tesseract completely.
- If a later install becomes necessary, likely candidates are Homebrew `tesseract` plus `tesseract-lang`, or PyObjC packages for a Python-native wrapper; not installed in this phase.

## Aggregate results

- Sample size: 30
- French extraction success count: 30/30
- French extraction success rate: 100.0%
- Chinese detected anywhere: 0/30
- `duolingo` detected anywhere: 30/30
- `duolingo` could be excluded by simple positional filtering in sample: 29/30

## Failure types

- `none`: 30

## 30-sample results

| # | Image | French candidate | French ok | Chinese seen | duolingo seen | Failure type |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `FF - 4968.jpeg` | Ces actrices sont japonaises. | yes | no | yes | `none` |
| 2 | `FF - 700.jpeg` | Même la scène était | yes | no | yes | `none` |
| 3 | `FF - 753.jpeg` | On a chanté avec mon copain | yes | no | yes | `none` |
| 4 | `FF - 3061.jpeg` | Il va acheter du savon. | yes | no | yes | `none` |
| 5 | `FF - 424.jpeg` | Vous ne leur dites rien. | yes | no | yes | `none` |
| 6 | `FF - 4738.jpeg` | Les boissons sont froides | yes | no | yes | `none` |
| 7 | `FF - 4952.jpeg` | Cette série est meilleure. | yes | no | yes | `none` |
| 8 | `FF - 5222.jpeg` | Pourquoi sont-elles tristes ? | yes | no | yes | `none` |
| 9 | `FF - 2669.jpeg` | Désolé, je ne vais pas venir. Je | yes | no | yes | `none` |
| 10 | `FF - 1923.jpeg` | Ils sont d'accord sur | yes | no | yes | `none` |
| 11 | `FF - 694.jpeg` | Nous aimions le transport | yes | no | yes | `none` |
| 12 | `FF - 5364.jpeg` | Il ne fait pas beau. | yes | no | yes | `none` |
| 13 | `FF - 5503.jpeg` | beaucoup de légumes | yes | no | yes | `none` |
| 14 | `FF - 2116.jpeg` | Il faut changer de voiture. | yes | no | yes | `none` |
| 15 | `FF - 1067.jpeg` | Je l'ai goûté hier, le camembert. | yes | no | yes | `none` |
| 16 | `FF - 1259.jpeg` | Je n'ai pas peur du cheval! | yes | no | yes | `none` |
| 17 | `FF - 1373.jpeg` | Pourquoi est-ce que je n'entends | yes | no | yes | `none` |
| 18 | `FF - 4365.jpeg` | Ils ont beaucoup d'argent. | yes | no | yes | `none` |
| 19 | `FF - 1147.jpeg` | Ils les aiment, ils sont trop | yes | no | yes | `none` |
| 20 | `FF - 260.jpeg` | Actuellement, je préfère un | yes | no | yes | `none` |
| 21 | `FF - 461.jpeg` | Vous lui offrez cette voiture ? | yes | no | yes | `none` |
| 22 | `FF - 430.jpeg` | Tu dois être courageux, | yes | no | yes | `none` |
| 23 | `FF - 4785.jpeg` | une assiette | yes | no | yes | `none` |
| 24 | `FF - 317.jpeg` | Mon chat donne des conseils aux | yes | no | yes | `none` |
| 25 | `FF - 3492.jpeg` | Tu dois venir tout de suite! | yes | no | yes | `none` |
| 26 | `FF - 5112.jpeg` | Le dîner est prêt. | yes | no | yes | `none` |
| 27 | `FF - 3228.jpeg` | On a du jus de fruit pour | yes | no | yes | `none` |
| 28 | `FF - 4374.jpeg` | Leur appartement est au | yes | no | yes | `none` |
| 29 | `FF - 2633.jpeg` | J'aime le centre-ville. | yes | no | yes | `none` |
| 30 | `FF - 5212.jpeg` | Prends un café! | yes | no | yes | `none` |

## Notes on Chinese and duolingo capture

- In this prototype configuration, the Chinese translation was not detected on the 30 sampled images.
- The `duolingo` logo was detected on every sampled image.
- In 29/30 samples, the logo sat in an easily filterable low-left region; 1 sample produced an anomalous higher-position `duolingo` detection, so crop-first is safer than pure positional filtering.

## Main failure modes

- `duolingo` is a persistent false-positive OCR target and must be explicitly filtered.
- Very short vocabulary cards can place the French text lower than sentence cards, so a fixed narrow y-window would be too brittle.
- If Chinese extraction is ever needed later, current Vision settings are not enough; but for French-only playback this is acceptable.

## Should we proceed to a formal index builder?

- Recommendation: yes, but only after a crop-based prototype is added. Vision OCR looks viable enough for a non-LLM local French-text index builder.

## Next steps

- Build a second spike that crops the upper speech-bubble region before OCR.
- Re-run against 100 samples and compare full-frame vs crop-based accuracy.
- If crop-based Vision OCR reaches stable French extraction, then design the first non-production index-builder prototype.
