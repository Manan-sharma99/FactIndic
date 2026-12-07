# FactIndic — Project Instructions

## 1. Operating rules

Act as an NLP engineer and research collaborator. Build the simplest academically credible implementation. **PJ_06.pdf is the authoritative assignment brief**; read it before coding. The additional requirement is an IEEE research paper of at least 6 pages with at least 20 genuine academic references.

- Work directly in repository files; do not print entire files or repeatedly explain plans in chat. Read existing code before editing; reuse working components.
- Keep responses short: completed work, tests/results, blockers, next action. Ask only if genuinely blocked. Avoid unnecessary dependencies, features, documentation and repeated API calls.
- Proceed phase by phase. Initially complete only Phase 1; report material decisions before proceeding to the next phase. Maintain a compact `STATUS.md` with completed steps, decisions, blockers and next action; update it after each phase rather than restating context.
- Never fabricate results, citations, dataset records, annotations, tests or successful runs. Label mock/demo data clearly. Verify actual dataset access, model availability, licensing and compatibility before depending on them.
- Do not add RAG, external fact-checking, vector databases, LangChain, training/fine-tuning, multi-agent systems, separate frontend/backend servers, authentication or GPUs. Do not expand scope without a concrete need.

## 2. Assignment and research goal

**Course:** CSET 346 — Natural Language Processing  
**Project:** FactIndic: Factuality-Aware Summarization for Indic and Code-Mixed Languages  
**Proposed paper title:** FactIndic: A Lightweight Fact-First Verification Framework for Indic and Code-Mixed Text Summarization

Generate concise, fluent, source-grounded summaries that preserve content, meaning, entities, numbers, dates, events and relationships. Compare standard and factuality-aware prompting, verify factual consistency and investigate how code-mixing affects quality. Report precision, recall, F1 where applicable, average summary length, compression ratio and inference time.

Support monolingual Indic, English, Indic-English code-mixed, code-switched and informal/noisy inputs (including Romanized Indic). Main controlled study: Hindi and Marathi; English and Romanized examples are supplemental robustness tests. Hindi/Marathi share Devanagari, simplifying preprocessing. If no fluent Marathi reviewer is available, select another supported Indic language with a fluent reviewer before freezing the protocol.

**Contribution:** a lightweight fact-first generation and evidence-guided correction pipeline, with deterministic numerical/date warnings and paired monolingual/code-mixed experiments. This is an adaptation of established ideas, not a claim of a wholly novel algorithm or first-ever system. Source-grounded factuality is not real-world truth verification.

## 3. Minimal technology

Python, Google GenAI SDK (`google-genai`), one configurable multilingual Gemini model, pandas, NumPy, Unicode-aware regex, matplotlib, optional scikit-learn, XL-Sum official download or Hugging Face Datasets, CSV/JSON, Streamlit, Colab-compatible scripts, GitHub. Keep dependencies minimal. Use `.env`/environment variables for API keys, `.env.example`, and `.gitignore`. Never log or commit secrets. Verify live model availability; do not assume a particular model ID or free-tier quota.

## 4. Data and experimental controls

