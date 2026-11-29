# Gate review: phase-5-frontend

Branch `phase-5-frontend`, head f29c8ec, reviewed against 4aa910f (phase-2-4-closure, passed its own gate).
Note on reviewer model: the builder ran on Claude Opus. The planned Fable reviewer was unavailable (HTTP 429, usage credits), so this review ran on Sonnet, which is still a different model from the builder. Reviewers do not edit code; nothing outside this file was changed.

## What I ran (all from my own worktree)

| Check | Command | Result |
|---|---|---|
| Python suite | `/home/claude/flare/.venv/bin/python -m pytest -q` | `283 passed, 2 skipped` |
| Frontend unit tests | `npm ci && npm test` (in frontend/) | 3 files, `37 passed` |
| Production build | `npm run build` (runs `tsc --noEmit` first) | `built in 187ms`, no type errors |
| npm audit | `npm audit` | `found 0 vulnerabilities` |
| E2E | `PYTHON=.../python npx playwright test` | `10 passed (29.4s)`; Chromium was present; the `[mobile]` project ran test 10 and the axe test (test 8) ran |
| Manual probes | own server on 127.0.0.1:8799, temp DB, stopped afterwards | see below |

The 2 skipped Python tests are pre-existing platform skips; I did not investigate them (UNVERIFIED which ones).

## Findings

### Critical
None.

### Important
None open.

### Minor

**M-1. A corrupt benchmark `metrics.json` is silently dropped, or reported as "absent".**
`flare/api.py` `_benchmark_runs()` has `except (OSError, ValueError): continue`. Probe (TestClient, `BENCHMARK_RESULTS` pointed at a temp dir):
```
absent dir            404
only corrupt          404 BENCHMARK_UNAVAILABLE "No generated benchmark results are available on this installation."
one corrupt + one ok  200 ['b']
```
Effect: with several runs, a corrupt one vanishes with no indication; with one run, corruption looks like "no results". No wrong number is ever shown (the figures that do appear are verbatim from generated files), so this is not Important, but it does not "fail clearly when corrupt". The skip is tested on purpose (`tests/test_phase5_api.py::test_benchmark_skips_a_run_whose_metrics_are_not_valid_json`). Suggested fix: return a distinct 500/`BENCHMARK_CORRUPT` naming the label, or list skipped labels in the response.

**M-2. Benchmark JSON is served without shape validation.** A parseable but wrong-shaped file is served as a run (probe: `[1,2]` returned as run `c`). `BenchmarkPage.tsx` `Run` does `Object.entries(m.metrics)` and `c.true_positive.length` with no guard, and there is no React error boundary (`grep ErrorBoundary src` finds nothing), so such a file would blank the page. Only reachable if the pipeline's own output is damaged; same fix area as M-1.

**M-3. `GET /ui/%00` returns 500 `INTERNAL_ERROR`.** `flare/api.py` `ui()` calls `(root / path).resolve()`, which raises `ValueError: embedded null byte`. Server log shows `unhandled error type=ValueError`. The envelope leaks nothing, but the generic handler turns bad input into a 500. A 404 is the right answer.

**M-4. Result page defaults a missing level to "None found".** `ResultPage.tsx` line ~52: `r.overall_level ?? "None found"` when `status === "complete"`. Today the server always sets a level for complete scans, so this cannot trigger. But it is the one place where a malformed 200 response could render a reassuring label even when `findings` is non-empty. Safer: show nothing (or an error) when the level is missing.

**M-5. Axe runs on the desktop project only; the phone project checks horizontal overflow only.** Acceptable for the stated criteria, noted for completeness.

**M-6. Two defence-in-depth gaps noted, not defects.** `Cross-Origin-Resource-Policy` and `Permissions-Policy` are not sent. Not required by the plan.

## Verification of the focus areas

**1. Exit criteria.**
- Real API responses: e2e drives a real uvicorn server and real Slither/solc scans (vulnerable, clean, non-compiling, server-rejected input); reload re-fetches the stored result from the server.
- States tested: loading/progress, empty and client-side validation (`checkInput`, wrong extension, folders, size, lines), 429 BUSY, 503 SANDBOX_UNAVAILABLE, 413, 500 INTERNAL_ERROR, incomplete/TIMEOUT, failed (COMPILE_FAILED etc.), network failure (`pages.test.tsx` lines 51-71, 125, 221), unknown/malformed scan ID, benchmark unavailable. All pass.
- Text-only rendering: `grep` for `dangerouslySetInnerHTML|localStorage|sessionStorage|indexedDB|document.cookie|innerHTML` over `frontend/src` returned nothing; static tests enforce it; a unit test renders HTML in analyzer text as literal text.
- No illustrative numbers: static test forbids hard-coded rule IDs/recall values in `src`; e2e compares the benchmark table to `benchmark/results/blind-1/metrics.json` cell by cell.
- UI tests and build pass (above).

