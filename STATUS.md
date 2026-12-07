# FactIndic — implementation and experiment status

**Snapshot:** 7 December 2026  
**Repository state:** complete upload bundle prepared; GitHub publication still pending.

## Implemented and saved

- CSET 346 FactIndic research project for Hindi, Marathi and synthetic Indic-English code-mixed inputs.
- XL-Sum sampling, source provenance, paired records, source sentence numbering, preprocessing and script-balance CMI screening.
- Three prompt workflows: M0 standard, M1 fact-first, and M2 verification/correction of the exact M1 draft.
- Independent LLM-judge evaluation, metric calculations, sample-flow reporting and exploratory analysis.
- Gemini API client, structured JSON checks, retry/cache/resume support, run/freeze metadata and logs.
- Streamlit comparison/inspection interface and Google Colab notebook.
- Annotation templates, guidelines and separate AI-assisted first-pass review files.
- Saved predictions/evaluations, CSV result tables, plots, freeze metadata and project logs.
- Revised seven-page IEEE-conference-style Word/PDF paper with 24 references.
- Offline regression tests: 43 passed in the saved checkpoint test run.

## Saved exploratory run

- 50 originals: 25 Hindi and 25 Marathi (five development and 20 held-out per language).
- 36 successful held-out code-mix candidate generations; four generation failures.
- 15 of the 36 successful candidates passed deterministic screening; 21 were flagged.
- 34 complete pairs retained for paired analysis (17 Hindi and 17 Marathi).
- 216 held-out summary/evaluation records attempted; 212 judge records passed schema validation and four failed/missing. The complete-pair analysis includes 204 scored summaries (68 per method).
- M1 obtained the highest project-defined macro proxy-F1 (0.826). M2 had the highest judge-derived precision (1.000) and lowest judge-labelled non-supported rate (0.000), but lower proxy recall and higher full-workflow latency.

## Validation limits that remain

- 206 key facts are unvalidated LLM suggestions; 191 passed an exact-quote string check and 15 did not. No human review completion attestations are recorded.
- The AI-assisted review sidecar is supplementary only; it is not human annotation.
- Code-mixed variants have not received fluent human semantic-equivalence validation.
- Factuality and semantic scores are LLM-judge-derived. The recall/proxy-F1 references are unvalidated LLM-suggested facts, not gold labels.
- The project-defined macro proxy-F1 is not conventional pooled micro-F1.
- Four judge failures led to exclusion of two incomplete pairs. Report coverage and failures with the results.
- Script CMI is not full lexical language identification; Romanized/transliterated English can be missed.
- The saved metrics are exploratory, tied to one small sample and one model setup, and do not establish real-world factual truth.

## Paper and presentation

- Revised paper: `paper/FactIndic_Research_Paper.docx` and `paper/FactIndic_Research_Paper.pdf`.
- The paper is seven pages and uses an IEEE conference-style two-column layout; it is not the official IEEE Word template file.
- The manuscript lists Manan Sharma and Bennett University, Greater Noida, India. Confirm the exact affiliation and any instructor-specific template requirements before submission.
- Presentation slides are not yet included; see `presentation/README.md`.

## Alternate source snapshot

`archive/reconstructed_source_candidate/` preserves a distinct compact reconstruction with its matching experiment notebook. It is retained for traceability and is not interchangeable with the root source tree or the source behind the saved exploratory result files. Review differences and rerun all experiments before combining the two.

## Next actions

1. Complete genuine human review of code-mix pairs and key facts, or clearly retain the project as exploratory if review is not feasible.
2. Decide whether the alternate reconstruction will replace or remain separate from the root implementation; any switch requires a fresh smoke test/pilot and rerun for reproducibility.
3. Create the presentation deck.
4. Publish the repository using `UPLOAD_TO_GITHUB.md` and replace the GitHub URL placeholder in `CITATION.cff`.
5. Check data licensing and instructor submission requirements before public release.
