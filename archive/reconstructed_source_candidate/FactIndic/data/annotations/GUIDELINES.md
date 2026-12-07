# Human review
Use actual fluent human reviewers. Never fill a reviewer ID for automated suggestions.

1. `codemix_validation_template.csv`: compare full source and variant, checking all facts, negation, attribution, relationships, naturalness. Approve, reject, correct (supply complete corrected text), or uncertain. Record reviewer ID. Do not approve merely because numbers match.
2. `key_facts_review.csv`: read original article; approve, reject, edit or add salient atomic facts. Edit evidence IDs as needed. Keep 4–6 distinct facts where reasonable; record reviewer ID. Do not use generated summaries when choosing facts.
3. `*_blind.csv`: independently decompose summary into atomic claims; fill claims_json as a JSON array of objects with claim, verdict (SUPPORTED/CONTRADICTED/UNSUPPORTED), error_category (see config; null if supported). Fill retained_fact_ids_json with an array of correctly retained approved IDs, meaning_score 0 major distortion/1 minor distortion/2 no distortion, annotator_id. Do not inspect private mapping. Compare human and automated scores and disclose limitations. Human annotation is separate from automated scores.
