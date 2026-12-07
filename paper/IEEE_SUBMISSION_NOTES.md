# IEEE-style paper — submission notes

## Current manuscript

- Editable Word file: `FactIndic_Research_Paper.docx`
- PDF export: `FactIndic_Research_Paper.pdf`
- Length: seven pages in US Letter format.
- Layout: IEEE-conference-style, two-column formatting; it is not the official IEEE Word template file.
- Bibliography: 24 numbered references.
- Author and institution currently shown: Manan Sharma, Bennett University, Greater Noida, India.

## Before submitting

1. Confirm the student's full author details, department/school and exact affiliation wording.
2. Check whether the instructor supplied a mandatory IEEE Word template, page limit or citation rules. Reformat if the official file is required.
3. Verify the final bibliography and URLs against the original academic publications.
4. Preserve the manuscript's exploratory-results wording. Human validation was not completed; do not describe proxy scores as gold-standard or human-annotated.
5. Check that the tables/figures in the paper match `paper/RESULTS_REVIEW.md` and the saved result tables.
6. The separate presentation deliverable remains pending; add it under `presentation/` when complete.

## Interpretation boundaries

- The project-defined macro proxy-F1 combines claim-based precision and fact-based recall; it is not conventional pooled micro-F1.
- The factuality/coverage figures are LLM-judge estimates using unvalidated LLM-suggested facts.
- Synthetic code-mixed variants have not been human-validated for semantic equivalence.
- The results are exploratory and tied to a small sample and a single generator/evaluator configuration.
