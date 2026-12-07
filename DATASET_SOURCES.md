# Dataset Sources and Provenance

## Primary dataset: XL-Sum

FactIndic uses the Hindi and Marathi configurations of **XL-Sum**.

- Hugging Face dataset: https://huggingface.co/datasets/csebuetnlp/xlsum
- Dataset source repository: https://github.com/csebuetnlp/xl-sum
- Dataset paper: https://aclanthology.org/2021.findings-acl.413/
- DOI: https://doi.org/10.18653/v1/2021.findings-acl.413
- Licence stated on the dataset card: **CC BY-NC-SA 4.0**
- Underlying news source described by the dataset card: BBC news articles.

XL-Sum provides article/summary pairs in multiple languages, including Hindi and Marathi. FactIndic selected source articles from this dataset; it did not collect original news articles independently.

## Exact source snapshot used

The run manifest at `data/processed/sampling_log.json` records:

| Setting | Value |
|---|---|
| Dataset repository | `csebuetnlp/xlsum` |
| Revision | `651dcf16e996d411b12f0bb7b8fc671788f24193` |
| Source split | `test` |
| Language configurations | `hindi`, `marathi` |
| Article length filter | 150–450 words |
| Random seed | 42 |
| Sample per language | 25 |
| Development per language | 5 |
| Held-out per language | 20 |
| Total originals | 50 |

The source parquet filenames are recorded in the sampling manifest:
- `hindi/xlsum-test.parquet`
- `marathi/xlsum-test.parquet`

## How the code-mixed data was made

The 36 successful held-out code-mixed variants were **generated from selected XL-Sum source articles** using the project's Gemini-based code-mixing prompt. Four generation attempts failed. These variants are synthetic experimental inputs; they are not a pre-existing code-mixed dataset and should not be described as human-authored or naturally occurring code-switching.

The project ran deterministic screening (script balance, number preservation, length ratio and identity checks). Such checks do not prove semantic equivalence. Human review by fluent Hindi and Marathi speakers was not completed.

## Reproducing the dataset selection

1. Read `config.py` and `data/processed/sampling_log.json`.
2. Load the pinned XL-Sum revision and the Hindi/Marathi `test` configurations.
3. Apply the recorded 150–450 word article-length filter.
4. Reproduce the deterministic sample using seed 42 and the recorded article IDs in the sampling manifest.
5. Keep the development and held-out IDs separate; do not move paired original/variant examples across splits.

The processed CSV files are included as project artifacts for inspection. For a fresh reproduction, use the upstream dataset at the pinned revision rather than treating the CSV exports as the canonical source.

## Licence and redistribution

The XL-Sum dataset card states **CC BY-NC-SA 4.0** and notes that copyright in dataset contents belongs to the original copyright holders. Read the terms before redistributing source-derived text or derived datasets. This repository's source code licence does not replace or override XL-Sum's terms or the rights of the original news publishers.

Dataset licence: https://creativecommons.org/licenses/by-nc-sa/4.0/

## Citation

Hasan, T., Bhattacharjee, A., Islam, M. S., Mubasshir, K., Li, Y.-F., Kang, Y.-B., Rahman, M. S., and Shahriyar, R. (2021). “XL-Sum: Large-Scale Multilingual Abstractive Summarization for 44 Languages.” *Findings of the Association for Computational Linguistics: ACL-IJCNLP 2021*, 4693–4703. https://doi.org/10.18653/v1/2021.findings-acl.413
