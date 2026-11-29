# Phase 6 review round 1: fixes (builder log)

Round 1 verdicts, committed unedited: `phase-6-release-gate.md` (QA, FAIL: 1 Important) and
`phase-6-release-research.md` (research, FAIL: 3 Important).

| Finding | Fix | Evidence |
|---|---|---|
| QA I-1 UAT automation overclaimed | Added e2e for "What to change", 95% interval, About content, full keyboard scan + download with focus-outline checks; unit asserts the start-server advice; UAT.md maps every step to its test and says what is not automated | `frontend/e2e/scan.spec.ts`, `frontend/tests/pages.test.tsx`, `docs/UAT.md` |
| Research I-1 Benchmark page read as a clean sheet | Page now shows a "How to read these numbers" panel (same author, shared clean controls, no intervals on precision/false alarms), precision with counts, cross-category flags per category, and every safe or clean contract flagged in any category (wf_s3_bounded_array) — all from metrics.json | `frontend/tests/pages.test.tsx` benchmark test (RED then GREEN) |
| Research I-2 P2 / Percent Finance not detected, conflated with tokens | Separate limitation entries; About page and release notes name P2 and the Percent Finance incident | `KNOWN_LIMITATIONS.md`, `AboutPage.tsx`, e2e About test |
| Research I-3 FR-10 stated as settled | Marked "builder ruling D-18, awaiting owner confirmation" everywhere | `docs/TRACEABILITY.md`, `PHASE_COMPLETION_REPORT.md`, `RELEASE_NOTES.md` |
| Research M (frozen wording) | "before any FLARE detector or rule was written (stock Slither detectors were already mapped)" | `BenchmarkPage.tsx` |
| Research M (perf) | States 10 runs per case, p95 = slowest of ten; CPU count source | `docs/release/PERFORMANCE.md` |
| Research M (PDF contradiction) | Phase 4 row now says PDF was added in Phase 5 | `PHASE_COMPLETION_REPORT.md` |
| QA M-1 another active venv redirected compilers | FLARE's own venv always wins | `tests/test_compiler_location.py::test_another_activated_venv_does_not_redirect_flares_compilers` (RED then GREEN) |
| QA M-2 no upgrade note | CHANGELOG, RELEASE_NOTES, KNOWN_LIMITATIONS | — |
| QA M-3 limitations title | "release 1.0.0" | — |
| QA M-4 release-check lighter than claimed | Job now runs the full pytest suite and `.venv/bin/flare scan` without activation | `.github/workflows/ci.yml` |
| QA M-5 load test could pass without a 429 | 12 simultaneous scans; at least one must be refused | `tests/test_release_load.py` |
| QA M-6 perf script skipped missing fixtures; 4 s sentence | Exits on a missing fixture; sentence attributes the 4 s to the container | `scripts/perf_baseline.py`, `PERFORMANCE.md` |

Not changed (rulings):
- QA M-7 (blind-1 metadata says 0.1.0): accurate for that run; the page shows it as the run's version.
- QA M-8 (one damaged run hides all runs): fail-closed on damaged research data is deliberate; the error names the damaged run.
- Research owner-only gaps (MRP text, RO1–RO5 argument, other-analyser comparison, second labeller, UAT record, signature, D-18 confirmation) are the owner's work and are listed in the research review.

## After round 2 (both gates PASS)

Two documentation minors from the round-2 research review, fixed without changing behaviour:
`benchmark/README.md` now uses the precise freeze wording (the frozen `manifest.json` keeps its original
sentence, since editing it would break the freeze), and `docs/release/PERFORMANCE.md` describes the
12-scan load test.
