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

| Item | Result |
|---|---|
| Release commit | `a8bf458` (merge of PR #4) on `main` |
| CI on `main` at that commit | Run 46303190696: test, frontend, e2e, release-check, macos (arm64 and x86-64), network-isolation-diagnosis (ubuntu-22.04 and latest) all success |
| Gate for the last change | `docs/reviews/release-closure-gate.md` round 2: PASS (Sonnet) |
| Artefacts built from `a8bf458` | `FLARE-1.0.0-source.tar.gz` (sha256 `3f91223bc77bc2e87373f5cf8f3041d51ab81b79d33e6b7c1c4d0ef1490d3263`), `flare-web-ui-1.0.0.tar.gz` prebuilt interface (sha256 `1cfe72e46567147013f60f8f6b760d283ff163e893dc02c73ef9158599435eb1`). Smoke test: unpacked source plus prebuilt UI started, `/health` reported 1.0.0 with scans permitted, `/ui/` served, a real scan of `locked_ether.sol` returned complete / High / FL-MR-001 |
| Tag `v1.0.0` | **BLOCKED in this session.** The annotated tag was created locally on `a8bf458`, but the session's git proxy refused the push with HTTP 403 (policy). It was not created by another route. The owner pushes it (below) |

### Owner command to publish the tag and release

```bash
git fetch origin && git checkout a8bf458bcb062fa5612d8730c231a53a540d6898
git tag -a v1.0.0 -m "FLARE 1.0.0 - local use on a trusted machine only; not a security audit"
git push origin v1.0.0
# Optional GitHub release with the artefacts (built from the same commit):
gh release create v1.0.0 FLARE-1.0.0-source.tar.gz flare-web-ui-1.0.0.tar.gz SHA256SUMS \
  --title "FLARE 1.0.0" --notes-file RELEASE_NOTES.md --verify-tag
```

To use the prebuilt interface instead of building it with Node: from the source folder,
`mkdir -p flare/web && tar -xzf flare-web-ui-1.0.0.tar.gz -C flare/web`.
