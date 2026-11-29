# Phase completion report (Phases 1–4)

Branch: `phase-1-backend-foundation` on GitHub (`KartikBuilds/FLARE`). Phases 5 and 6 have not been started.
A phase is marked **passed** only when every README exit criterion has evidence. Anything else is marked **not passed** with the reason.

## Summary

| Phase | Status | Open criteria |
|---|---|---|
| 1 Backend foundation | **Not passed** | CI green on the current commit (see CI section) |
| 2 Core analysis engine | **Not passed** | Risk-scoring criterion: formally pending an approved specification change |
| 3 Security and reliability | **Not passed** | Network isolation not demonstrated on the GitHub runner; macOS controls unverified on hardware; owner acceptance of remaining risks |
| 4 Backend integration | **Not passed** | Inherits Phase 1 CI result; macOS run not performed |

## Evidence environments
- **Native x86-64 Linux (this container):** full suite under Python 3.11 and 3.13, CI settings (`FLARE_ALLOW_COMPILER_DOWNLOAD=0`, pinned compilers installed): **216 passed, 1 skipped** (the skip is the macOS-only test).
- **GitHub Actions, ubuntu-latest, Python 3.11:** see CI section below.
- **arm64 Linux with qemu-emulated x86-64 compilers:** earlier runs, 208 passed (before the compiler policy and OpenAPI changes; not re-run).
- **macOS:** not run. No macOS hardware is available to this project.

## Phase 1: Backend foundation

| Exit criterion | Status | Evidence |
|---|---|---|
| Starts with valid configuration; fails clearly when invalid | Met | `tests/test_config.py` (invalid values name the variable) |
| Schema/migrations apply cleanly to a fresh database | Met | `tests/test_store.py`: fresh database gets schema version 1, opening twice is idempotent |
| API request and response shapes documented and validated | Met | `docs/api/CONTRACT.md`; `tests/test_api_scan.py::test_openapi_matches_documented_responses` pins the generated OpenAPI to the documented codes and the error envelope |
| Malformed and oversized input rejected before analysis | Met | `tests/test_api.py`, `tests/test_validate_text.py`; rejected input is not stored (`test_input_errors_are_rejected_before_analysis_and_not_stored`) |
| One documented error format | Met | `ErrorEnvelope` in the OpenAPI schema; `tests/test_api.py` |
| Tests prove source text is not written to logs | Met | `tests/test_privacy_logging.py`; canary test in `tests/test_api_scan.py` (absent from responses, reports, logs, stderr and raw SQLite bytes) |
| CI runs the documented checks successfully | **Pending** | See CI section |
| Initial health checks | Met | `/health` tested |

## Phase 2: Core analysis engine

| Exit criterion | Status | Evidence |
|---|---|---|
| Real analyzer output used; sample findings cannot appear | Met | Production path has no sample data; `test_no_sample_or_placeholder_findings_in_production_code`; results come from the real worker |
| Parser tests cover normal, empty, malformed and partial output | Met | `tests/test_parser.py` (6 tests) |
| Every classification traceable to a rule and evidence | Met | `tests/test_rules.py`, `tests/test_classification.py`; each rule carries an evidence reference |
| Unknown findings remain visible | Met | `tests/test_classification.py`; results carry an `unclassified` list |
| **Risk scoring has boundary tests and a documented rationale** | **Formally pending an approved specification change** | No formula, weights or thresholds have been approved. Per the owner's instruction, the frontend shows severity only. This criterion cannot be marked complete without the formula, so Phase 2 is not passed. |
| Benchmark tables regenerable from saved raw outputs | Met | `scripts/run_benchmark.py`; `tests/test_benchmark_results.py` recomputes the saved metrics from the raw files |
| Accuracy claims limited to the dataset and method | Met | `benchmark/README.md`, `KNOWN_LIMITATIONS.md` |

**Benchmark result (blind run `blind-1`, 33 synthetic contracts):** recall 3/3 in every category; no control flagged for its own category; one safe contract flagged under a different category (Transfer Logic), reported rather than hidden. With 3 contracts per category the 95% lower bound on recall is 0.44. This does not measure real-world accuracy.

**Fund-access classifications** (owner-approved definitions, `docs/CLASSIFICATIONS.md`): applied to the research incidents with decision rules and stated assumptions. These are research labels; FLARE does not compute them.

**Percent Finance:** root cause verified on Blockscout (old `CEther` declares `getBorrowRate` returning `(uint, uint)`; the new model returns `uint`). Category: **Library Dependencies**, under the owner's rule that an external dependency incompatibility maps there. Classification: ETH market **Permanent Lock**; USDC and WBTC markets **Conditional Lock**.

## Phase 3: Security and reliability

