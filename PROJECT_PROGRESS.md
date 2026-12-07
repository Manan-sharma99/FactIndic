# FactIndic — Project Progress Record

**Course:** CSET 346 — Natural Language Processing  
**Project:** FactIndic: Factuality-Aware Summarization for Indic and Code-Mixed Languages  
**Author listed in the paper:** Manan Sharma  
**Progress snapshot:** 7 December 2026

This document records the work represented by the saved code, notebooks, datasets, experiment outputs, paper and review files. It is a milestone summary, not a fabricated Git commit history.

## 1. Research framing and scope — completed

The project was framed around three summarization objectives:

1. **Content preservation:** retain the important information in the source.
2. **Meaning preservation:** retain the source meaning, including in code-mixed text.
3. **Factual consistency:** avoid unsupported claims and preserve entities, numbers, dates, negation, attribution and relationships.

The controlled language pair is Hindi and Marathi. The project contribution is prompt engineering and controlled comparison of factuality-aware summarization workflows. It does not use RAG, a vector database, external fact retrieval, model training or fine-tuning.

## 2. Dataset sourcing and preparation — completed for the saved exploratory checkpoint

- Primary source: XL-Sum, Hindi and Marathi configurations.
- Dataset revision: `651dcf16e996d411b12f0bb7b8fc671788f24193`.
- Source split used as the sampling pool: `test`.
- Source article filter: 150–450 project word tokens.
- Sampling seed: 42.
- Original sample: 50 articles — 25 Hindi and 25 Marathi.
- Split: five development and 20 held-out originals per language.
- Code-mixed variants were generated synthetically from selected source articles using a Gemini prompt. They are not human-collected code-mixed examples.

In the exploratory held-out run, 36 code-mix candidates were generated successfully and four generation attempts failed. Of the 36 successful variants, 15 passed the deterministic screen and 21 were flagged. The primary complete-pair analysis retained 34 original/variant pairs: 17 Hindi and 17 Marathi.

The selected held-out run covered 72 input records (36 pairs). Four judge records failed or were missing; the two affected pairs were excluded to keep complete method/condition coverage. The final paired analysis contains 34 pairs, 68 input documents and 204 scored summaries (68 per method).

## 3. Prompt workflows — implemented

| Method | Workflow | What it does |
|---|---|---|
| M0 | Standard summarization | Produces a concise summary directly from the input. |
| M1 | Fact-first summarization | Extracts atomic facts with source sentence IDs/evidence, then generates a grounded summary. |
| M2 | Verify and correct | Starts from the exact M1 draft, checks claims and omissions against the source, and produces a corrected draft. |

M2 reuses the M1 draft, so its reported total latency includes the M1 stage. M1 claim verdicts are not automatically evidence that the corrected M2 output is correct.

Prompt templates for summarization, fact extraction, code-mixing, verification/correction, evaluation and Romanization are preserved under `prompts/`.

## 4. System implementation — completed in the saved repository

The project includes:

- Python source modules for dataset handling, preprocessing, LLM access, summarization, verification and pipeline orchestration.
- Gemini API integration with structured-output validation, retry handling, caching, checkpoint/resume support and logs.
- Deterministic source-evidence, numeric/date and script-balance checks. These are warning/screening aids, not proof of semantic correctness.
- Independent LLM-judge evaluation and metric/analysis scripts.
- A Streamlit comparison/inspection interface.
- Google Colab notebooks for restoring a saved checkpoint and for the staged experiment workflow.
- Annotation templates and review instructions.

## 5. Smoke test, pilot and software checks — completed in the saved checkpoint

- Smoke test: one development pair, two input records, all three workflows.
- Pilot: four development pairs (two per language), eight input records and 24 summary/evaluation records. 22 pilot judge records passed schema validation and two were missing/failed. Pilot results are not included in the held-out metrics.
- Offline regression suite: 43 tests passed in the saved checkpoint run. These tests validate software behavior; they do not demonstrate model accuracy.
- A separate 15-case stress suite was implemented for controlled factual-error detection. Stress-test results must remain separate from naturally generated summary results.

## 6. Exploratory held-out evaluation — completed, but not human-validated

