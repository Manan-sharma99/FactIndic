# Reproducibility Guide

## Frozen run
The experiment manifest is `results/freeze.json`. It records the generation/evaluation model IDs, prompt version, decoding settings, dataset/sample identifiers and hashes. The saved predictions and evaluations are in `results/predictions/`; derived tables and plots are in `results/tables/` and `results/plots/`.

## API credentials
The Gemini API key is not stored in this repository. Configure `GEMINI_API_KEY` through a local `.env` file or Colab Secrets. Never commit `.env`, notebook outputs containing secrets, or API request headers.

## Re-running
The saved held-out experiment is already available. Do not re-run it merely to inspect the results; model calls may consume quota and produce non-identical outputs if settings or model versions change.

To reproduce from source:
1. Install dependencies from `requirements.txt`.
2. Set API credentials securely.
3. Check `config.py` and `results/freeze.json`.
4. Use the notebook `notebooks/experiments.ipynb` as the guided Colab workflow.
5. Use the command-line entry points in `evaluation/run_experiments.py` for the frozen workflow.
6. Record any changes to prompts, model IDs, temperature, sample IDs or preprocessing as a new run. Do not overwrite the existing frozen results.

## Evaluation caveats
- Key facts in `data/annotations/key_facts_review.csv` are LLM suggestions, not human-approved ground truth.
- Code-mixed variants are synthetic Gemini-generated rewrites.
- Automatic screening is not semantic validation.
- The Gemini evaluator is a model-based judge and can make mistakes.
- The project-defined macro proxy-F1 is not conventional pooled F1.
- See `paper/RESULTS_REVIEW.md` for the full limitations and interpretation.

## Tests
Run offline regression tests:

```bash
pytest -q
```

Passing software tests does not establish the accuracy of the model outputs or validity of the proxy annotations.
