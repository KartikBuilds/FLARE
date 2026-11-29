# Phase completion report

Branch: `phase-1-backend-foundation` (local, in the verification clone; not pushed). Base: `process-departments` at `c36b291`.

## Verification of the existing repository (this session)
- Mac repo `/Users/bruh/FLARE`: 15 commits on `process-departments`, plus remote branches `main`, `phase-0-1-engine-core`, `phase-2-analysis-engine`. `git fsck` reports no corruption.
- Bundle `FLARE-full.bundle` (sha256 108ae205…): branch heads match the Mac repo. `phase-2-analysis-engine` is at `e45afa5`.
- Frontend `FLARE-frontend.zip` (sha256 c56a6543…): identical to the untracked `frontend/` folder on the Mac. Not modified, not started.
- Ledger `progress.md`: Tasks 1–3 complete; Task 4 blocked on arm64 (see D-08).

## Reconciliation with README §8 (before this session)
| Phase | State | Evidence |
|---|---|---|
| 1 Backend foundation | Partial before this session: no HTTP API, no config, no error envelope, no logging policy | Repo had only the engine modules |
| 2 Core analysis engine | Partial: Slither integration for one detector (locked-ether → Missing Recovery), no five-category taxonomy, no four classifications, no risk formula | `flare/mapping.py`; README §9.5 pending approval |
| 3 Security and reliability | Partial: subprocess timeout and separate worker. No CPU/memory limits, no network restriction, no fault-injection tests | `flare/engine.py`, `flare/worker.py` |
| 4 Backend integration | Not started: no API-to-engine path, no storage, no JSON/Markdown report | No HTTP route in repo |

## Phase 1: implemented this session
- Configuration: `flare/config.py`, validated, with defaults (tests: `tests/test_config.py`).
- API contract and error envelope: `flare/api.py`, `docs/api/CONTRACT.md` (tests: `tests/test_api.py`, `tests/test_api_filename.py`).
- Shared validation: `flare/source.py` `validate_text` (tests: `tests/test_validate_text.py`).
- Logging policy: access log fields, exception type only (tests: `tests/test_privacy_logging.py`).
- Pinned dependencies in `pyproject.toml`.

## Test results (actual, latest)
- Full suite on this arm64 VM with the real x86-64 solc under qemu user-mode emulation: **155 passed, 0 failed** (after Phase 2). Earlier in the session, before emulation, 11 solc tests failed with `COMPILE_FAILED`; they pass now with no mock compiler (D-08).
- Live server smoke test (Phase 1): `/health` 200; valid `/scan` 501 `ANALYSIS_NOT_CONNECTED` (to change in Phase 4); import `/scan` 422; unknown result 404; no source text in logs.

## Phase 1 exit criteria
| Criterion | Status |
|---|---|
| Backend starts with valid config; fails clearly on invalid config | Met (tests and live start) |
| Schema/migrations apply cleanly | Not applicable (no database in Phase 1, D-02) |
| API request and response shapes documented and validated | Documented (`docs/api/CONTRACT.md`); validated by tests. OpenAPI not yet reviewed against it |
| Malformed and oversized input rejected before analysis | Met (tests) |
| One documented error format | Met (tests) |
| Tests prove source is not written to logs | Met for the paths tested (tests) |
| CI runs the documented checks | **Not verified**: branch not pushed. CI runs on Linux x86-64 and would run all tests |

**Phase 1 status: not fully passed.** Its 35 tests pass locally. The CI criterion needs an x86-64 run, which requires pushing the branch (not done without your go-ahead), and the OpenAPI review is open.

## Phase 2: Core analysis engine
Implemented: `flare/rules.py` (6 versioned rules, each with category, severity, recommendation and evidence reference), `flare/detectors/` (4 custom Slither detectors for P1, P3, P4, P5, plus stock `locked-ether` and `unchecked-transfer` mapped to rules), unclassified findings kept in a separate visible list, analyzer run metadata (version, exit code, duration, command with the private path redacted), `parse_worker_output` (any unreadable output is a failure), expanded `not_checked`, frozen benchmark with `scripts/run_benchmark.py`.

Benchmark `blind-1` (33 synthetic contracts, frozen before any detector existed; detectors developed on separate fixtures): recall 3/3 in every category, no control flagged for its own category, no tool failures. One safe-for-Withdrawal-Failures contract (`wf_s3_bounded_array`) is flagged under Transfer Logic; the finding is legitimate under P4 but outside the pre-registered labels, so it is reported. n=3 per category: the 95% lower bound on recall is 0.44. This is not evidence of real-world accuracy (`benchmark/README.md`).

