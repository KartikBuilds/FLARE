# Research completion report

| Deliverable | Where | Status |
|---|---|---|
| Incident case studies (RO1) | `research/incidents/` (5 records) | COMPLETE as verification records; 2 verified fund-locks, 2 temporary, 1 not a lock. Systematic literature review: READY FOR OWNER APPROVAL (not in repo) |
| Taxonomy (RO2) | `research/patterns.md`, `docs/CLASSIFICATIONS.md`, `flare/rules.py` | COMPLETE as defined; independent validation AWAITING INDEPENDENT HUMAN INPUT |
| Tool comparison (RO3) | `ANALYSER_COMPARISON.md`, `research/tool-comparison/` | COMPLETE for Slither (stock) and Mythril 0.24.8 measured on the corpus; Securify 2.0, SmartCheck, MAIAN documented only; Aderyn retired |
| Framework (RO4) | FLARE 1.0.0, `benchmark/results/blind-1` | COMPLETE as a rule-based pipeline; the proposal's AI-assisted design is NOT implemented (owner framing decision) |
| Recommendations (RO5) | Rule recommendations, Recommendations page | Developer level COMPLETE; policy level READY FOR OWNER APPROVAL |
| RO1–RO5 argument | `RO1_RO5_JUSTIFICATION.md` | READY FOR OWNER APPROVAL |
| MRP document | `docs/research/MRP_DRAFT.md` | DRAFT; READY FOR OWNER APPROVAL (`[OWNER]` sections) |
| Second labeller | `ANNOTATION_PROTOCOL.md`, `research/annotation/` | Package, instructions and agreement tool COMPLETE and tested; labels AWAITING INDEPENDENT HUMAN INPUT; no agreement statistic exists |
| Benchmark reproducibility | `tests/test_release_reproducibility.py` | COMPLETE |

## Corrections the MRP needs (found during closure, verified)

1. "Perfect Finance (Ethereum, 2023)" in the proposal is Percent Finance, November 2020.
2. Gemholic was a temporary ETH freeze on zkSync caused by `transfer()` gas, released in June 2024.
3. Renzo ezETH (April 2024) was a depeg, not a fund-lock.
4. Citations [12] and [13] in the proposal could not be verified.
5. RO4's transformer/GNN framework was not built; RQ4 is untested.

## Nothing fabricated

No labeller, label, agreement statistic, experiment or citation was invented. The tool-comparison
mapping was not pre-registered, and `ANALYSER_COMPARISON.md` says so.
