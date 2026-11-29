# Requirement traceability (release 1.0.0)

Every functional requirement in README §3 mapped to its implementation and the tests that prove it.
"Status" is what the evidence supports, not a goal.

| ID | Requirement | Implementation | Evidence (tests and checks) | Status |
|---|---|---|---|---|
| FR-01 | Accept Solidity pasted, uploaded, or fetched by address | `flare/source.py`, `POST /scan`, `frontend/src/pages/ScanPage.tsx` | `tests/test_source.py`, `tests/test_api_scan.py`, `frontend/tests/pages.test.tsx` (upload, paste), `frontend/e2e/scan.spec.ts` | Paste and upload: met. Fetch by address: out of release scope by builder ruling D-18, awaiting owner confirmation |
| FR-02 | Input limits 500 KB / 3,000 lines | `flare/limits.py`, request-body cap in `flare/api.py`, `frontend/src/lib/limits.ts` | `tests/test_validate_text.py`, `tests/test_api_scan.py::test_input_errors_are_rejected_before_analysis_and_not_stored`, `frontend/tests/lib.test.ts` (one over each limit), e2e "oversized source is blocked before upload" | Met |
| FR-03 | Analyzers run isolated and resource-limited | `flare/sandbox.py`, `flare/worker.py`, strict mode (D-16) | `tests/test_sandbox.py`, `tests/test_strict_mode.py`, `tests/test_reliability.py`, CI `network-isolation-diagnosis`, `macos` | Met on Linux and macOS with the documented per-platform controls (R-01..R-06) |
| FR-04 | Map findings to the five categories; unknown stays unclassified | `flare/rules.py`, `flare/mapping.py`, `flare/detectors/` | `tests/test_classification.py`, `tests/test_rules.py`, detector tests, benchmark `blind-1` | Met |
| FR-05 | Documented risk score and level | Severity-only level (D-11) | `tests/test_overall_level.py` | Numeric score deferred (SD-01, owner decision); level met |
| FR-06 | Per-finding recommendations | `Rule.recommendation`, `GET /recommendations` | `tests/test_phase5_api.py::test_recommendations_are_the_versioned_rule_catalogue`, result page tests | Met |
| FR-07 | PDF report matching stored data with disclaimer | `flare/report.py::to_pdf`, `format=pdf` | `tests/test_phase5_api.py::test_pdf_report_matches_the_stored_result`, e2e download checks | Met (Latin-1 core fonts; see KNOWN_LIMITATIONS) |
| FR-08 | Benchmark from reproducible experiments | `scripts/run_benchmark.py`, `GET /benchmark`, Benchmark page | `tests/test_benchmark_frozen.py`, `tests/test_benchmark_results.py`, `tests/test_release_reproducibility.py` (re-runs the corpus and matches `blind-1`), e2e "benchmark page shows exactly the generated metrics" | Met |
| FR-09 | Published recommendations traceable to research | Rule catalogue with `research/patterns.md` evidence, Recommendations page | `tests/test_phase5_api.py`, e2e "recommendations list every rule" | Met |
| FR-10 | Fetch verified source by address | Not implemented | — | Out of release scope by builder ruling D-18; the owner may override (awaiting owner confirmation) |
| FR-11 | Approved scan rate limit | Concurrency cap, `BUSY` 429 (D-14) | `tests/test_api_scan.py::test_busy_server_rejects_instead_of_queueing`, `tests/test_release_load.py` | Met for local use; per-client rate limiting required before any shared deployment (R-07) |
| FR-12 | Source deleted per privacy lifecycle | Temporary work dir, no source column, log allow-list (D-05) | `tests/test_privacy_logging.py`, `tests/test_api_scan.py::test_source_never_reaches_database_logs_or_responses`, `frontend/e2e/privacy.spec.ts`, static test (no browser storage) | Met |

## Phase exit criteria

| Phase | Evidence |
|---|---|
| 1–4 | `PHASE_COMPLETION_REPORT.md`, gate `docs/reviews/phase-2-4-closure-gate.md` (PASS) |
| 5 | `docs/superpowers/plans/2026-11-29-phase-5-frontend.md`, CI jobs `frontend` and `e2e`, gate `docs/reviews/phase-5-frontend-gate.md` |
| 6 | This file, `docs/UAT.md`, `docs/release/PERFORMANCE.md`, `RELEASE_NOTES.md`, CI job `release-check`, gate `docs/reviews/phase-6-release-gate.md` |

## Research results

The `blind-1` benchmark reproduces from the repository: `tests/test_release_reproducibility.py` re-runs the real engine over the frozen corpus and requires the same categories and rules for all 33 contracts and identical per-category metrics.
