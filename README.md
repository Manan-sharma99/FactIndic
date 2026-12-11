# FactIndic
### Factuality-Aware Summarization for Indic and Code-Mixed Languages

**Course:** CSET 346 — Natural Language Processing  
**Author:** Manan Sharma  
**Institution:** Bennett University  
**Instructor:** Dr. Geetanjali Singh

FactIndic is a research project focused on improving the factual consistency of automatic summarization for Indic and code-mixed languages. The project explores prompt engineering, source-grounded fact extraction, claim-level verification and correction to reduce unsupported information in generated summaries.

The primary languages considered are **Hindi and Marathi**, along with synthetically generated Indic-English code-mixed text.

---

## Table of Contents

1. [Introduction](#introduction)
2. [Research Objectives](#research-objectives)
3. [System Architecture](#system-architecture)
4. [NLP Pipeline](#nlp-pipeline)
5. [Summarization Workflows](#summarization-workflows)
6. [Dataset and Experimental Setup](#dataset-and-experimental-setup)
7. [Evaluation Metrics](#evaluation-metrics)
8. [Experimental Results](#experimental-results)
9. [Technology Stack](#technology-stack)
10. [Repository Structure](#repository-structure)
11. [Installation and Setup](#installation-and-setup)
12. [Running the Application](#running-the-application)
13. [Limitations and Future Work](#limitations-and-future-work)
14. [Research Paper](#research-paper)
15. [Dataset Attribution](#dataset-attribution)
16. [Citation](#citation)

---

## Introduction

Large Language Models can generate fluent and readable summaries, but they may also introduce factual errors, omit important details or change the meaning of the original source.

These problems become particularly challenging when processing Indic languages and code-mixed content, where multiple scripts and languages may appear within the same document.

FactIndic explores a factuality-aware summarization framework that combines NLP preprocessing, prompt engineering, atomic fact extraction and verification.

The project compares three summarization workflows to investigate how fact-first generation and verification affect factual consistency, information retention, summary length and inference time.

## Research Objectives

The primary objectives are:

- Preserve important information from the original source.
- Maintain semantic meaning during summarization.
- Reduce unsupported or contradictory claims.
- Preserve named entities, numbers, dates and relationships.
- Support Hindi, Marathi and Indic-English code-mixed text.
- Compare standard summarization against fact-first and verification-based approaches.
- Evaluate factual consistency, content retention and computational efficiency.

---

## System Architecture

FactIndic follows a multi-stage architecture combining Indic-language text processing, fact extraction, prompt-based generation, factuality verification and evaluation.

### 1. Overall Architecture

```mermaid
flowchart TD
    A["Indic / Code-Mixed Input"] --> B["Input Preprocessing"]
    B --> C["Language Identification"]
    C --> D["IndicBERT Encoder"]
    D --> E["Contextual Embeddings"]
    E --> F["Named Entity Recognition"]
    E --> G["Sentence-Level Semantic Analysis"]
    F --> H["Entity and Relationship Extraction"]
    G --> I["Atomic Fact Extraction"]
    H --> I
    I --> J["Evidence Mapping and Alignment"]
    J --> K["Fact-Aware Prompt Construction"]
    K --> L["LLM-Based Summary Generation"]
    L --> M["Claim-Level Factuality Verification"]
    M --> N["Semantic Similarity Analysis"]
    N --> O["Natural Language Inference"]
    O --> P{"Factual Consistency Check"}
    P -->|Supported| Q["Retain Claim"]
    P -->|Contradicted| R["Flag and Correct"]
    P -->|Unsupported| S["Remove or Regenerate"]
    R --> T["Summary Refinement"]
    S --> T
    Q --> U["Final Summary"]
    T --> U
    U --> V["Evaluation Module"]
    V --> W["Precision / Recall / F1 / ROUGE"]
    W --> X["Performance Analysis and Visualisation"]
```

### 2. NLP Processing Components

| Component | Technique | Purpose |
|---|---|---|
| Text Preprocessing | Unicode normalisation and tokenisation | Clean and standardise input text |
| Language Identification | Indic language and code-mix detection | Identify language patterns |
| Contextual Representation | IndicBERT | Represent contextual meaning in Indic text |
| Named Entity Recognition | NER | Identify people, locations, organisations and other entities |
| Sentence Analysis | Sentence segmentation | Divide articles into meaningful units |
| Fact Extraction | Atomic fact extraction | Identify important source information |
| Evidence Mapping | Sentence-level evidence linking | Connect facts to source sentences |
| Summary Generation | Prompt engineering | Generate source-grounded summaries |
| Factuality Verification | Claim-level verification | Identify unsupported or contradictory claims |
| Semantic Validation | Similarity and entailment analysis | Compare summary claims with source evidence |
| Output Refinement | Correction and regeneration | Improve factual consistency |
| Evaluation | Precision, Recall, F1 and ROUGE | Measure summarization performance |

### 3. Enhanced Architecture Design

The following architecture represents the proposed extended design of FactIndic. It illustrates how contextual language representations, entity recognition and semantic verification can be incorporated into the framework.

```mermaid
flowchart TD
    A["Hindi / Marathi / Code-Mixed Input"]
    A --> B["Preprocessing and Normalisation"]
    B --> C["Language Identification"]
    C --> D["IndicBERT Encoder"]

    D --> E["Contextual Embeddings"]
    D --> F["Named Entity Recognition"]

    E --> G["Sentence-Level Feature Extraction"]
    F --> H["Entity and Relationship Tracking"]

    G --> I["Atomic Fact Extraction"]
    H --> I

    I --> J["Evidence Representation"]
    J --> K["Prompt-Based Summarization"]

    K --> L["Claim-Level Verification"]
    L --> M["Semantic Entailment Analysis"]

    M --> N["Factuality Correction"]
    N --> O["Final Summary"]

    O --> P["Evaluation Module"]
    P --> Q["Precision / Recall / F1 / ROUGE"]
```

### 4. Factuality-Aware Verification

The verification stage focuses on identifying whether the information in a generated summary is supported by the original article.

The process considers:

- Claim-level factual support.
- Contradictory information.
- Unsupported statements.
- Missing important facts.
- Changes in numbers, dates and named entities.
- Evidence alignment between summary claims and source sentences.

**Implementation note:** The advanced architecture above describes the planned design direction. The reported experiments currently use deterministic text-processing checks and Gemini-based prompting. IndicBERT embeddings, a standalone NER model and an embedding-based semantic entailment model were not used to produce the reported results.

---

## NLP Pipeline

The system is organised into the following processing stages.

### Stage 1: Text Preprocessing

Input articles are processed to make them suitable for downstream summarization.

Operations include:

- Unicode NFC normalisation.
- Whitespace cleanup.
- Approximate sentence segmentation.
- Sentence ID assignment.
- Unicode-aware token counting.
- Number, date and currency extraction.

### Stage 2: Language and Script Analysis

The project analyses Devanagari and Latin script patterns to understand the script composition of the input.

A script-balance heuristic is used as a rough code-mixing indicator. It is not a complete lexical language-identification system.

### Stage 3: Atomic Fact Extraction

The fact-first workflow extracts individual facts from the source article.

Each fact is associated with source sentence references and exact source quotations to make the evidence traceable.

### Stage 4: Summary Generation

The extracted facts and source content are used to guide summary generation through structured prompts.

### Stage 5: Factuality Verification

The verification workflow checks generated claims against the source article.

It includes claim classification, omission checks, numeric warnings and correction prompts.

### Stage 6: Evaluation

The generated summaries are compared using automated evaluation metrics and a separate LLM-based evaluator.

---

## Summarization Workflows

FactIndic evaluates three approaches.

| Workflow | Name | Description |
|---|---|---|
| M0 | Standard Summarization | Generates a summary directly from the source article. |
| M1 | Fact-First Summarization | Extracts atomic facts and supporting evidence before generating the summary. |
| M2 | Verification and Correction | Verifies and revises the exact M1 draft against the original source. |

### Workflow Diagram

```mermaid
flowchart TD
    A["Input Article"] --> B["Text Preprocessing"]
    B --> C{"Summarization Workflow"}

    C --> D["M0: Standard Summarization"]

    C --> E["M1: Atomic Fact Extraction"]
    E --> F["Evidence Mapping"]
    F --> G["Fact-First Summary"]

    G --> H["M2: Claim Verification"]
    H --> I["Omission and Numeric Checks"]
    I --> J["Correction and Refinement"]

    D --> K["Evaluation"]
    G --> K
    J --> K

    K --> L["Performance Comparison"]
```

**M0 — Standard Summarization**

Uses a conventional prompt to generate a concise summary directly from the article.

**M1 — Fact-First Summarization**

Extracts structured atomic facts, associates them with sentence references and quotations, and generates a summary guided by those facts.

**M2 — Verification and Correction**

Starts from the exact M1 summary, checks claims against the source, identifies potential omissions or inconsistencies and generates a corrected version.

M2 is not an independent baseline. Its total processing time includes the M1 workflow.

---

## Dataset and Experimental Setup

The project uses the **XL-Sum** dataset, focusing on its Hindi and Marathi configurations.

| Parameter | Value |
|---|---|
| Dataset | XL-Sum |
| Languages | Hindi and Marathi |
| Source split | Test |
| Dataset revision | `651dcf16e996d411b12f0bb7b8fc671788f24193` |
| Original sample size | 50 articles |
| Hindi articles | 25 |
| Marathi articles | 25 |
| Development samples | 5 per language |
| Held-out samples | 20 per language |
| Sampling seed | 42 |

### Code-Mixed Dataset

Synthetic Indic-English code-mixed variants were generated from selected original articles.

- 36 variants were generated successfully.
- 4 generation attempts failed.
- 15 variants passed deterministic screening.
- 21 variants were flagged during screening.
- 34 complete original/code-mix pairs were retained for the primary paired analysis.

The paired analysis contains 68 input documents and 204 scored summaries across the three workflows.

---

## Evaluation Metrics

The project uses several metrics to analyse the performance of the summarization workflows.

| Metric | Description |
|---|---|
| Precision | Measures the proportion of evaluated claims classified as supported. |
| Recall | Measures the retention of reference proxy facts. |
| F1-Score | Combines precision and recall. |
| ROUGE | Measures lexical overlap with reference summaries. |
| Compression Ratio | Measures summary length relative to source length. |
| Summary Length | Measures the number of tokens in generated summaries. |
| Inference Time | Measures the time taken by each workflow. |
| Entity Retention | Assesses the preservation of important entities. |
| Numeric Accuracy | Examines the preservation of numerical information. |

---

## Experimental Results

The following table presents the saved exploratory held-out results.

| Metric | M0 | M1 | M2 |
|---|---:|---:|---:|
| Proxy Precision | 0.978 | 0.997 | 1.000 |
| Proxy Recall | 0.708 | 0.749 | 0.682 |
| Project-defined Proxy-F1 | 0.776 | **0.826** | 0.770 |
| Judge-labelled Non-supported Rate | 0.022 | 0.003 | 0.000 |
| Mean Summary Length | 45.40 | 44.91 | 39.46 |
| Compression Ratio | 0.176 | 0.173 | 0.152 |
| Mean Workflow Latency | 3.92 s | 6.02 s | 10.93 s |

### Key Observations

- M1 achieved the highest project-defined proxy-F1 and proxy recall.
- M2 achieved the lowest judge-labelled non-supported rate.
- M2 produced shorter summaries but required more processing time.
- M0 achieved higher ROUGE scores in the saved analysis.
- Fact-first prompting showed promising results for improving source-supported information retention.

**Metric note:** Proxy-F1 is a project-defined macro aggregate combining claim-based precision with fact-based recall. It is not conventional pooled or micro-F1. Results are automated estimates and have not been validated against human-annotated factuality labels.

---

## Technology Stack

| Technology | Usage |
|---|---|
| Python | Core implementation |
| Google Gemini API | Summary generation and LLM-based evaluation |
| Gemini 3.5 Flash Lite | Generation model recorded for the experiment |
| Gemini 2.5 Flash | Evaluation model recorded for the experiment |
| Streamlit | User interface |
| Pandas | Data processing and analysis |
| NumPy | Numerical operations |
| Matplotlib | Result visualisation |
| Pytest | Regression testing |
| Hugging Face Datasets | Dataset access |

---

## Repository Structure

```text
FactIndic/
│
├── src/
│   ├── dataset.py
│   ├── preprocessing.py
│   ├── summarizer.py
│   ├── verifier.py
│   ├── pipeline.py
│   └── llm_client.py
│
├── evaluation/
│   ├── judge.py
│   ├── metrics.py
│   └── run_experiments.py
│
├── prompts/
│   ├── summarization prompts
│   ├── fact extraction prompts
│   ├── verification prompts
│   └── evaluation prompts
│
├── data/
│   ├── processed/
│   ├── annotations/
│   └── ai_assisted_review/
│
├── results/
│   ├── predictions/
│   ├── tables/
│   ├── plots/
│   └── logs/
│
├── notebooks/
│
├── paper/
│
├── docs/
│
├── tests/
│
├── archive/
│
├── app.py
├── config.py
├── requirements.txt
├── .env.example
├── README.md
├── PROJECT_PROGRESS.md
├── REPRODUCIBILITY.md
├── CHANGELOG.md
└── CITATION.cff
```

---

## Installation and Setup

### Requirements

- Python 3.10 or later.
- Gemini API key for new model calls.
- Internet connection for API requests and dataset access.

### 1. Clone the Repository

```bash
git clone https://github.com/Manan-sharma99/FactIndic.git
cd FactIndic
```

### 2. Create a Virtual Environment

**Windows:**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and add your Gemini API key.

```dotenv
GEMINI_API_KEY=YOUR_GEMINI_API_KEY

GEMINI_MODEL=gemini-3.5-flash-lite

EVAL_MODEL=gemini-2.5-flash

FACTINDIC_LANGS=hi,mr

GEMINI_MIN_INTERVAL_S=0
```

Do not commit the `.env` file or expose API credentials in source code or screenshots.

---

## Running the Application

### Run the Streamlit Interface

```bash
streamlit run app.py
```

The application provides an interface to inspect summarization workflows and compare generated outputs.

### Run Regression Tests

```bash
python -m pytest -q
```

The saved regression-test checkpoint recorded 43 passing offline tests. These test software behaviour and do not independently establish model accuracy or factuality.

For experiment reproduction, consult `REPRODUCIBILITY.md` and the notebooks directory.

---

## Limitations and Future Work

Although the project demonstrates a prompt-based factuality-aware summarization workflow, several limitations remain.

### Current Limitations

1. The key facts used in the saved evaluation were LLM-suggested and have not been human-validated.
2. Exact quotation matching establishes traceability, not semantic entailment.
3. Code-mixed samples were generated synthetically and have not received fluent human semantic-equivalence review.
4. The evaluator is an LLM and may introduce its own errors or biases.
5. Script-based code-mixing analysis is a heuristic and may miss Romanised language.
6. The experiment has a relatively small sample size and focuses on two Indic languages.
7. Four held-out judge records failed or were missing; two pairs were excluded from the complete-pair analysis.
8. The system checks consistency against the source article, not the independent truth of the article.

### Future Enhancements

- Integration and evaluation of IndicBERT-based contextual representations.
- Dedicated Indic-language named entity recognition.
- Embedding-based semantic similarity and entailment verification.
- Improved token-level language identification for code-mixed text.
- Morphological analysis and language-specific normalisation.
- Larger naturally occurring code-mixed datasets.
- Human evaluation and expert annotation.
- Multi-model factuality evaluation.
- Improved correction and evidence alignment.

---

## Research Paper

The project includes a research paper describing the motivation, methodology, experimental setup, results, analysis and limitations.

Relevant files:

- `paper/FactIndic_Research_Paper.pdf`
- `paper/FactIndic_Research_Paper.docx`
- `paper/RESULTS_REVIEW.md`
- `paper/literature_matrix.md`
- `paper/references.bib`

The presentation deck remains a separate deliverable.

---

## Dataset Attribution

FactIndic uses the XL-Sum dataset, which contains news articles and summaries from BBC.

The dataset is distributed under **CC BY-NC-SA 4.0**.

- Dataset: https://huggingface.co/datasets/csebuetnlp/xlsum
- GitHub: https://github.com/csebuetnlp/xl-sum
- Original research paper: https://aclanthology.org/2021.findings-acl.413/

Please review the dataset licence and attribution requirements before redistributing source text or derived data.

---

## Citation

If you refer to this project, cite it as:

```text
Manan Sharma. FactIndic: A Lightweight Fact-First Verification Framework
for Indic and Code-Mixed Text Summarization.
CSET 346 — Natural Language Processing,
Bennett University, 2026.
```

---

**FactIndic — Exploring factuality-aware summarization for Indic and code-mixed languages.**
