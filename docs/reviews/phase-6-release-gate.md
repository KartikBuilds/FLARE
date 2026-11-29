# Gate review: phase-6-release (Phase 6, end-to-end verification and release)

Note on reviewer model: the builder ran on Claude Opus. The planned Fable reviewer was unavailable (HTTP 429, usage credits), so this review ran on Sonnet, which is still a different model from the builder. Reviewers do not edit code; nothing outside this file was changed.

Reviewed commit: `03f20b6` (detached checkout in an isolated worktree). Range: `git diff phase-5-frontend..phase-6-release` (26 files). Read first: CLAUDE.md, README.md section 8 Phase 6, PHASE_COMPLETION_REPORT.md, docs/TRACEABILITY.md, docs/UAT.md, docs/release/PERFORMANCE.md, RELEASE_NOTES.md, CHANGELOG.md, KNOWN_LIMITATIONS.md, docs/reviews/phase-5-frontend-gate.md and the remediation log.

## What I ran

| Check | Command | Result |
|---|---|---|
| Python suite | `/home/claude/flare/.venv/bin/python -m pytest -q` (worktree root) | `290 passed, 2 skipped, 1 warning in 62.02s` (the 2 skips are the macOS-only sandbox-exec tests) |
| Frontend | `cd frontend && npm ci && npm test && npm run build` | 38 tests passed in 3 files; build succeeded |
| E2E | `PYTHON=/home/claude/flare/.venv/bin/python npx playwright test` | `11 passed (36.9s)` (real server, port 8765, real solc and Slither; includes new privacy.spec.ts and axe at phone width) |
| CI | `gh run view 46293665104` | release-check, test, frontend, e2e, macos x2, network-isolation-diagnosis x2 all green; merge-gate skipped (pull_request only) |
| CI performance numbers | `gh run view 46293665104 --log` | Log lines match PERFORMANCE.md CI table exactly (0.275/0.319, 0.274/0.275, 0.275/0.388, 0.274/0.278, health 0.9 ms) |
| Container perf numbers | read `docs/release/perf-linux-x86_64-container.json` | Matches the container table in PERFORMANCE.md |
| Compiler fix, without the fix | copied the tree to the scratchpad, restored `flare/compiler.py` from `phase-5-frontend`, ran `env -u VIRTUAL_ENV pytest tests/test_compiler_location.py` | `1 failed`: `- /root/.solc-select/artifacts` vs `+ /home/claude/flare/.venv/.solc-select/artifacts`. The test is meaningful. |
| Live probes | own server on 8798 with a temporary FLARE_DB_PATH | see "Security and privacy probes" |

## Findings

### Critical
None.

### Important

**I-1. docs/UAT.md overclaims what the automated tests cover (steps 12 and 13, and parts of 2, 9, 10).**
`docs/UAT.md` "Automated coverage of this script": "Steps 2-8 and 10-14 are automated in `frontend/e2e/*.spec.ts` against a real server ... step 9 is covered by `frontend/tests/pages.test.tsx`." The tests do not support this for several steps:
- Step 12 (About and privacy shows what is checked, not checked, what is stored, the local-only approval): no test reads the About page content. `grep -n "about" frontend/e2e/*.ts` finds only the axe loops (`scan.spec.ts:87`, `responsive.spec.ts:7`); the unit test (`frontend/tests/pages.test.tsx:238-241`) checks only the "About FLARE" heading and the nav `aria-current`. Axe proves accessibility, not content.
- Step 13 (keyboard only for steps 2-3: every control reachable with Tab, focus visible, skip link works): the only test is `frontend/e2e/scan.spec.ts:96-103`. It presses Tab, checks the skip link has focus, presses Enter, Tab once more and checks the "File name" field has focus. It never runs a scan or reaches the download links by keyboard and does not check that focus is visible. Its title, "keyboard users can reach the form and run a scan", also says more than the body does.
- Step 2 expects the "What to change" text: not asserted (`scan.spec.ts:7-14` checks the verdict, the compartment count and FL-MR-001).
- Step 9 expects "with how to start it": the unit test (`pages.test.tsx:72`) asserts only "could not be reached".
- Step 10 expects the 95% interval: the e2e test (`scan.spec.ts:68-76`) checks recall, counts and one caveat, not the interval.