**2. Security.**
- Headers: CSP, nosniff, no-referrer, X-Frame-Options DENY, COOP present on `/health`, `/ui/`, `/nope` (404), `/openapi.json`. `/docs` omits only the CSP and keeps the other four (matches D-19). Report responses carry the headers via the same middleware (e2e CSP console check also passes).
- Traversal, probed with `curl --path-as-is`: `/ui/..%2f..%2fpyproject.toml`, `/ui/assets/..%2f..%2f..%2fpyproject.toml`, `/ui/%2e%2e%2f%2e%2e%2fpyproject.toml`, `/ui/assets/%2e%2e/%2e%2e/%2e%2e/pyproject.toml`, `/ui/....//pyproject.toml`, `/ui/..%5c..%5cpyproject.toml`, raw `/ui/../pyproject.toml`: all 404 envelope. `/ui/%2e%2e/` and `/ui//etc/passwd`: 200 with the SPA `index.html` (486 bytes), not file contents. The code checks `is_relative_to(root)` after `resolve()`. Only M-3 above.
- No source leakage: I scanned a contract containing the marker `SECRETMARKER_XYZ` in a comment. The marker was absent from the scan response, the md, json and pdf reports, the server log, and the SQLite file (counts 0 each). The PDF contains rule ID, SHA-256 and scan ID but no `pragma solidity`.
- No browser storage: see static test and grep above.

**3. Correctness.**
- Failed/incomplete never show a level or "none found": `ResultPage.tsx` renders `Failed|Incomplete: no result` for any status other than `complete` (including unknown strings); the PDF for a failed scan omits "Overall level" (probe: `b"Overall level" in pdf` was False; status `failed`, overall_level `None`). Only M-4 is a defensive gap.
- Benchmark endpoint serves only `benchmark/results/*/metrics.json`; nothing is computed in `api.py`. Absent gives 404 `BENCHMARK_UNAVAILABLE`; corrupt: see M-1/M-2.
- PDF vs record: for a real scan, the PDF text contains the finding's rule ID, source SHA-256 and scan ID; `report_lines()` is the same data as the Markdown report. `Content-Disposition: attachment; filename="flare-report-<uuid>.pdf"`; filename is built from a validated UUID. Invalid format returns 422 `INVALID_FORMAT` naming pdf; bad scan ID gives 422.
- Contract: CONTRACT.md lists `/recommendations`, `/benchmark`, `/ui/`, `format=pdf`, headers and the two new 404 codes, matching the code. OpenAPI paths served: `/`, `/health`, `/scan`, `/results/{scan_id}`, `/results/{scan_id}/report`, `/recommendations`, `/benchmark` (`/ui` hidden); the OpenAPI pin test in `tests/test_api_scan.py` passes.
- Frozen set: `git diff --stat 4aa910f..HEAD -- benchmark flare/rules.py` is empty. Phase 5 changed no detector, rule or benchmark file, so nothing was tuned on the frozen set.

**4. Rulings.**
1. Branch base on phase-2-4-closure: reasonable; costs one rebase and merging stays with the owner.
2. FR-10 out of scope (D-18): reasonable and consistent with local-first D-01; FR-10 is conditional in the spec; documented in KNOWN_LIMITATIONS and About. Owner should still confirm.
3. Server-side PDF from the stored record: reasonable; testable; Latin-1 core-font limit is disclosed in KNOWN_LIMITATIONS.
4. Recommendations from the rule catalogue with research links: reasonable; avoids invented prose.
5. UI at `/ui/`, `/` JSON unchanged: reasonable; keeps the contract stable.
Also reasonable: built UI not committed (404 `UI_NOT_BUILT` with instructions; CI builds it).

**5. Accessibility / phone width.** Confirmed running: e2e test 8 (axe wcag2a/2aa/21aa on result, scan, recommendations, benchmark, about; zero violations plus zero console errors) and test 10 (`[mobile]` project, `scrollWidth - innerWidth <= 0` on four pages) both executed and passed. Keyboard/skip-link test passes. Automated axe cannot judge everything (focus order beyond the tested path, screen reader wording): UNVERIFIED manually.

**6. Pins.** `pyproject.toml` all `==` including `fpdf2==2.8.8`. `package.json` has exact versions with no `^`/`~`; `package-lock.json` present (2072 lines) and `npm ci` succeeded. `npm audit`: 0 vulnerabilities. I did not run `pip-audit` (UNVERIFIED; the builder reports it clean and CI runs it).

## Declined to judge
- Visual design quality, copy tone, and the lock-strip animation against `docs/design/phase-5-ui.md`: no browser screenshots reviewed.
- Real-screen-reader accessibility and non-Chromium browsers (only Chromium available).
- macOS CI jobs and network-isolation-diagnosis jobs: taken from the lead's note that run 46292297403 is green; I did not re-run them.
- Whether the 2 skipped Python tests are the right ones to skip.
- Behaviour under a hosted or multi-user deployment (out of scope, D-19).
- Licence compatibility of bundled fonts and npm dependencies.

## Rating: 8 / 10
Strengths: every exit-criterion state has a test, e2e uses a real server and real scans, failed and incomplete scans cannot show a level (also in PDF), traversal handling is correct under every encoding I tried, headers are on every response, no source in any output, dependencies pinned, benchmark page reads only generated data, and frozen-set discipline held. Deductions: corrupt benchmark data is dropped quietly (M-1/M-2), one 500 on a malformed path (M-3), one reassuring default that is unreachable today (M-4), and no error boundary in the UI.

Reviewer: qa-security-validation (Sonnet)
Verdict: PASS
