# Project overview

## Problem

A fluent summary can still distort the source by changing a number, date, entity, attribution, relationship, or negation, or by adding unsupported information. The problem is particularly relevant when the input is in an Indic language or combines Indic text with English.

## Research question

Can prompt-based factuality-aware workflows improve source-grounded summarization for Hindi, Marathi, and synthetic Indic-English code-mixed news text?

## Objectives

1. Content preservation: retain important information from the source.
2. Meaning preservation: preserve the meaning of the source, including code-mixed expressions.
3. Factual consistency: avoid unsupported claims and preserve entities, numbers, dates and relationships.
4. Compare monolingual and generated code-mixed inputs.

## Methods

- **M0 — Standard summarization:** one direct summarization prompt.
- **M1 — Fact-first summarization:** produce atomic facts and sentence-linked evidence before drafting the summary.
- **M2 — Verification and correction:** verify the exact M1 draft, inspect claims and omissions, and correct it using source evidence.

No model fine-tuning, RAG, vector database, or external fact-retrieval system was used. The contribution is prompt design and controlled comparison of the three workflows.

## Technology

Python, pandas, regular expressions/Unicode preprocessing, Gemini API, Hugging Face Datasets/XL-Sum, JSON/JSONL, CSV, Streamlit, pytest, and a Colab notebook.