The saved held-out run used `gemini-3.5-flash-lite` for generation and `gemini-2.5-flash` for LLM-judge evaluation. The results below are macro means over 68 scored summaries per method.

| Metric | M0 Standard | M1 Fact-first | M2 Verify-correct |
|---|---:|---:|---:|
| Proxy precision | 0.978 | 0.997 | 1.000 |
| Proxy recall | 0.708 | 0.749 | 0.682 |
| Project-defined proxy-F1 | 0.776 | **0.826** | 0.770 |
| Judge-labelled non-supported rate | 0.022 | 0.003 | 0.000 |
| Mean summary length (tokens) | 45.40 | 44.91 | 39.46 |
| Compression ratio | 0.176 | 0.173 | 0.152 |
| Mean workflow latency | 3.92 s | 6.02 s | 10.93 s |

Interpretation recorded in the project: M1 had the highest project-defined proxy-F1. M2 had the highest judge-derived precision and the lowest judge-labelled non-supported rate, but also lower proxy recall and higher total latency. M2's 10.93 s is the full workflow time including M1; the incremental M2 stage was approximately 4.90 s.

**Metric warning:** the project-defined macro proxy-F1 combines claim-based precision with fact-based recall. It is not conventional pooled micro-F1. Precision/recall/factuality values are automated estimates, not human gold-standard measurements.

## 7. Annotation and code-mix review — pending genuine human validation

- The saved key-fact file contains 206 LLM-suggested facts. 191 passed an exact-quote substring check and 15 did not.
- No completed human reviewer decisions, reviewer IDs or review-completion attestations were present in the saved checkpoint.
- The AI-assisted first-pass review sidecar is preserved under `data/ai_assisted_review/`. It is explicitly **not** human annotation and was not used as human validation.
- Exact substring presence does not prove that a quote entails a fact or that the fact is salient.
- No fluent human semantic-equivalence review of the generated code-mixed pairs, blinded human summary annotations or inter-annotator agreement is recorded.

## 8. Research paper — revised draft included

A revised seven-page IEEE-conference-style paper is included in both editable Word and PDF formats under `paper/`. It reports the exploratory checkpoint, describes the methods and measures, and discusses limitations. Its layout is IEEE-like; it is not the official IEEE Word template file. The paper includes 24 numbered references.

Before submission, confirm the author affiliation, instructor's formatting requirements and reference details. Preserve the paper's exploratory-results wording; do not present the automated proxy metrics as human-annotated results.

## 9. GitHub preparation — package assembled; publication pending

The repository contains the primary source tree, prompt templates, sampled data and provenance, experiment predictions/evaluations, tables, plots, logs, paper, references, tests, notebooks, AI-review sidecar and this progress record. The package is prepared for upload, but it has **not** been published to a GitHub account.

An alternate compact reconstruction and its matching experiment notebook are retained under `archive/reconstructed_source_candidate/`. Its separate offline test suite also passed 30 tests in the local check. It is kept separate because it represents a distinct source snapshot; do not overwrite the root implementation with that archived tree without reviewing the differences and rerunning experiments.

## 10. Remaining work

1. Complete genuine fluent Hindi/Marathi review of code-mixed variants and key facts; record reviewer decisions honestly.
2. If adopting the alternate reconstruction, rerun the smoke test and pilot on that code before treating the prior saved metrics as reproduced.
3. Recheck model availability and repeat/extend experiments only after review and protocol freeze.
4. Create the presentation slides; no slide deck is included in this repository snapshot.
5. Publish the repository and replace the GitHub URL placeholder in `CITATION.cff`.
6. Confirm licensing and instructor requirements before making the repository public or submitting it.

---

## Interpretation boundaries

- The project checks consistency with the source article, not whether the article itself is true.
- Code-mix variants are synthetic, not naturally occurring code-switched data.
- Script-based CMI is a proxy and can miss English words transliterated into Devanagari.
- All factuality-related held-out measurements described above are LLM-judge-derived and use unvalidated LLM-suggested facts.
- Results are exploratory and tied to one small news sample and one generator/evaluator setup; they should not be generalized to all Indic languages.