Per the review brief, an unsupported claim in the docs is Important. The same sentence is the basis of PHASE_COMPLETION_REPORT.md ("automated against a real server") and the traceability of the UAT row.
Fix (either): narrow the sentence to the steps and assertions actually tested and mark 12, 13 and the sub-expectations above as manual-only; or add the tests (About page text assertions; a keyboard test that tabs to Run scan, activates it with Enter and reaches a download link; assertions for "What to change" and the interval) and rename the keyboard test.

### Minor

**M-1. The compiler-location fix does nothing when a different venv is active.** `flare/compiler.py:18` only sets `VIRTUAL_ENV` when it is absent. Running FLARE's interpreter while another venv is activated:
```
$ VIRTUAL_ENV=/tmp/otherenv .venv/bin/python -c "import flare.compiler; from solc_select import constants as c; print(c.ARTIFACTS_DIR)"
/tmp/otherenv/.solc-select/artifacts
```
So `/path/FLARE/.venv/bin/flare scan` run from a shell with some other venv active looks in the wrong place and fails `UNSUPPORTED_COMPILER` (a clear failure, never a false result). The comment says "always use the venv's own directory", which is not what the code does. Setting `VIRTUAL_ENV = sys.prefix` unconditionally inside a venv would match the stated intent. The new test covers only the unset-versus-same-venv case.

**M-2. Side effects of the fix are correct but undocumented.** Without VIRTUAL_ENV (verified): the path is now `<venv>/.solc-select/artifacts` and `VIRTUAL_ENV` is exported into the FLARE process environment. Checked: the sandboxed worker is not affected, because `worker_env` (`flare/sandbox.py:29,47`) passes only PATH, LANG, LC_ALL and LC_CTYPE, and the worker gets the compiler path explicitly (`flare/engine.py:74`). Outside a venv nothing changes (`sys.prefix == sys.base_prefix`). The one visible effect: anyone who installed compilers earlier under `~/.solc-select` (one exists on this machine) and runs un-activated now gets `UNSUPPORTED_COMPILER` until they run `python -m flare.compiler install` again. RUNNING.md says "kept inside .venv" but neither CHANGELOG nor RELEASE_NOTES mentions the move. Mutating `os.environ` at import time is also a library side effect.

**M-3. KNOWN_LIMITATIONS.md is headed "as of Phase 5"** (line 1) in a 1.0.0 release; the file is otherwise current (SD-01, D-18, R-items). RELEASE_NOTES.md points readers to it. The title should say 1.0.0.

**M-4. "Release tests pass from a clean setup" is evidenced by the smoke script and probes, not by the test suite.** The `release-check` job (`ci.yml:102-132`) follows RUNNING.md (fresh venv, `pip install -e ".[dev]"`, `python -m flare.compiler install`, `npm ci && npm run build`, and, because each `run:` step is a new shell, runs un-activated, which is exactly the defect it found). It runs `phase4_smoke`, serves `/ui/`, `/benchmark`, `/recommendations` and the perf script. It does not run `pytest` or `npm test` (RUNNING.md's "Tests" block), and never runs `flare scan` (RUNNING.md's first command). The `test` job is also a fresh runner, so in practice the criterion holds. The wording in PHASE_COMPLETION_REPORT ("Release tests pass from a clean setup | CI job release-check") is a little stronger than the job. The `/ui/` check is only `grep '<div id="root">'`.

