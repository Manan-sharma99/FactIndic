# Reproducibility guide

## What is frozen

The run manifest and `results/freeze.json` record the selected dataset revision, sample IDs, prompt version, model identifiers, temperature, target summary length, seed, and hashes. Saved predictions and evaluator JSONL files are retained so the paper can be reviewed without repeating API calls.

## API configuration

Set `GEMINI_API_KEY`, `GEMINI_MODEL`, and `EVAL_MODEL` in a local `.env` file or Colab Secrets. Never commit `.env`, API keys, access tokens, or personal credentials. The example file contains blank values only.

The recorded model IDs were `gemini-3.5-flash-lite` for generation and `gemini-2.5-flash` for evaluation. Model availability can change; check current provider documentation before attempting a fresh run.

## Reproduce software checks

```bash
pip install -r requirements.txt
pytest -q
```

## Inspect existing results

Use the saved files in `results/predictions/`, `results/tables/`, and `results/plots/`. Reading the saved outputs does not require an API key.

## Re-run API experiments

The evaluation CLI is implemented in `evaluation/run_experiments.py`. Inspect its `--help` output and `README` notes before invoking commands. Re-running may consume API quota and may produce different outputs if provider model versions change.

## Limits

The current checkpoint is exploratory, not a human-annotated benchmark. Exact-quote substring checks are not entailment checks. The code-mix deterministic screen is not semantic validation. The project uses one generator/evaluator configuration and a small held-out sample.
