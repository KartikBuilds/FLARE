# Phase completion report (Phases 1–4)

Branches on GitHub (`KartikBuilds/FLARE`): `phase-1-backend-foundation` (green commit `d8069e6`, preserved unchanged) and `phase-2-4-closure` (further changes). Phases 5 and 6 have not been started. Nothing has been pushed to `main`.
A phase is marked **passed** only when every README exit criterion has evidence. A skipped test is never counted as a pass. Anything else is marked **not passed** with the reason.

## Summary

| Phase | Status | Open criteria |
|---|---|---|
| 1 Backend foundation | **Passed** (all 8 criteria have evidence) | none |
| 2 Core analysis engine | **Not passed** | Risk-scoring criterion **deferred by owner decision (SD-01, Option C)**; rescheduled, release not yet assigned. Phase 2 cannot pass against the README as written until the README records the deferral (not made). |
| 3 Security and reliability | **Not passed** | Risk sign-off **pending individual owner review** of R-01 to R-11 (`docs/security/RISK_ACCEPTANCE.md`). macOS verification accepted as GitHub-hosted macOS VM evidence (not physical-Mac testing). R-01 surfacing implemented. |
| 4 Backend integration | **All 7 criteria have evidence** | Depends on the Phase 2 and Phase 3 items above; not marked fully closed |

## Evidence environments
- **GitHub Actions, ubuntu-latest (Ubuntu 26.04), Python 3.11, native x86-64:** commit `4ce7b9c`, run `46250959862`: **232 passed, 2 skipped** (both skips are macOS-only tests). The network-isolation test ran and passed there only after the runner's AppArmor restriction was relaxed (see Phase 3); the unmodified runner reports `network_isolation: false`.
- **GitHub Actions, macOS (virtual machines, not physical hardware):** same run. `macos-latest`: macOS 26.7.2 arm64, **232 passed, 2 skipped**. `macos-15-intel`: macOS 15.7.9 x86-64, **232 passed, 2 skipped**. Skips on both: the memory-limit tests (not enforced on macOS) and the Linux-only `test_memory_limit_stops_large_allocation`. The network test, the write-restriction test, all six pinned-compiler execution tests and the live-server Phase 4 workflow **passed** on both.
- **Native x86-64 Linux container, Python 3.11 and 3.13:** 232 passed, 2 skipped, at commit `4ce7b9c`.
- **Not run:** physical Mac, arm64 Linux with the new tests, Windows.

## Phase 1: Backend foundation

| Exit criterion | Status | Evidence |
|---|---|---|
| Starts with valid configuration; fails clearly when invalid | Met | `tests/test_config.py` (invalid values name the variable) |
| Schema/migrations apply cleanly to a fresh database | Met | `tests/test_store.py`: fresh database gets schema version 1, opening twice is idempotent |
| API request and response shapes documented and validated | Met | `docs/api/CONTRACT.md`; `tests/test_api_scan.py::test_openapi_matches_documented_responses` pins the generated OpenAPI to the documented codes and the error envelope |
| Malformed and oversized input rejected before analysis | Met | `tests/test_api.py`, `tests/test_validate_text.py`; rejected input is not stored (`test_input_errors_are_rejected_before_analysis_and_not_stored`) |
| One documented error format | Met | `ErrorEnvelope` in the OpenAPI schema; `tests/test_api.py` |
| Tests prove source text is not written to logs | Met | `tests/test_privacy_logging.py`; canary test in `tests/test_api_scan.py` (absent from responses, reports, logs, stderr and raw SQLite bytes) |
| CI runs the documented checks successfully | Met | Run `46246533202` on `d8069e6`: 215 passed, 2 skipped; later runs on `phase-2-4-closure` also green (see CI section) |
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
| Isolation controls demonstrated by tests, not configuration | **Met where a control is enforced; three host limits remain, all documented** | Environment allow-list, process-group kill, CPU and file-size limits: pass on Linux and both macOS VMs. Memory limit: passes on Linux; **not enforced on macOS** (probe false, test skipped, not counted). Network isolation: passes through the real worker on `ubuntu-22.04` unmodified, on `ubuntu-latest` after relaxing `kernel.apparmor_restrict_unprivileged_userns`, and on both macOS VMs; **not enforced on an unmodified `ubuntu-latest`** (see network diagnosis below). macOS write restriction: passes through the real worker on both macOS VMs. |
| Timeout and resource-limit tests pass | Met | `tests/test_sandbox.py`, `tests/test_reliability.py` |
| Temporary source cleanup tested on success and failure paths | Met | `tests/test_reliability.py` (success, compile failure, timeout, worker failure, engine exception) |
| A known source string absent from persisted records, logs, errors and monitoring payloads | Met for records, logs and errors. Monitoring: no monitoring payloads exist, so vacuous. | Canary tests; `scripts/phase4_smoke` `source_not_stored` on a live server, on Linux and both macOS VMs |
| Failure modes return a clear failure or labelled partial result | Met | `test_worker_failures_are_labelled`, timeout and compile tests |
| No error path silently produces a normal-looking success | Met for the tested paths. **One gap found**: a host without a control runs scans without it and the API does not say so (R-01) | Failed and incomplete results have no findings and no overall level |
| Remaining risks documented and explicitly accepted or fixed | **Open: documented, owner acceptance outstanding** | `KNOWN_LIMITATIONS.md`; `docs/security/RISK_ACCEPTANCE.md` (draft, unsigned) |