**M-5. `tests/test_release_load.py` does not itself exercise the BUSY path.** It asserts `codes.count(200) >= 2` and that all others are 429/BUSY; if the machine serves the six scans fast enough, it passes with six 200s and never produces a 429. I verified BUSY live: 12 concurrent scans against the default limit of 2 gave `[200, 200, 429 x10]`. The doc's claim ("end as 200 or 429") is accurate; the test is just weaker than its docstring's "burst" intent.

**M-6. `scripts/perf_baseline.py` silently skips a missing fixture** (`if not path.exists(): continue`), so a moved fixture would shrink the table without failing release-check. Also, PERFORMANCE.md's closing paragraph ("The first scan after start-up is slower (about 4 s here)") follows the CI table but describes the container measurement (CI p95 for the first case is 0.319 s). Wording only.

**M-7. Published benchmark metadata says `flare_version: 0.1.0`** (`benchmark/results/blind-1/metrics.json:8`) while the product is 1.0.0. This is accurate for the run that produced it, and `test_release_reproducibility.py` does not compare versions, so it will not drift silently, but a reader may be confused. A one-line note in the Benchmark docs would help.

**M-8. One damaged benchmark run hides all runs.** `_benchmark_runs()` raises `BENCHMARK_INVALID` (500) on the first bad file, so valid runs are also not served. Acceptable for a repository with one run; mention only.

## Exit criteria check (README section 8, Phase 6)

| Criterion | Verdict | Evidence and comment |
|---|---|---|
| Critical and high defects fixed or documented | Supported | Phase 5 minors M-1..M-6 closed (below); release-check defect fixed; open items in KNOWN_LIMITATIONS.md. This file is the Phase 6 gate. |
| Release tests pass from a clean setup | Supported with M-4 | CI run 46293665104 green; the job follows RUNNING.md |
| Research results reproduce from the repository | Supported | `tests/test_release_reproducibility.py` ran (not skipped) in my 290-pass run. It re-runs the real engine over the frozen corpus into a temp dir, asserts `tool_failures == []`, equal `corpus_sha256`, equal (id, categories, rules) for every contract and equal TP/FN/FP/recall/precision per category. It would fail if per_contract were empty or different. |
| Privacy statements match tested behaviour | Supported | `privacy.spec.ts` plants a unique comment marker, scans through the real UI, checks all non-/ui/ response bodies (asserts more than one body was captured), the PDF/MD/JSON downloads, a reload, localStorage, sessionStorage and cookies (`"{}{}"`). Not vacuous. It tests comments only; identifiers and literals are covered by the existing Python tests. My own probe agrees (below). |
| Artifact matches approved architecture | Supported | Single local process, 127.0.0.1, strict sandbox; `/health` reports version 1.0.0 and strict mode |
| Known limitations visible to users | Supported | About page ("What it does not check", Sandbox, Approved use), result "Not checked" list, Benchmark caveats, KNOWN_LIMITATIONS.md (see M-3) |
| Academic deliverables traceable | Supported | docs/TRACEABILITY.md; the test names it cites exist (I checked all of the Python ones by `grep "def <name>"`) and statuses are honest (FR-05 deferred, FR-10 out of scope) |
| User acceptance | Correctly NOT claimed | UAT.md "Owner acceptance record" is blank and says "has not been recorded"; PHASE_COMPLETION_REPORT lists it as an owner action; RELEASE_NOTES "Before tagging" lists it. See I-1 for the separate overclaim about automation. |
| Performance and load | Supported | PERFORMANCE.md numbers match the JSON and the CI log; described as machine-specific; no promise made |

Also checked: the RISK_ACCEPTANCE owner signature is still blank (line 86) and the docs say so everywhere; nothing claims it is signed.

## Phase 5 minor fixes

