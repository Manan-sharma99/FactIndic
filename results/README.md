# Saved exploratory results

- `predictions/`: saved M0/M1/M2 generation outputs and evaluator JSONL files.
- `tables/`: aggregate, condition-level, paired and per-summary CSV outputs.
- `plots/`: generated metric and latency charts.
- `logs/`: API attempt, call and error records. Model caches are intentionally excluded.
- `freeze.json`: frozen experiment configuration and hashes.

The primary complete-pair analysis contains 34 pairs (17 Hindi, 17 Marathi), 68 input documents and 204 scored summaries (68 per method). The wider run attempted 216 summary/evaluation records; four judge records failed/missed, affecting two pairs that were excluded from complete-pair analysis.

These are exploratory model outputs. See `../paper/RESULTS_REVIEW.md` and `../PROJECT_PROGRESS.md` before interpreting or reusing any metric. The results use LLM-judge estimates and unvalidated LLM-suggested key facts; they are not human-gold-standard measurements.
