# Gate review: phase-6-release, round 2 (Phase 6, end-to-end verification and release)

Note on reviewer model: the builder ran on Claude Opus. The planned Fable reviewer was unavailable (HTTP 429, usage credits), so this review ran on Sonnet, which is still a different model from the builder. Reviewers do not edit code; nothing outside this file was changed.

Reviewed commit: `aaf04b2` (detached checkout of `origin/phase-6-release`, isolated worktree). Inputs: the builder log `docs/reviews/phase-6-release-remediation.md` and the diff `03f20b6..aaf04b2`.

## Round 1 summary

Round 1 reviewed `03f20b6` and returned FAIL: no Critical, one Important (I-1: `docs/UAT.md` claimed steps 12 and 13 and parts of 2, 9 and 10 were automated, but the tests did not assert them) and eight Minor findings (M-1 to M-8). Everything else in round 1 held and is not repeated here: exit criteria supported with real evidence, owner acceptance and the owner signature correctly not claimed, security and privacy probes clean, no detector changed in Phase 6.

## What I ran in round 2

| Check | Command | Result |
|---|---|---|
| Python suite | `/home/claude/flare/.venv/bin/python -m pytest -q` (worktree root) | `291 passed, 2 skipped, 1 warning in 63.55s` (round 1: 290; +1 is the new venv-precedence test; skips are the macOS-only tests) |
| Frontend | `cd frontend && npm ci && npm test && npm run build` | 38 tests passed in 3 files; build succeeded |
| E2E | `PYTHON=/home/claude/flare/.venv/bin/python npx playwright test` | `12 passed (37.2s)` (11 before plus the new About-content test; keyboard and benchmark tests are stronger) |
| CI | `gh run view 46294912635` | test, frontend, e2e, release-check, macos x2, diagnosis x2 all green; merge-gate not run (pull_request only) |
| Venv precedence | `VIRTUAL_ENV=/tmp/otherenv python -c "import flare.compiler; ... print(ARTIFACTS_DIR)"` | now `/home/claude/flare/.venv/.solc-select/artifacts` (round 1: `/tmp/otherenv/.solc-select/artifacts`) |
| New tests fail without the fix | copied the tree to the scratchpad with the Phase 5 `flare/compiler.py`, ran `env -u VIRTUAL_ENV pytest tests/test_compiler_location.py` | `2 failed` (both the activation test and the new other-venv test) |
| Real data behind the Benchmark page changes | read `benchmark/results/blind-1/metrics.json` | the keys the page reads exist: `safe_or_clean_flagged_in_any_category` = `[wf_s3_bounded_array -> Transfer Logic]`; Transfer Logic "flagged on other categories" = `[wf_v1_lottery, wf_v2_dividends]` |

## Status of each round-1 finding

| ID | Status | Evidence |
|---|---|---|
| I-1 UAT automation overclaim | **Closed** | `docs/UAT.md` now has a step-by-step table naming the test for each step, and says plainly that step 13 fills the source in one step instead of typing it. Each previously unsupported expectation now has an assertion, and all pass in my run: "What to change:" visible (`scan.spec.ts:13`); 95% interval per category compared with `recall_95ci_wilson` in `metrics.json` (`scan.spec.ts:75-76`); About page content for categories, P2, ETH only, "never written to the database", stored fields and approved use (`scan.spec.ts:128-139`); step 9 start-server advice asserted (`pages.test.tsx:74`); keyboard test now runs the whole flow (skip link, name field with computed outline, source, Run scan by Enter, Tab to Download PDF, outline checked, Enter triggers a download) and its title matches. The doc also says the tests are not user acceptance. |
| M-1 other active venv redirects compilers | **Closed** | `flare/compiler.py:18` is now unconditional inside a venv; probe above; new test `test_another_activated_venv_does_not_redirect_flares_compilers` fails on the old code. |
| M-2 no upgrade note | **Closed** | Present in CHANGELOG ("Upgrade note"), RELEASE_NOTES ("Upgrading") and KNOWN_LIMITATIONS ("Compilers live inside the virtual environment"). |
| M-3 limitations title | **Closed** | `KNOWN_LIMITATIONS.md:1` reads "release 1.0.0". |
| M-4 release-check lighter than claimed | **Closed** | `ci.yml` release-check now runs the full `pytest -q` from the clean install and `.venv/bin/flare scan tests/fixtures/locked_ether.sol` without activation, requiring exit code 1; green in run 46294912635. |
| M-5 load test could pass without a 429 | **Closed** | `tests/test_release_load.py` uses 12 simultaneous scans and asserts `codes.count(429) >= 1`. It passed in my suite run. (Residual: the 429 depends on scan time exceeding thread start-up; with 12 threads at a limit of 2 I saw `[200, 200, 429 x10]` in round 1 and a pass now. Acceptable.) |
| M-6 perf script skipping; 4 s sentence | **Closed** | `scripts/perf_baseline.py` exits on a missing fixture; PERFORMANCE.md attributes the 4 s to the container ("not seen in CI") and states 10 runs per case so p95 is in practice the slowest. |
| M-7 blind-1 metadata says 0.1.0 | **Ruling accepted** | The run was produced by 0.1.0 code and the file records that truthfully; the page shows it as the run's version. Rewriting it would falsify provenance. No action needed. |
| M-8 one damaged run hides all runs | **Ruling accepted** | Failing closed on damaged research data, with an error that names the run, is a reasonable design for a one-run repository. The behaviour is tested (`test_benchmark_with_damaged_metrics_says_so`). |