| Phase 2 exit criterion | Status |
|---|---|
| Real analyzer output used; sample findings cannot appear as real | Met: no sample data in the scan path (tests with real compiler) |
| Parser tests: normal, empty, malformed, partial | Met (`tests/test_parser.py`, 6 tests) |
| Every classification traceable to rule and evidence | Met (`tests/test_rules.py`, `tests/test_classification.py`); one evidence file reference per rule |
| Unknown findings remain visible | Met (`tests/test_classification.py`) |
| Risk scoring with boundary tests and rationale | **Deferred by your decision.** The result carries the highest severity only, no number |
| Benchmark tables regenerable from saved raw outputs | Met (`tests/test_benchmark_results.py`) |
| Accuracy claims limited to dataset and method | Met in `benchmark/README.md` |

Phase 2 status: **passed except the risk-score criterion, which is deferred on your instruction.** Not yet done: Percent Finance primary-category ruling, Aderyn/Mythril/Securify comparison, the four fund-access classifications (source not found; the five categories in README §4.2 are used).

## Phase 3: Backend security and reliability
Implemented: `flare/sandbox.py` (restricted worker execution), `flare/limits.py` (concurrent-scan cap that rejects with `BUSY`), new settings `FLARE_MAX_MEMORY_MB`, `FLARE_MAX_CONCURRENT_SCANS`, `FLARE_DB_PATH`, worker fix so a compiler that could not run is `ANALYZER_FAILED`, not `COMPILE_FAILED`, dependency audit.

Verified by tests that run hostile child processes (`tests/test_sandbox.py`, 9 tests) and the real analyzer (`tests/test_reliability.py`, 13 tests):
- environment allow-list: injected `AWS_SECRET_ACCESS_KEY` and `GITHUB_TOKEN` are absent in the child;
- timeout kills the whole process group (a `sleep` grandchild is dead afterwards); strays are reaped after a normal exit;
- CPU limit stops a busy loop; file-size limit stops a 10 MB write; memory limit stops a 1 GiB allocation (Linux);
- network: a connection to a listening loopback socket succeeds without isolation (control) and fails inside the worker's empty network namespace (Linux, unprivileged user namespace);
- worker SIGKILL, garbage output, non-zero exit, hang, and memory exhaustion each give a labelled `failed` or `incomplete` result with no findings and no overall level;
- temp directory is empty after success, compile failure, timeout, worker failure and an engine exception;
- a canary string placed in a comment and a string literal is absent from results, logs and stderr, for success, compile failure and timeout;
- four concurrent real scans return their own results, and the limiter rejects past capacity and releases on error.

Dependency review: `pip-audit` found 14 advisories in starlette 0.41.3 (via fastapi 0.115.6). Upgraded to fastapi 0.165.0 / starlette 1.10.0; re-audit reports no known vulnerabilities; full suite still passes. starlette is a transitive dependency and is not pinned in `pyproject.toml`.

| Phase 3 exit criterion | Status |
|---|---|
| Isolation controls demonstrated by tests | Met on Linux. **On macOS** only environment, process-group, CPU and file-size controls apply; memory and network isolation are not enforced (see KNOWN_LIMITATIONS) |
| Timeout and resource-limit tests pass | Met |
| Temp source cleanup tested on success and failure paths | Met |
| Known source string absent from persisted records, logs, errors, monitoring | Met for results, logs and stderr. Persisted records: the database does not exist yet (Phase 4 test). No monitoring payloads exist |
| Failure modes give clear failure or labelled partial result | Met |
| No error path produces a normal-looking success | Met for the paths above |
| Remaining risks documented | Yes, KNOWN_LIMITATIONS.md |

Phase 3 status: **passed on Linux; passed with documented gaps on macOS.** Rate limiting by client is not implemented (local-first, single user); concurrency is capped instead.

## Phase 4: not started at the time of this section.

## What I need from you (non-blocking so far)
1. The source of the four fund-access classifications (not found in any accessible document).
2. Approval to push the branch to GitHub so CI can run on x86-64 (not pushed).
3. Percent Finance primary category (Library Dependencies vs State Transitions).
4. Permission to delete the stale lock file in the Mac repo (`.git/stale-maintenance-lock-from-phase1-fetch`).
