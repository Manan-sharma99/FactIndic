# FactIndic file index

Use this page to find each deliverable. All paths below are relative to the repository root.

## Main deliverables

- [Research paper — Word](paper/FactIndic_Research_Paper.docx)
- [Research paper — PDF](paper/FactIndic_Research_Paper.pdf)
- [Project progress record](PROJECT_PROGRESS.md)
- [Current implementation status](STATUS.md)
- [Upload instructions](UPLOAD_TO_GITHUB.md)
- [Assignment brief](PJ_06.pdf)

## Code and prompts

- [`src/`](src/) — pipeline, dataset, preprocessing, summarizer, verifier, and Gemini client.
- [`evaluation/`](evaluation/) — metrics, judging, annotation, experiment runner, analysis, and stress tests.
- [`prompts/`](prompts/) — saved prompt variants used by the workflows.
- [`tests/`](tests/) — offline regression tests.
- [`app.py`](app.py), [`config.py`](config.py), [`requirements.txt`](requirements.txt) — app, configuration, dependencies.

## Data and experiment outputs

- [`data/processed/`](data/processed/) — sampled source records, code-mixed variants, and sampling manifest.
- [`data/annotations/`](data/annotations/) — annotation templates and review files.
- [`data/ai_assisted_review/`](data/ai_assisted_review/) — separate AI-generated first-pass suggestions; not human annotations.
- [`results/predictions/`](results/predictions/) — saved model outputs and judge outputs.
- [`results/tables/`](results/tables/) — metric and sample-flow CSVs.
- [`results/plots/`](results/plots/) — generated experiment charts.
- [`results/logs/`](results/logs/) — API attempts, calls, and errors.

## Notebooks, versions, and history

- [Notebook index](notebooks/README.md) — direct links to notebook files.
- [Original project bundles](archive/original_bundles/) — original checkpoint ZIPs.
- [Loose source files](archive/loose_source_files/) — separately supplied Python/CSV/notebook files.
- [Earlier paper drafts](archive/paper_drafts_and_exports/) — superseded papers and exports.
- [Progress evidence screenshots](docs/progress_evidence/) — supplied screenshots of work in progress.
- [Archive guide](archive/README.md) — explains which versions should not be mixed.

## Presentation

No completed presentation deck was present among the saved source artefacts. The folder [`presentation/`](presentation/) contains a README with the planned slide content; slides remain a pending deliverable.
