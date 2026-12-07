# FactIndic — reconstruction status
- Recovered config.py, src/dataset.py, src/llm_client.py and src/pipeline.py, with targeted integration fixes (cache identity, mock cache isolation, evidence-flag handling, stale variant approvals and resume checks).
- Reconstructed preprocessing, M0/M1/M2, seven prompts, evaluation, blinded annotation, stress fixtures, Streamlit demo, Colab notebook and tests. No missing Claude module was represented as recovered.
- 30 offline tests passed in this reconstruction (not Claude's reported 60). No real data/API calls or experimental scores.
- 22 academic publication records checked: titles, authors, publication year and official links; BibTeX needs final page/DOI enrichment. No full-text review of all 22 claimed.
- Next: Colab sections A–B; inspect one dev pair; then C–D; send checkpoint. Do not freeze before pilot review.
- Outstanding: live XL-Sum and Gemini integration, reviewer availability and genuine labels, final experiment, independent human evaluation, IEEE Word/PDF paper (minimum six pages, ≥20 references), presentation and GitHub submission.
- Known limitations: CMI is a script proxy; number/date/currency matching is heuristic and does not prove semantic entailment; M2 claims assess the draft, not the corrected summary; same-family automated evaluation may be biased; token logs are successful-stage counts and may undercount retries or auxiliary requests; no live Streamlit or Colab execution tested here. No fabricated scores or results.