Non-QA changes in this round that I also read, because they touch user-facing claims: the Benchmark page now carries a "How to read these numbers" panel, precision with counts, per-category cross-flags and a list of safe or clean contracts flagged in any category, all read from `metrics.json` (unit test asserts each; the real keys exist, see above); the About page and release notes name pattern P2 and the Percent Finance incident; FR-10 and D-18 are marked "builder ruling, awaiting owner confirmation" in TRACEABILITY, PHASE_COMPLETION_REPORT and RELEASE_NOTES; the Phase 4 PDF row now says PDF arrived in Phase 5. These are accurate against the code and the data. The separate research review (`docs/reviews/phase-6-release-research.md`) is another department's file and is not judged here.

## Regression check

- All suites that passed in round 1 still pass (Python, Vitest, build, Playwright); the e2e set grew from 11 to 12 tests, all green.
- Changes to product code are limited to `flare/compiler.py` (one condition), the Benchmark and About pages (static text and fields already in `metrics.json`). No API, sandbox, privacy or detector code changed (`git diff 03f20b6..aaf04b2 --stat` under flare/ shows only `compiler.py`). The round-1 security probes (headers, traversal, source leakage, failed scan with no level) cover code that is unchanged; `privacy.spec.ts` passed again.
- The compiler change cannot affect the sandboxed worker: `worker_env` still passes only PATH, LANG, LC_ALL, LC_CTYPE (`flare/sandbox.py:29`), and the worker receives the solc path explicitly.

## Findings

### Critical
None.

### Important
None open.

### Minor (new or remaining)

- **N-1 (informational).** UAT step 13 fills the source with `fill()` rather than typing it; this is disclosed in UAT.md and is reasonable. The keyboard test's "40 Tab presses" loop to reach the PDF link would fail loudly if the page grew far more focusable controls; no action needed.
- **N-2 (informational).** `merge-gate` is not exercised on push runs; it needs the pull request. It will check `docs/reviews/phase-6-release-gate.md` for `Verdict: PASS`, which this file now carries. The check is by the owner's PR, not verified by me.

## Declined to judge

- User acceptance and the owner's signature on `docs/security/RISK_ACCEPTANCE.md` section 6: owner actions, not simulated.
- D-18 (no fetch by address): the owner's decision; I only checked that it is labelled as awaiting confirmation.
- macOS (physical hardware and the two VM jobs), Ubuntu 24.04+ AppArmor, Linux arm64: CI evidence only, not re-run here. UNVERIFIED locally.
- The research review's own findings and the owner-only research gaps it lists (MRP text, second labeller, other-analyser comparison): outside this department.
- Generalisation of the performance numbers and of the n=3 synthetic benchmark: documented limits, not judged.

## Release rating: 9 / 10

The round-1 Important finding is closed with real assertions rather than reworded claims; every Minor is closed or has a sound ruling; CI and my local runs agree (291 Python, 38 unit, 12 e2e); the clean-install job now runs the whole suite and the CLI without activating the venv, which is how the original release defect appeared. The remaining point is for what no reviewer can supply: owner acceptance, the risk signature, the D-18 confirmation, and hardware-level macOS evidence.

Reviewer: qa-security-validation (Sonnet)
Verdict: PASS