| Exit criterion | Status | Evidence |
|---|---|---|
| Isolation controls demonstrated by tests, not configuration | **Partly met** | Environment allow-list, process-group kill, CPU and file-size limits: tested on Linux and on the GitHub runner. Memory limit: enforced on Linux, confirmed by probe and by the runner. **Network isolation: tested locally on Linux, but skipped on the GitHub runner** because its probe failed there. **macOS network and write controls: implemented, not verified on hardware.** |
| Timeout and resource-limit tests pass | Met | `tests/test_sandbox.py`, `tests/test_reliability.py` |
| Temporary source cleanup tested on success and failure paths | Met | `tests/test_reliability.py` (success, compile failure, timeout, worker failure, engine exception) |
| A known source string absent from persisted records, logs, errors and monitoring payloads | Met for records, logs and errors. Monitoring: no monitoring payloads exist in the product, so the criterion is vacuous there. | Canary tests |
| Failure modes return a clear failure or labelled partial result | Met | `test_worker_failures_are_labelled`, timeout and compile tests |
| No error path silently produces a normal-looking success | Met for the tested paths | Failed and incomplete results have no findings and no overall level |
| Remaining risks documented and explicitly accepted or fixed | **Documented; owner acceptance outstanding** | `KNOWN_LIMITATIONS.md` |

## Phase 4: Complete backend integration

| Exit criterion | Status | Evidence |
|---|---|---|
| A real contract submitted through the API produces a traceable result | Met | `tests/test_api_scan.py`; live smoke test over HTTP (locked_ether → FL-MR-001) |
| Stored results retrievable and match the completed scan | Met | `GET /results/{id}` equals the `POST /scan` body (`test_real_contract_gives_a_traceable_stored_result`) |
| Invalid, failed, timed-out and partial scans have documented API behaviour | Met | `docs/api/CONTRACT.md`; tests for compile failure, timeout, busy, unsupported compiler |
| Report generation works or is identified as out of scope | Met | Markdown and JSON from the stored result; PDF is out of scope and documented |
| API and integration tests pass from a clean environment | **Pending CI**; native x86-64 clean clone passes | See CI section |
| No sample findings returned by the production scan path | Met | `test_no_sample_or_placeholder_findings_in_production_code` |
| Backend acceptance evidence recorded | This report | |

## Changes in this review
- Compilers: scans no longer download; a pinned set (0.4.26, 0.5.17, 0.6.12, 0.7.6, 0.8.24, 0.8.39) is installed with `python -m flare.compiler install`. CI uses the same command.
- Sandbox: memory and network controls are reported only when a probe on the host confirms them. Linux network probe checks the namespace's interfaces. macOS adds a `sandbox-exec` profile (network and writes outside the work directory denied), used only after a canary run. Not verified on macOS hardware.
- OpenAPI: error envelope, result schema and per-route status codes declared; pinned by a test.
- Fund-access classifications documented (`docs/CLASSIFICATIONS.md`).
- A memory-test premise was wrong: 64 MB is enough for Python 3.11 to run a scan, so the enforcement check now uses 16 MB, which is below the measured floor on both 3.11 and 3.13.
- Git: stale zero-byte lock files left by earlier fetches were verified (no Git process running; zero bytes) and deleted. The temporary bundle written into the project folder by mistake was removed.

## CI
The workflow `.github/workflows/ci.yml` runs on every push. Its test job:
1. installs the package with dev extras;
2. runs `python -m flare.compiler install` (the pinned compilers);
3. checks every pinned compiler is present;
4. prints the sandbox controls the runner enforces (`python -m flare.sandbox`);
5. runs the full test suite with `FLARE_ALLOW_COMPILER_DOWNLOAD=0`.

**Run `46245083987` (commit `818f06c`):** the compiler steps passed on the native runner. One test failed: the 64 MB memory check. The cause is the test premise described above, not a sandbox failure. It is fixed in later commits.

**Run `46246194607` (commit `498a533`):** the same test failed, plus the network-isolation test was skipped. The skip means the network probe failed on the runner. The likely cause is the runner's restriction on unprivileged user namespaces, which `unshare -rn` needs. This is not confirmed, and the log does not show the `unshare` error. Step 4 of the current workflow records the controls the runner enforces.

**Current commit `d8069e6`:** status below.

## What remains before any phase can be marked passed
1. CI green on the current commit (Phase 1 and Phase 4).
2. Approved risk-score formula with boundary tests, or an approved change to the README removing the criterion (Phase 2).
3. Network isolation demonstrated on the CI runner, or the criterion formally changed to the runner's actual capability (Phase 3).
4. A macOS run that confirms the sandbox status flags on hardware (Phase 3, and Phase 4 platform coverage).
5. Owner acceptance of the remaining risks in `KNOWN_LIMITATIONS.md` (Phase 3).
6. Native arm64 compiler support, or documented acceptance that arm64 uses emulation (all phases).

## Test ledger (changes to existing tests, all deliberate)
- `tests/test_api.py`: the Phase 1 expectation of `501 ANALYSIS_NOT_CONNECTED` was removed; Phase 4 replaces that behaviour.
- `tests/test_privacy_logging.py`, `tests/test_api_filename.py`: use a temporary database; the unexpected-error test patches `flare.service.validate_text`, because validation moved into the service. Assertions unchanged.
- `tests/test_models.py`: expected analyzer dict gained `exit_code`, `duration_ms`, `command`.
- `tests/test_rules.py`: `test_every_category_has_a_rule` re-enabled.
- `tests/test_reliability.py`: memory test changed from 64 MB to 16 MB, because 64 MB does not stop Python 3.11 (measured). The assertion is unchanged.
- `tests/test_sandbox.py`: process liveness checks treat zombie processes as dead; status keys include `write_restriction`.
