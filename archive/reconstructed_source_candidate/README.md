# Separate compact reconstruction snapshot

This folder preserves the files from the compact `FactIndic.zip` source snapshot and the matching experiment notebook iterations. It was kept separate because its source files differ from the root implementation associated with the saved exploratory predictions, result tables and paper.

- The source and all matching notebooks are together in `FactIndic/`.
- `FactIndic/notebooks/experiments.ipynb` is the initial run workflow.
- `FactIndic/notebooks/experiments_initial.ipynb` is an earlier notebook iteration.
- `FactIndic/notebooks/experiments_v2.ipynb` is the staged smoke/pilot/held-out workflow for this snapshot.
- Its separate offline test suite passed 30 tests in a local verification run; it contains no saved held-out model-accuracy results.

Do not copy this subtree over the root project or claim that the root exploratory metrics were reproduced by this candidate. Run a fresh smoke test, pilot, human review and held-out experiment before making that claim.
