FACTINDIC — AI FIRST-PASS REVIEW
=================================

This package contains AI-assisted review suggestions for the two uploaded annotation CSVs.

IMPORTANT ACADEMIC INTEGRITY NOTE
---------------------------------
These are NOT human annotations. The project’s own GUIDELINES.md explicitly requires fluent human
reviewers and says not to fill reviewer IDs for automated suggestions. Therefore:
- The original human decision columns are intentionally left blank.
- reviewer_id is intentionally blank.
- review_complete(yes) is intentionally blank.
- Do NOT report these AI suggestions as human-validated labels.
- A human fluent in the relevant language must check and confirm each article before the data is
  frozen or used for confirmatory evaluation.

KEY-FACT FILE
-------------
`key_facts_AI_first_pass.csv` adds AI recommendation, evidence-ID suggestions, reasons, confidence,
and suggested missing facts in separate columns. Existing suggested facts and source text are retained.
The 15 rows where the automatic exact-quote check failed were not automatically treated as false:
most appear supported on direct comparison; three rows have suggested evidence-ID expansions.
Potential duplicate/overlap candidates are flagged:
- mr_india-42047923 F1 overlaps with F2.
- mr_india-48082096 F3 overlaps with F1.
- hi_051006_reservation_ap F2 can be merged with F1 if limiting to 4–6 distinct facts.

CODE-MIX FILE
-------------
`codemix_AI_first_pass.csv` adds AI recommendation, semantic assessment, code-mix form, notes,
confidence, and full AI-corrected text for a small number of rows with identifiable wording errors.
The original generated variant and all human-review fields remain unchanged.

KEY METHODOLOGY FINDING
-----------------------
The project’s current CMI check is script-based (Devanagari vs Latin script). Many generated variants
insert English vocabulary transliterated into Devanagari. Those can be genuinely code-mixed at the
lexical level while receiving a script CMI near zero. Therefore, `auto_check_failed` must NOT be
interpreted as “bad translation” or “not code-mixed” without manual review.

The first-pass code-mix review identifies several Marathi variants that are essentially unchanged
Marathi and should not be accepted as code-mixed merely because the source already contains hashtags,
proper nouns, acronyms, or platform names. Four test variants have no generated text and must be
regenerated or excluded.

NEXT STEP
---------
Open both CSVs in Google Sheets. Filter `ai_recommendation`.
1. Confirm or override each AI suggestion after reading the original source.
2. For code-mix rows marked `correct_before_approval`, use the AI-corrected text only if you agree.
3. For `reject_candidate`, set the human decision to reject only after your own review.
4. For `regenerate`, generate a new variant; do not mark it approved.
5. Enter your real reviewer ID and mark review_complete(yes) only after reviewing every suggestion
   and any missing-fact additions for that article.

Do not freeze the confirmatory dataset until all included pairs have genuine human decisions.
