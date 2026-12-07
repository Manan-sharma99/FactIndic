# Data directory

- `processed/` contains the sampled XL-Sum records, original/code-mixed pair exports and `sampling_log.json`.
- `annotations/` contains blank annotation templates, guidance and LLM-suggested key facts. The key facts are **not human validated**.
- `ai_assisted_review/` contains supplementary AI-first-pass suggestions. These are also **not human annotations** and must not be imported as approved reviewer decisions.

Dataset provenance, pinned revision, sample construction and licence: see [`../DATASET_SOURCES.md`](../DATASET_SOURCES.md). The root project's MIT licence does not relicense XL-Sum/BBC text.