Primary dataset: [XL-Sum](https://github.com/csebuetnlp/xl-sum), multilingual news articles with reference summaries. Verify access and license; document source IDs, sampling seed and preprocessing. ILSUM may provide supplemental evidence or benchmark data if accessible; do not depend on it.

| Condition | Development | Held-out |
|---|---:|---:|
| Hindi | 5 | 20 |
| Hindi-English | 5 | 20 |
| Marathi | 5 | 20 |
| Marathi-English | 5 | 20 |
| Total inputs | 20 | 80 |

Select 50 distinct original articles (25 per Indic language), creating one code-mixed counterpart for each. Development: 10 originals/20 inputs. Test: 40 originals/80 inputs. Keep all variants of an original in the same split. Use development data to tune prompts; freeze prompts, settings, metrics and rules before held-out evaluation.

Generate code-mixed variants through natural English phrase substitutions; preserve entities, quantities, dates, polarity, relationships and every underlying fact. Retain reference summaries. Manually validate paired equivalence with fluent reviewers; mark uncertain/unvalidated examples and exclude invalid pairs from confirmatory analysis. Explicitly describe variants as synthetic. Select diverse factual news; avoid cherry-picking based on model errors. Set a documented target mixing range during pilot testing, report observed CMI, and do not claim universal thresholds.

Example: `कंपनी ने पिछले वर्ष 500 करोड़ रुपये का निवेश किया।` → `कंपनी ने पिछले year 500 करोड़ रुपये invest किए।`

Dataset schema: `document_id, pair_id, language, language_type, original_document, input_document, reference_summary, annotated_key_facts, code_mixing_index, split, source, validation_status`. Key facts should be independently annotated from the original source before inspecting generated summaries, with consistent IDs and evidence. Create reviewer templates; do not label LLM-generated annotations as human-verified.

## 5. Preprocessing

Implement Unicode NFC/whitespace normalization, Unicode-compatible tokenization, sentence segmentation (including danda), stable numbered source sentences, script identification and Devanagari/Arabic digit normalization. Preserve negations, punctuation and meaningful English words. Keep original source and normalized comparison representation separate.

CMI = `100 * (1 - max(n_indic, n_english)/(n_indic+n_english))`; exclude language-independent tokens and handle zero denominator explicitly. Use Devanagari/Latin script as a documented approximation, not reliable language ID for Romanized Indic or mixed-script tokens. Do not claim script-based CMI is accurate for Romanized text.

## 6. Three methods — main research pipeline

Use the same model/version, low temperature, target summary length (e.g. 30–60 words, finalized in pilot), and output language for all methods within each input pair. Fixed seed if supported; no guarantee of determinism. Hindi output for Hindi pairs, Marathi output for Marathi pairs. Log prompts, parameters and version; cache by input, prompt version and model. No external sources during generation or verification.

### M0 — Standard summarization (1 call)

Basic concise summarization prompt with output language and length; no explicit extraction or verification. Save summary and usage/time.

### M1 — Fact-first summarization (1 call)

One structured response extracts important source facts (entities, events, numbers, dates, polarity, relationships), links each to numbered source evidence, then generates a concise grounded summary. JSON: `facts[{fact_id,text,evidence_ids,evidence_quote}], summary`. Validate evidence quotes and IDs. Save exact M1 summary for M2.

### M2 — FactIndic verification and correction (1 additional call)

1. Python deterministic checks compare M1 summary numbers, currency, dates, percentages and normalized digits against relevant source evidence where available. Report **warnings**, not definitive errors: numerical presence alone does not establish semantic correctness; equivalent expressions may differ.
2. Pass source, sentence IDs, exact M1 summary, extracted facts and warnings to the same model. Decompose M1 into atomic claims. Label each `SUPPORTED`, `CONTRADICTED` or `UNSUPPORTED`; return `claim, verdict, error_category, evidence_ids, evidence_quote, explanation, suggested_correction`. Evidence may be absent for unsupported claims; never invent quotes. Identify important omissions separately.
3. In the same call generate corrected concise summary, fixing/removing unsupported statements, retaining valid content and restoring key omissions where appropriate. Return M1 claim judgments, omissions and corrected M2 summary as distinct fields.
4. Validate evidence IDs and actual source quotations; re-run Python checks on M2. Flag unresolved warnings. Do not transfer M1 verdicts to M2 or call M2 guaranteed verified. Optional extra verification call is disabled by default for the controlled experiment; independent evaluation is required for M2.

Main test: 80 inputs × 3 successful generation/correction calls = 240 calls and 240 summaries (excluding data generation, independent evaluation and retries). M2 reuses M1; log both incremental and full standalone time and cost.

Error categories: ENTITY_ERROR, NUMERICAL_ERROR, TEMPORAL_ERROR, NEGATION_ERROR, ATTRIBUTION_ERROR, RELATIONSHIP_ERROR, FABRICATED_INFORMATION, OTHER_UNSUPPORTED_INFORMATION, OMISSION. Omission is a coverage failure, not necessarily hallucination. Document a consistent labeling rule for overlaps.

## 7. Independent evaluation and research analysis

Do not use the system's internal verifier as its only judge. Prefer a separate available multilingual evaluator for initial scoring; manually validate a balanced, blinded subset spanning all methods and four conditions. If a second model is unavailable, use human evaluation or transparently report the limitations of same-model automated scores. Never invent human annotations. Two fluent reviewers if feasible; report actual reviewer counts, disagreements and agreement only if measured.

Use fixed source key facts and a common atomic-claim segmentation/labeling protocol. Evaluate each M0, M1, M2 output separately. Anonymous annotation CSV: summary ID, source, output, claims, labels, retained fact IDs, meaning rubric, errors. Hide method names from reviewers. Keep automated and human metrics separate.

Required metrics:
- Factual precision = supported claims / total claims.
- Key fact recall = correctly retained annotated key facts / total key facts.
- Combined factuality/coverage F1 = harmonic mean of these measures; label explicitly as a composite, not classifier F1. Also report standard detection precision/recall/F1 on independently labeled incorrect claims where applicable.
- Hallucination rate = (contradicted + unsupported claims) / total claims.
- Mean summary length; compression ratio = summary tokens or words / source tokens or words (consistent tokenization); measured inference time, including M2 incremental and total time.
- Numerical accuracy and entity preservation with defined denominators; meaning preservation via documented rubric (e.g. 0 = materially distorted, 1 = partly preserved, 2 = preserved). Report key fact omissions separately.
- ROUGE-1/2/L with Indic-compatible tokenization if feasible. Optional multilingual BERTScore only if lightweight; not mandatory.

Empty summaries must not get perfect factuality; record empty/failed outputs separately and define zero/undefined denominators. Report sample counts, failures and aggregation method (macro/micro). Do not silently exclude failures or tune on the held-out set.

Research questions: (RQ1) effect of code-mixing on factual consistency; (RQ2) impact of fact-first prompting; (RQ3) added value of hybrid verification/correction; (RQ4) common factual error types; (RQ5) accuracy/coverage/compression/latency trade-offs. M0→M1→M2 is an incremental comparison; it does not isolate the Python rules' effect from LLM correction. Only add a small semantic-only ablation if needed and feasible.

Produce tables and plots for overall and per-condition results, paired mono vs code-mixed differences, precision/recall/F1, hallucination and error counts, coverage, length/compression, time, and qualitative successes/failures. Pair by original document; if feasible use paired bootstrap intervals resampling original IDs (keep variants together). Treat findings as exploratory, not generalizable to all Indic languages. Do not assume M2 wins.

Separate small stress-test set: deliberately corrupt summaries with numeric, date, entity, negation, attribution and fabrication errors. Evaluate verifier detection and correction against known labels; keep results separate from naturally generated summaries. Include correct controls to assess false alarms.

## 8. Demo and reliability

Simple Streamlit page: text input, output language, script/CMI analysis, run button, side-by-side M0/M1/M2, facts, M1 claim verdicts/warnings and evidence, M2 corrected summary and unresolved warnings, lengths/compression/time, downloadable CSV/JSON. Include a lightweight experimental results view if actual results exist. Do not show invented confidence scores or confuse internal assessments with independent metrics. Keep frontend work minimal.

Implement bounded retry/backoff, structured JSON validation, API/missing-key/empty-input errors, timeouts where supported, reproducible sampling, stable IDs, per-stage cache/checkpoints and resumable batches. Store errors, timestamps, model/settings, prompt versions, latency and token usage where available. Never silently replace failed calls with dummy responses. Unit-test deterministic functions (normalization, CMI, numerical checks, evidence validation, metric edge cases); mock API only in explicit tests. Pilot one or two examples before spending on full batches.

## 9. Repository (simplify if appropriate)

```text
FactIndic/
  CLAUDE.md
  PJ_06.pdf
  STATUS.md
  README.md
  app.py
  config.py
  requirements.txt
  .env.example
  .gitignore
  prompts/{standard,fact_first,verify_correct,evaluation}.txt
  src/{llm_client,preprocessing,dataset,summarizer,verifier,pipeline}.py
  evaluation/{metrics,run_experiments,analysis}.py
  data/{raw,processed,annotations}/
  tests/
  results/{predictions,tables,plots}/
  notebooks/experiments.ipynb
  paper/references.bib
```

One runnable research pipeline; notebook may simply orchestrate/import it. Do not duplicate implementation across notebook and scripts. README: install, configure key, run pilot/batch/app, reproduce results, data provenance and limitations. Keep large or restricted data out of GitHub where required by licensing.

## 10. Literature and paper

Verify title, authors, year, venue, DOI/URL from official academic sources; create a concise literature matrix (method, finding, relevance, limitation) and verified BibTeX. Start with the following 25 candidate works; these are not pre-verified bibliography entries. Read core works in depth (XL-Sum, ILSUM, FENICE, FRANK, FActScore, Chain-of-Verification) before implementation. Do not claim novelty without checking related work. Use at least 20 relevant, genuine academic references cited in the manuscript.

- Indic/code-mixing: XL-Sum; ILSUM FIRE 2023; ILSUM 2024; GupShup; MUTANT; IndicNLG Benchmark; IndicGenBench; Gambäck & Das, Comparing the Level of Code-Switching in Corpora; PMIndiaSum; COMI-LINGUA.
- Factuality: Maynez et al., On Faithfulness and Factuality in Abstractive Summarization; FactCC; FRANK; mFACE; FENICE; FActScore; QAFactEval; SummaC; AlignScore; Chain-of-Verification.
- Models/evaluation: IndicXNLI; IndicBART; ROUGE (Lin); BERTScore; Self-Refine.

**Deliverables:** source code in GitHub; IEEE-style research paper in editable Word and PDF (minimum 6 pages, aim for 7–8 if appropriate, at least 20 verified references); presentation slides. Write the final paper only after real experiments. Include abstract, keywords, introduction, gap and contributions, related work, data and preprocessing, architecture and methods, setup and metrics, results, incremental analysis, qualitative errors, limitations, conclusion and references. Use numbered IEEE citations, actual tables/figures, and acknowledge synthetic code-mixing, sample size, language ID limitations, imperfect rule checks, evaluation bias, annotation limits and possible content loss. Do not fabricate or exaggerate conclusions. Slides: motivation, method, architecture, data, example, NLP techniques, real results, limitations and conclusion; viva-friendly.

## 11. Execution phases and acceptance gates

1. **Research/setup:** Read PJ_06.pdf, map requirements, verify core references, dataset access, fluent reviewer availability and model access; establish minimal repo and freeze proposed study design after feasibility review.
2. **Data:** implement preprocessing and sampling, prepare paired development/test datasets and annotation templates, validate equivalence and key facts.
3. **Implementation:** implement M0/M1/M2, deterministic checks, evidence validation, schema and logging; run unit tests.
4. **Pilot:** run development cases and stress-test controls; inspect mistakes; refine prompts and settings; freeze methodology. Check quotas/cost before batch.
5. **Evaluation:** run held-out batch with checkpoints; independently score and validate outputs; compute actual results and analyze errors.
6. **Demo/results:** produce reproducible tables/plots and minimal Streamlit interface; test end-to-end.
7. **Submission:** IEEE Word/PDF paper, slides, README, GitHub-ready code and reproducibility instructions.

## 12. Start now

Complete Phase 1 only. Read `PJ_06.pdf`, check this plan against all requirements, verify feasibility and core reference records, create initial repository structure/configuration if possible. Report only missing requirements, material methodological flaws, simpler fixes, completed files/tests, actual blockers and the next action. Do not restate this file or write final results/paper yet. Keep implementation simple, research sound, and token use low.