### Network isolation: cause of the CI skip (diagnosed)
Run `46250228831`, job `network-isolation-diagnosis`, two images:
- `ubuntu-22.04` (kernel 6.8): `kernel.apparmor_restrict_unprivileged_userns = 0`. `unshare -rn true` exits 0. FLARE's probe reports `network_isolation: true`. `test_network_is_unreachable_from_the_worker` PASSED with no changes.
- `ubuntu-latest` = Ubuntu 26.04.1 (kernel 7.0): `kernel.apparmor_restrict_unprivileged_userns = 1`. `unshare -rn true` fails: `unshare: write failed /proc/self/uid_map: Operation not permitted`. Kernel log: `apparmor="DENIED" operation="capable" profile="unprivileged_userns" comm="unshare" capname="sys_admin"`. `sudo unshare -n` (no user namespace) works and shows only `lo`, so the kernel supports network namespaces. After `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0`, `unshare -rn true` exits 0, the probe reports `network_isolation: true`, and the network test PASSED.
- **Conclusion: runner configuration (the OS's AppArmor policy), not FLARE's implementation.** FLARE's probe was correct to report false. Consequence for users: a default Ubuntu 24.04+ install does not get network isolation unless the restriction is relaxed or an AppArmor profile allows `unshare`. The CI `test` job now relaxes the setting on its throwaway runner and records the unmodified state in an earlier step; run `46250959862` shows the test PASSED there. **Network isolation is demonstrated, on the hosts listed above; it is not demonstrated on an unmodified `ubuntu-latest` and is not claimed there.**

### macOS controls (GitHub-hosted VMs)
Both VMs: `sandbox-exec` present; probes report `network_isolation: true`, `write_restriction: true`, `memory_limit: false`. Behavioural tests through `run_worker` passed. All six pinned compilers executed and compiled a trivial contract on arm64 and x86-64. **Not physical hardware.** `docs/MACOS_VERIFICATION.md` is the procedure for the owner's Mac.

## Phase 4: Complete backend integration

| Exit criterion | Status | Evidence |
|---|---|---|
| A real contract submitted through the API produces a traceable result | Met | `tests/test_api_scan.py`; live smoke test over HTTP (locked_ether → FL-MR-001) |
| Stored results retrievable and match the completed scan | Met | `GET /results/{id}` equals the `POST /scan` body (`test_real_contract_gives_a_traceable_stored_result`) |
| Invalid, failed, timed-out and partial scans have documented API behaviour | Met | `docs/api/CONTRACT.md`; tests for compile failure, timeout, busy, unsupported compiler |
| Report generation works or is identified as out of scope | Met | Markdown and JSON from the stored result; PDF is out of scope and documented |
| API and integration tests pass from a clean environment | Met | Fresh GitHub runners install from scratch and pass: Linux, macOS arm64, macOS x86-64 (run `46250959862`); `scripts/phase4_smoke` runs the whole workflow against a live server with the real compiler and Slither on all three |
| No sample findings returned by the production scan path | Met | `test_no_sample_or_placeholder_findings_in_production_code` |
| Backend acceptance evidence recorded | Met | This report |

## Changes since the first report
- Compilers: scans no longer download; a pinned set (0.4.26, 0.5.17, 0.6.12, 0.7.6, 0.8.24, 0.8.39) is installed with `python -m flare.compiler install`. A new test requires every pinned compiler to execute and compile, not merely be installed.
- Sandbox: controls are reported only when a probe confirms them. New `python -m flare.sandbox --explain` records the raw evidence (kernel settings, command exit codes and stderr; never source).
- **Defect found by the macOS CI run and fixed:** `isolate_network=False` was ignored on macOS (the profile was applied anyway). Run `46250560332` failed on a control assertion that exposed it. Fixed by extracting `restricted_command` (test `test_isolate_network_false_leaves_the_command_unwrapped_on_every_platform`). Production always used `True`, so there was no security impact.
- Decision record `docs/SPEC_DECISION_SD-01_RISK_SCORING.md` and `DECISIONS.md` D-15 for the risk score.
- `scripts/phase4_smoke.py`: the Phase 4 workflow against a live server, with eight checks.
- OpenAPI, fund-access classifications and the memory-test premise: as in the first report.

## CI runs (all on GitHub-hosted runners)
| Run | Commit | Result | What it showed |
|---|---|---|---|
| `46246533202` | `d8069e6` | success, 215 passed, 2 skipped | Phase 1 CI criterion met. Network test skipped (probe false), memory test passed. |
| `46250228831` | `62e4091` | success | Network diagnosis (above); macOS probes true on both VMs; Phase 4 workflow passed on macOS. |
| `46250560332` | `57e2cd1` | **failure** | Both macOS jobs failed one test: its control line showed `isolate_network=False` still sandboxed on macOS. The Linux job passed with the network test running. |
| `46250959862` | `4ce7b9c` | success | All jobs green after the fix. 232 passed, 2 skipped on Linux and on both macOS VMs. |

## What remains
1. **Phase 2:** owner decision on SD-01 (options A, B or C). Until then the risk-scoring criterion stays open and Phase 2 is not passed.
2. **Phase 3:** owner review and signature of `docs/security/RISK_ACCEPTANCE.md`. R-01 (silent downgrade when a control is missing) is the item the engineering side recommends fixing first; it is not implemented.
3. **Phase 3:** run `docs/MACOS_VERIFICATION.md` on physical hardware, or accept the GitHub-hosted VM evidence in writing.
4. Native arm64 Linux compiler support, or acceptance that arm64 Linux uses emulation (unchanged).

## Test ledger (changes to existing tests, all deliberate)
- `tests/test_api.py`: the Phase 1 expectation of `501 ANALYSIS_NOT_CONNECTED` was removed; Phase 4 replaces that behaviour.
- `tests/test_privacy_logging.py`, `tests/test_api_filename.py`: use a temporary database; the unexpected-error test patches `flare.service.validate_text`, because validation moved into the service. Assertions unchanged.
- `tests/test_models.py`: expected analyzer dict gained `exit_code`, `duration_ms`, `command`.
- `tests/test_rules.py`: `test_every_category_has_a_rule` re-enabled.
- `tests/test_reliability.py`: memory test changed from 64 MB to 16 MB, because 64 MB does not stop Python 3.11 (measured). The assertion is unchanged.
- `tests/test_sandbox.py`: process liveness checks treat zombie processes as dead; status keys include `write_restriction`.
- `tests/test_sandbox.py`: network test now runs on macOS as well as Linux (skips only where the probe says not enforced); added a macOS behavioural write test, `explain` test and a command-selection test. `tests/test_overall_level.py` pins the existing severity rule and was passing when written (characterization). `tests/test_compiler_policy.py`: added an execute-and-compile test per pinned compiler.

## Closure update (owner instructions, 2026-11-29)

**Decisions applied**
- **SD-01 (Phase 2): Option C.** The numeric risk score is deferred and rescheduled. No formula was invented; the README was not amended; the original requirement is not claimed as met. Record: `docs/SPEC_DECISION_SD-01_RISK_SCORING.md` section 7, DECISIONS D-15.
- **Risk sign-off (Phase 3): pending individual review.** Full register R-01 to R-11 in `docs/security/RISK_ACCEPTANCE.md`. Section 6 is blank and unsigned.
- **macOS verification (Phase 3): accepted as GitHub-hosted macOS VM evidence.** This is not physical-Mac testing. Physical-Mac verification remains available through `docs/MACOS_VERIFICATION.md`.
- **R-01 silent sandbox downgrade (Phase 3): surfaced.** `GET /health`, `POST /scan` and `GET /results/{id}` return `sandbox.controls` (each with `enforced` and `reason`) and `sandbox.unavailable`. Built test-first (`tests/test_sandbox_status_api.py`, 4 tests). The status is the live status of the serving host, not stored with the scan (no schema change). The JSON and Markdown reports stay the stored record and do not include it. Refusing to scan on a missing control is not implemented and needs a decision.

**macOS CI evidence and its limits** (GitHub-hosted virtual machines, not physical hardware)
- `macos-latest`: macOS 26.7.2, arm64. `macos-15-intel`: macOS 15.7.9, x86-64. Both run `sandbox-exec`.
- Both: network isolation and write restriction probes true; memory limit false (not enforced on macOS); behavioural network and write tests pass through the real worker; all six pinned compilers execute and compile; full suite passes; Phase 4 smoke workflow passes all eight checks against a live server with the real compiler and Slither.
- Limits: virtual machines, not hardware. `sandbox-exec` is deprecated by Apple. No memory limit on macOS.

**Sign-off status**
- Phase 1: all criteria evidenced.
- Phase 2: open (criterion deferred, README amendment outstanding).
- Phase 3: open (risk sign-off pending; physical-Mac verification not done; R-01 refusal decision open).
- Phase 4: criteria evidenced; not fully closed while Phases 2 and 3 are open.
