# FactIndic
CSET 346 — Natural Language Processing. Lightweight factuality-aware summarization for Indic and code-mixed inputs. Reconstructed from four recovered Phase 4 files and the project specification; not a copy of Claude's missing files.

## Quick start (recommended)
1. Download this ZIP and `experiments.ipynb` separately. Open https://colab.research.google.com/ and upload the notebook (File → Upload notebook).
2. Run sections A and B in order. Upload `FactIndic.zip` when requested. CPU runtime is sufficient. Add `GEMINI_API_KEY` to Colab Secrets (enable notebook access), or enter it privately when prompted. Obtain your key at https://aistudio.google.com/apikey. Choose actual model IDs from the live listing; pricing/quotas are your account's responsibility. Do not upload keys to chat.
3. Stop after the smoke-test display if anything fails. If it works, run C (four-pair pilot) and D (download checkpoint). Send the checkpoint for inspection before freezing settings or running the full experiment. Do not use Run All.
4. After pilot review, run section E; review code-mixed variants and key facts with real fluent speakers, upload reviewed CSVs, and run held-out experiment only after methodology is frozen. Section F supports blinded human review.

## Local use (Python 3.10+)
```sh
python -m pip install -r requirements.txt
python -m pytest -q tests
cp .env.example .env  # fill key/models privately
python -m src.llm_client --list
python -m src.llm_client --check
python -m src.dataset sample
python -m src.dataset codemix --split dev --per-lang 1
python -m evaluation.run_experiments run --split dev --name smoke --langs hi --limit-pairs 1 --paired-only
streamlit run app.py
```

## Methodology
M0 basic summary; M1 fact extraction and grounded summary in one call; M2 reuses M1 and performs numerical/date warnings plus LLM claim checking, evidence-guided revision, and deterministic re-checks. Internal verdicts refer to M1, not M2. The separate evaluator independently assesses every output. A flagged summary is not guaranteed correct. All methods use the same generation model and output language. Default Hindi and Marathi; language choice and review availability must be finalized before held-out testing.

XL-Sum: 25 sampled original articles per language, 5 dev and 20 held out; generate paired variants. Main test maximum 80 inputs × 3 methods = 240 summaries, plus code-mixing, key-fact suggestions, evaluator calls, optional stress testing and retries. Use validated pairs only for confirmatory results; report coverage and failures. Script-based CMI is only a proxy, not valid for Romanized Hinglish. Use `python -m src.dataset romanize` for supplementary dev samples, and run `evaluation.run_experiments run --split supplementary --name romanized` separately. English and noisy input are accepted by the demo; output defaults to the chosen Indic language. ROUGE is secondary. Precision is supported claims / all claims; recall is retained human-approved facts / approved facts; F1 harmonizes these different units as a project-specific aggregate. No approved facts means recall and F1 are undefined. Timing for M2 includes M1. No training or GPU.

## Deliverables and limitations
See STATUS.md, original assignment, and paper/literature_matrix.md. Research paper and slides are pending actual results. Dataset download, live API, model IDs, human labels and actual metrics remain unverified. Offline fixtures do not measure model performance. The bibliography has 22 publication records checked; complete official page/DOI fields before final IEEE submission. Data license: XL-Sum CC BY-NC-SA 4.0; cite original source and respect share-alike when distributing derived data.
