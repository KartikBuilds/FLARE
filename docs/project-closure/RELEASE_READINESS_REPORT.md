# Release readiness report and checklist (v1.0.0)

Approved scope: **local use on a trusted machine only.** Direct spend: ₹0 (free and open-source tools,
GitHub-hosted CI).

## Checklist

| # | Requirement | Evidence | Status |
|---|---|---|---|
| 1 | PRs #1–#3 merged in order, green CI before and after each merge | `PR_MERGE_TRACKER.md` | COMPLETE |
| 2 | Different-model independent review of every merged change | Gate files (Sonnet) incl. `release-closure-gate.md` | COMPLETE when PR #4's gate says PASS |
| 3 | Full test suites pass | Local 2026-11-30 on `release-closure`: pytest passed with 2 macOS-only skips; Vitest; Playwright; build OK. CI on PR #4 and on `main` after merge recorded below | COMPLETE when the post-merge `main` run below is green |
| 4 | Dependency audits clean | `npm audit` 0; `pip-audit` no known vulnerabilities; both in CI | COMPLETE |
| 5 | Clean-setup installation | CI `release-check` (fresh ubuntu-22.04, follows `docs/RUNNING.md`, full suite, un-activated `flare scan`, live API workflow, UI, benchmark, perf) | COMPLETE when the post-merge `main` run below is green |
| 6 | Version metadata consistent | `pyproject.toml` 1.0.0, `flare.__version__` 1.0.0, installed metadata 1.0.0, `/health` 1.0.0, `frontend/package.json` 1.0.0, CHANGELOG 1.0.0 | COMPLETE |
| 7 | Security controls intact | Strict sandbox fail-closed tests; CSP and headers; Host check (R-12); no source in storage, logs, responses, reports | COMPLETE |
| 8 | Privacy statements match behaviour | `frontend/e2e/privacy.spec.ts`; `test_source_never_reaches_database_logs_or_responses` | COMPLETE |
| 9 | Known limitations visible to users | About page, "Not checked" list, `KNOWN_LIMITATIONS.md`, release notes | COMPLETE |
| 10 | Research results reproducible | `tests/test_release_reproducibility.py`, `tests/test_tool_comparison.py` | COMPLETE |
| 11 | Owner risk authorisation | Recorded in `RISK_ACCEPTANCE.md` §6.1; personal signature open | PARTIAL (owner item A) |
| 12 | Owner hands-on UAT | `docs/UAT.md` | NOT RECORDED (owner item D) |
| 13 | Release tag and artefacts | Created only after items 1–10 are verified on `main` | see below |

## Startup and shutdown

`uvicorn --factory flare.api:create_app --host 127.0.0.1 --port 8000` starts in about 2 s (CI waits on
`/health`). Ctrl+C stops it; a scan interrupted by a stop leaves nothing stored (CONTRACT.md); the
worker's temporary directory is removed in all paths (`tests/test_reliability.py`).

## Not claimed

Public, shared or multi-user deployment readiness; authentication; per-client rate limiting; physical
Mac testing; real-world detection rates; user acceptance by the owner; independent label agreement.

## Final verification on `main` and tag

Filled in after PR #4 is merged (see the end of this file in the tagged release).
