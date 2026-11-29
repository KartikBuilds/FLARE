# Owner action register

Only items that need the owner personally or an independent human. Everything else is done.

| # | Action | Where | Why only the owner | Status |
|---|---|---|---|---|
| A | Sign section 6 of the risk register | `docs/security/RISK_ACCEPTANCE.md`, last line of section 6 | A personal signature cannot be made on your behalf. Your written authorisation of 2026-11-30 is recorded in section 6.1. Review R-12 (new, fixed) before signing | READY FOR OWNER APPROVAL |
| B | PR merges #1, #2, #3 | GitHub | Done under your authorisation | COMPLETE (see PR_MERGE_TRACKER.md) |
| C | FR-10 | `DECISIONS.md` D-18, `FR10_DECISION.md` | You confirmed exclusion on 2026-11-30 | COMPLETE (FR-10 DEFERRED) |
| D | Hands-on user acceptance | `docs/UAT.md` (17 steps with result fields) | Only you can judge usefulness and clarity; automated runs are recorded in `UAT_COMPLETION_REPORT.md` and are not user acceptance | READY FOR OWNER APPROVAL |
| E | Research authorship | `docs/research/MRP_DRAFT.md` (`[OWNER]` markers), `RO1_RO5_JUSTIFICATION.md`, `ANALYSER_COMPARISON.md` | The MRP is assessed as your work. Decide the RO4 framing (rule-based pipeline vs the proposal's AI framework), correct the incident facts listed, verify two citations, write the SLR and policy recommendations | READY FOR OWNER APPROVAL |
| F | Second independent labeller | `ANNOTATION_PROTOCOL.md`, `research/annotation/` | Must be a real, independent person | AWAITING INDEPENDENT HUMAN INPUT |
| G | Optional Fable re-review | — | Fable needs paid credits (₹0 budget). Existing reviews used Sonnet, a different model from the Opus builder, which meets the builder≠reviewer rule. If credits become available, re-run the `qa-security-validation` agent on Fable against the release tag | OPTIONAL, NOT DONE |
| I | Push the `v1.0.0` tag (and optionally create the GitHub release with the artefacts) | `RELEASE_READINESS_REPORT.md` "Owner command" | The session's git proxy refused tag pushes (HTTP 403) | READY FOR OWNER ACTION |
| H | Official Capstone rubric and diagrams | README §2.4 | Needs the college's rubric | AWAITING OWNER INPUT |

## How to finish D (about 30 minutes)

1. Follow `docs/RUNNING.md` on your machine.
2. Work through `docs/UAT.md`, filling the Actual result, PASS/FAIL/BLOCKED and Evidence columns.
3. Fill the acceptance record at the end and commit it (or send it back to be recorded).

## How to finish F

Recruit a qualified person (criteria in `ANNOTATION_PROTOCOL.md`), run
`python research/annotation/package.py build <folder>`, send them only the folder, and run the `agree`
command on their returned `labels.csv`.