| Item | Closed? | Would the test fail without the fix? |
|---|---|---|
| M-1 corrupt metrics.json | Yes, `BENCHMARK_INVALID` 500 naming the run | Yes: old behaviour was 404, the test asserts 500 and the code |
| M-2 wrong-shaped metrics.json | Yes, shape validation (`flare/api.py:150-166`); 4 parametrised cases | Yes |
| M-3 `/ui/%00` | Yes. Live: `/ui/%00` returns 404 NOT_FOUND | Yes: the test asserts 404 on two paths |
| M-4 "None found" shown without a level | Yes, "Level not reported" | Yes: asserts the text and the absence of "None found" |
| M-5 axe at phone width | Yes, added to `responsive.spec.ts`; it found and fixed a real issue (unfocusable scrollable table) | Yes (it failed first per the log; passes now in my e2e run) |
| M-6 CORP and Permissions-Policy | Yes. Live `/health` headers include both | Yes |

## Security and privacy probes (live, port 8798, temporary DB)

- Headers on `/health`: CSP (`default-src 'self'; script-src 'self'; ... frame-ancestors 'none'`), nosniff, no-referrer, X-Frame-Options DENY, COOP and CORP same-origin, Permissions-Policy. All present.
- Traversal: `/ui/%2e%2e/%2e%2e/pyproject.toml` and `/ui/..%2f..%2fpyproject.toml` return 404 NOT_FOUND; `/ui/../../etc/passwd` returns the SPA index (the literal `..` is resolved by the client or router; no file is read); `/results/../../etc/passwd` 404; `/results/abc` 422 INVALID_SCAN_ID; `POST /scan` with name `../../x.sol` is rejected 422.
- Failed scan: `does_not_compile.sol` with a marker comment returned HTTP 200, `status: failed`, `overall_level: None`, no marker in the response. A scan with no pragma is 422 NO_PRAGMA.
- Source leakage: scanned `locked_ether.sol` with `// SECRETMARK_Y`. The result (200, complete, High), the md, json and pdf reports, the server log and the SQLite file bytes contained the marker 0 times (`grep -c`, `strings | grep -c`).
- Load: 12 concurrent scans at the default limit gave `[200, 200, 429 x10]`; the server stayed healthy.
- No detector or rule files changed in this range (`git diff --stat` shows only api.py, compiler.py and `__init__.py` under flare/), so the frozen benchmark set cannot have been used for tuning in Phase 6.
- Version 1.0.0 is consistent in `pyproject.toml`, `flare/__init__.py`, `frontend/package.json` and `/health`; the only remaining `0.1.0` strings are the recorded blind-1 run metadata (M-7) and a frontend test fixture.

## Declined to judge

- User acceptance: an owner action; not simulated and not claimed.
- The owner's personal signature on RISK_ACCEPTANCE.md section 6: not mine to assess.
- macOS behaviour on physical hardware, and the two macOS jobs' content: I relied on CI run 46293665104 being green and did not re-run macOS (no macOS host). UNVERIFIED locally.
- Ubuntu 24.04 and later AppArmor behaviour: not reproducible on this host; CI evidence only.
- Linux arm64 and qemu path (D-08): not tested.
- Whether the performance numbers generalise: they are machine-specific by the document's own statement.
- Quality of the research claims behind the six rules and the n=3 synthetic benchmark: outside Phase 6 scope; the limitation is documented.
- Detector false-negative and false-positive probing with new contracts: no detector changed in this phase, so I did not repeat the Phase 2-4 analysis.

## Release rating: 8 / 10

Reasons for the score: all test layers pass locally and in CI on a real server; the release-check job found and fixed a genuine first-run defect, and the fix has a test that I confirmed fails without it; privacy and failed-scan behaviour held under my probes; no mock metrics; the benchmark is shown to reproduce; the docs are honest about the owner actions still open and about not being an audit. Points lost for the UAT automation overclaim (I-1), the incomplete compiler-location fix and its undocumented migration effect (M-1, M-2), a stale "as of Phase 5" title on the user-facing limitations file, and two tests (load, keyboard) that are weaker than their names.

Reviewer: qa-security-validation (Sonnet)
Verdict: FAIL
