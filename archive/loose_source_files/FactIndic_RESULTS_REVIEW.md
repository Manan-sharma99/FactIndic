# FactIndic - verified exploratory checkpoint summary

## Source and assignment requirements
The original CSET 346 assignment requires a factuality-aware Indic/code-mixed summarization system, a comparison of standard and factuality-aware prompting, code-mixed analysis, and reporting precision, recall, F1 where applicable, mean summary length, compression ratio, and inference time. It requests the paper in IEEE-style Word and PDF formats. The assignment itself does not specify a page-count or bibliography minimum.

## Frozen setup
- Freeze timestamp: 2026-12-07T07:38:30.253332+00:00
- Dataset: `csebuetnlp/xlsum`, revision `651dcf16e996d411b12f0bb7b8fc671788f24193`, split pool `test`, license CC BY-NC-SA 4.0
- Generation model: `gemini-3.5-flash-lite`
- Evaluation model: `gemini-2.5-flash`
- Prompt version: `v2`; temperature `0.0`; seed `42`; target `30-60` words per project tokenizer
- Languages: Hindi and Marathi; code-mix target script CMI `10.0-40.0`
- Source article length filter: `150-450` project word tokens

## Dataset and sample flow
- Original articles: 50 (25 Hindi, 25 Marathi; five development and 20 held out per language).
- Held-out originals: 40 (20 Hindi, 20 Marathi).
- Held-out code-mix candidates generated: 36 (Hindi 19; Marathi 17).
- Generation failures: 4 (Hindi 1; Marathi 3).
- Deterministic screen: 15 pass and 21 flagged among 36 successful held-out variants.
- Primary complete-pair sample: 34 pairs (17 Hindi and 17 Marathi), 68 input records and 204 scored summaries (68 per method).
- Selected for run: 72 input records from 36 original/variant pairs; 216 summary/evaluation records produced.
- Judge evaluation: 212 successful and 4 failed/missing outputs. Four failed records affected two pairs; eight otherwise successful records from those incomplete pairs were excluded to preserve complete six-cell pairs.

## Key-fact status
- `key_facts_review.csv`: 206 unvalidated LLM-suggested facts, 191 passed exact-quote string check and 15 failed; 80 blank template rows.
- No completed human decisions, reviewer IDs, or human-review completion attestations were present.
- Only the 191 string-check-passing suggestions were supplied as proxy facts for the exploratory evaluation. They remain unvalidated and are not gold labels.
- The separate AI-assisted review sidecar was not imported into the project annotation file and was not used as human validation.

## Primary results (macro means of per-summary metrics, n=68 per method)
| Method | Precision | Proxy recall | Project-defined proxy-F1 | Non-supported rate | Mean tokens | Compression | Latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| M0 - Standard | 0.978 | 0.708 | 0.776 | 0.022 | 45.40 | 0.176 | 3.92s |
| M1 - Fact-first | 0.997 | 0.749 | 0.826 | 0.003 | 44.91 | 0.173 | 6.02s |
| M2 - Verify-correct | 1.000 | 0.682 | 0.770 | 0.000 | 39.46 | 0.152 | 10.93s |

## Development and software validation
- Smoke test: one development pair, two input records, all three workflows.
- Pilot: four development pairs (two per language), eight input records, 24 summary evaluations; 22 judge records passed schema validation and two failed/missing. Pilot outputs are not used in held-out metrics.
- Offline test suite: 43 passed when executed against the checkpoint. These are software tests, not model-accuracy tests.
- The project includes a Streamlit comparison demo. It was not used to calculate the held-out metrics.
- Supplementary Romanized Hinglish support exists in code, but no Romanized supplementary records were present in the latest checkpoint and none are included in the held-out analysis.

## Interpretation restrictions
1. All factuality and semantic measurements are LLM-judge-derived.
2. Recall and proxy-F1 use unvalidated LLM-generated fact suggestions; an exact quote check does not establish semantic entailment.
3. Proxy-F1 combines claim-based precision with fact-based recall and is project-defined, not conventional pooled F1.
4. Code-mixed variants are synthetic LLM rewrites. The script CMI is not a lexical language identifier and can miss English words written in Devanagari.
5. No human equivalence review, human gold facts, blinded summary annotations, or inter-annotator agreement are available.
6. Results are exploratory, descriptive, and tied to one model/prompt/data configuration. Do not describe them as confirmatory or gold-standard results.
7. ROUGE measures overlap with XL-Sum reference summaries, not source factuality.
8. FactIndic checks consistency with the article, not the independent truth of the article's claims.
