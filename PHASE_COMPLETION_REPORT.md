# Phase completion report (Phases 1–6)

Branches on GitHub (`KartikBuilds/FLARE`): `phase-1-backend-foundation` (green commit `d8069e6`, preserved unchanged), `phase-2-4-closure` (Phases 1–4), `phase-5-frontend` and `phase-6-release`, merged into `main` in that order on 2026-11-30 as PRs #1–#3 under the owner's written authorisation (no direct pushes to `main`, no force pushes). Every `Verdict` file was written by an independent reviewer agent and committed unedited. Reviewer models: Phases 1–4 rounds 1–2 ran on Opus, the same model as the builder; round 3 on Sonnet supplies the different-model review. Phases 5 and 6 and the release closure were reviewed on Sonnet (builder Opus). The planned Fable reviewer was unavailable (paid credits).
A skipped test is never counted as a pass. Status vocabulary: **PASS**, **PASS WITH ACCEPTED LIMITATIONS**, **BLOCKED**.

## Summary

| Phase | Status | Basis |
|---|---|---|
| 1 Backend foundation | **PASS** | All 8 criteria evidenced; CI green |
| 2 Core analysis engine | **PASS WITH ACCEPTED LIMITATIONS** | 6 of 7 criteria evidenced. The risk-scoring criterion is **deferred to the first subsequent release by owner decision (SD-01, Option C)**; README amended; not implemented, not claimed as met |
| 3 Security and reliability | **PASS WITH ACCEPTED LIMITATIONS** | All criteria satisfied. R-01 and R-06 fixed; R-11 audited; all 11 risks accepted by the owner in writing (2026-11-29 17:23 IST), conditional and limited to local trusted-machine use. Personal signature line left blank for the owner |
| 4 Backend integration | **PASS** | All 7 criteria evidenced, including the live-server workflow on Linux and both macOS architectures |
| 5 Frontend | **PASS** (gate Sonnet, merged PR #2) | Web interface on the verified API; unit, end-to-end, accessibility and build checks in CI |
| 6 Verification and release | **PASS WITH ACCEPTED LIMITATIONS** (QA and research gates Sonnet, merged PR #3); owner hands-on UAT not recorded | End-to-end, privacy, load, reproducibility and clean-setup release checks; UAT script; traceability; release notes |
| **Overall (Phases 1–4)** | **PASS WITH ACCEPTED LIMITATIONS** | Limitations: numeric score deferred (SD-01); risks R-01 to R-11 accepted for local trusted-machine use only; no physical-Mac testing; shared, untrusted-source or public deployment not approved |

## Evidence environments (all CI on GitHub-hosted runners; none on a physical Mac)
- **Linux, Ubuntu 26.04 (`ubuntu-latest`), Python 3.11, x86-64:** 252 passed, 2 skipped (the two macOS-only tests).
- **macOS 26.7.2 arm64 (virtual machine):** 252 passed, 2 skipped (the two memory-limit tests; the control is not enforced on macOS).
- **macOS 15.7.9 x86-64 (virtual machine):** 252 passed, 2 skipped (same two).
- **Ubuntu 22.04 and 26.04 diagnosis jobs:** network-isolation behaviour, strict-mode refusal on the unmodified host, AppArmor profile experiment.
- **Native x86-64 Linux container:** Python 3.11 and 3.13, 252 passed, 2 skipped; clean clone of the pushed branch at `325fcdd` (fresh venv, compilers installed): 252 passed, 2 skipped, Phase 4 smoke 8/8.
- **Owner-accepted verification basis:** GitHub-hosted macOS VM results. **Physical-Mac testing did not occur.**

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
| **Risk scoring has boundary tests and a documented rationale** | **Deferred (owner decision SD-01, Option C): not met, not claimed** | Deferred to the first subsequent release; README §9.5, FR-05 and the Phase 2 scope and exit-criterion text carry deferral markers. No formula invented. Current behaviour (overall level = highest classified severity) is pinned by `tests/test_overall_level.py` but is not the §9.5 score. Record: `docs/SPEC_DECISION_SD-01_RISK_SCORING.md`, D-15. |
| Benchmark tables regenerable from saved raw outputs | Met | `scripts/run_benchmark.py`; `tests/test_benchmark_results.py` recomputes the saved metrics from the raw files |
| Accuracy claims limited to the dataset and method | Met | `benchmark/README.md`, `KNOWN_LIMITATIONS.md` |

**Benchmark result (blind run `blind-1`, 33 synthetic contracts):** recall 3/3 in every category; no control flagged for its own category; one safe contract flagged under a different category (Transfer Logic), reported rather than hidden. With 3 contracts per category the 95% lower bound on recall is 0.44. This does not measure real-world accuracy.

**Fund-access classifications** (owner-approved definitions, `docs/CLASSIFICATIONS.md`): applied to the research incidents with decision rules and stated assumptions. These are research labels; FLARE does not compute them.

**Percent Finance:** root cause verified on Blockscout (old `CEther` declares `getBorrowRate` returning `(uint, uint)`; the new model returns `uint`). Category: **Library Dependencies**, under the owner's rule that an external dependency incompatibility maps there. Classification: ETH market **Permanent Lock**; USDC and WBTC markets **Conditional Lock**.

## Phase 3: Security and reliability

| Exit criterion | Status | Evidence |
|---|---|---|
| Isolation controls demonstrated by tests, not configuration | **Met where a control is enforced; three host limits remain, all documented** | Environment allow-list, process-group kill, CPU and file-size limits: pass on Linux and both macOS VMs. Memory limit: passes on Linux; **not enforced on macOS** (probe false, test skipped, not counted). Network isolation: passes through the real worker on `ubuntu-22.04` unmodified, on `ubuntu-latest` after relaxing `kernel.apparmor_restrict_unprivileged_userns`, and on both macOS VMs; **not enforced on an unmodified `ubuntu-latest`** (see network diagnosis below), where strict mode refuses scans until the AppArmor profile in `docs/security/apparmor/flare-unshare` is installed (verified in CI run `46254151583`). macOS write restriction: passes through the real worker on both macOS VMs. |
| Timeout and resource-limit tests pass | Met | `tests/test_sandbox.py`, `tests/test_reliability.py` |
| Temporary source cleanup tested on success and failure paths | Met | `tests/test_reliability.py` (success, compile failure, timeout, worker failure, engine exception) |
| A known source string absent from persisted records, logs, errors and monitoring payloads | Met for records, logs and errors. Monitoring: no monitoring payloads exist, so vacuous. | Canary tests; `scripts/phase4_smoke` `source_not_stored` on a live server, on Linux and both macOS VMs |
| Failure modes return a clear failure or labelled partial result | Met | `test_worker_failures_are_labelled`, timeout and compile tests |
| No error path silently produces a normal-looking success | Met. The gap found earlier (a host without a control silently ran scans) is closed: status is surfaced and strict mode refuses scans when a required control is missing (D-16; `tests/test_strict_mode.py`, `tests/test_sandbox_status_api.py`; verified in CI) | Failed and incomplete results have no findings and no overall level |
| Remaining risks documented and explicitly accepted or fixed | **Met** | All 11 risks assessed individually in `docs/security/RISK_ACCEPTANCE.md`. R-01 and R-06 fixed and verified in CI; R-11 audited clean. Owner accepted all 11 in writing on 2026-11-29 17:23 IST, with conditions kept true by tests (`tests/test_acceptance_conditions.py`). Scope: local, trusted machine only. The personal signature line is blank for the owner. |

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
| Report generation works or is identified as out of scope | Met | Markdown and JSON from the stored result (Phase 4). PDF was added in Phase 5 (FR-07, see Phase 5 below) |
| API and integration tests pass from a clean environment | Met | Fresh GitHub runners install from scratch and pass: Linux, macOS arm64, macOS x86-64 (run `46250959862`); `scripts/phase4_smoke` runs the whole workflow against a live server with the real compiler and Slither on all three |
| No sample findings returned by the production scan path | Met | `test_no_sample_or_placeholder_findings_in_production_code` |
| Backend acceptance evidence recorded | Met | This report |

## Changes since the first report
- **Strict sandbox mode (D-16).** Scans are refused with 503 `SANDBOX_UNAVAILABLE` (CLI exit 3) when a required control is not enforced; `FLARE_SANDBOX_MODE=permissive` is an explicit, disclosed override. Required and optional controls are defined per platform. 16 tests (`tests/test_strict_mode.py`), including real-host tests that took the refusal branch on the unmodified Ubuntu 26.04 runner.
- **Sandbox status surfaced (R-01):** `/health`, `POST /scan`, `GET /results/{id}`. Live host status, not stored (documented in `docs/api/CONTRACT.md`).
- **R-06 fix:** `docs/security/apparmor/flare-unshare`, verified in CI; regression test `tests/test_apparmor_profile.py`.
- **R-11:** `pip-audit` step in CI; first run flagged build tooling (`setuptools` 79.0.1), which nothing in FLARE requires at runtime; tooling updated; audit clean.
- **Defect found earlier by macOS CI and fixed:** `isolate_network=False` was ignored on macOS (run `46250560332`).
- **README amended (SD-01)**, additive markers; DECISIONS D-15, D-16, D-17; KNOWN_LIMITATIONS, RUNNING.md, CONTRACT.md synchronised.
- **Interpretation recorded (D-17):** the four fund-access classifications stay research judgments under written assumptions (`docs/CLASSIFICATIONS.md`, owner-approved) and are not computed per finding. No README exit criterion requires computing them. If the owner wants a per-rule assumed classification in results, that is a new feature needing an approved mapping.

## CI runs
| Run | Commit | Result | What it showed |
|---|---|---|---|
| `46246533202` | `d8069e6` | success, 215 passed, 2 skipped | Phase 1 CI criterion met |
| `46250228831` | `62e4091` | success | Network-isolation diagnosis; macOS VM probes |
| `46250560332` | `57e2cd1` | **failure** | macOS control assertion exposed the `isolate_network` defect |
| `46250959862` | `4ce7b9c` | success | Defect fixed; 232 passed, 2 skipped on all three platforms |
| `46252758998` | `ec83896` | success | Sandbox status surfaced; 236 passed |
| `46254008779` | `39e8daa` | **failure** | Diagnosis job lacked compilers (CI setup); audit flagged runner `setuptools` |
| `46254151583` | `325fcdd` | success | Strict mode, AppArmor profile verified, audit clean; 252 passed, 2 skipped on Linux and both macOS VMs |

Later commits change only documentation and add `tests/test_apparmor_profile.py`; the final commit has its own run, listed in the final report.

## Phase 5: Frontend

| Exit criterion | Evidence |
|---|---|
| Interface uses real API responses for real scan flows | `frontend/e2e/scan.spec.ts` runs a real server with real solc and Slither (CI job `e2e`) |
| Loading, empty, validation, rate-limit, timeout, partial-result and server-error states tested | `frontend/tests/pages.test.tsx` (429, 503, 413, 422, 500, network failure, COMPILE_FAILED, ANALYZER_FAILED, UNSUPPORTED_COMPILER, TIMEOUT, none found, loading) |
| Source and analyzer output rendered safely as text | XSS rendering test; static test forbidding raw HTML APIs; CSP `script-src 'self'` on every response |
| No illustrative benchmark numbers | `/benchmark` serves generated `metrics.json` verbatim; e2e compares the page with the file; static test forbids hard-coded metrics |
| UI tests and production build pass | CI jobs `frontend` (audit, Vitest, type check, build) and `e2e` (Playwright, axe WCAG 2.1 AA, keyboard, phone width) |

## Phase 6: Verification and release

| Exit criterion | Evidence |
|---|---|
| Critical and high defects fixed or documented | Gate reviews `docs/reviews/phase-5-frontend-gate.md`, `docs/reviews/phase-6-release-gate.md`; open items in KNOWN_LIMITATIONS.md |
| Release tests pass from a clean setup | CI job `release-check` (fresh ubuntu-22.04 runner following RUNNING.md: install, compilers, UI build, live workflow, UI/benchmark/rules served, performance baseline) |
| Research results reproduce from the repository | `tests/test_release_reproducibility.py` |
| Privacy statements match tested behaviour | `frontend/e2e/privacy.spec.ts`, `tests/test_privacy_logging.py`, `test_source_never_reaches_database_logs_or_responses` |
| Distributable artifact matches the approved architecture | Local-first single process (D-01, D-19), verified by `release-check` |
| Known limitations visible to users | About page, result "Not checked" list, KNOWN_LIMITATIONS.md |
| Academic deliverables have traceable evidence | `docs/TRACEABILITY.md` |
| Performance and load | `docs/release/PERFORMANCE.md`, `tests/test_release_load.py` |
| User acceptance testing | Script `docs/UAT.md`, automated against a real server. **The owner's own acceptance is not recorded**; it is an owner action |

## Skipped tests and why
- Linux: `test_macos_profile_blocks_writes_outside_work_directory`, `test_macos_worker_cannot_write_outside_its_work_directory_but_can_inside`: `sandbox-exec` exists only on macOS.
- macOS: `test_memory_exhaustion_is_a_failure_not_a_result`, `test_memory_limit_stops_large_allocation`: the memory limit is not enforced on macOS (probe false). Not counted as passes.

## Remaining release blockers
None for the approved scope (local, trusted-machine use). **Not approved:** shared, untrusted-source or public deployment (blocked by R-02, R-03, R-07: sandbox is not a security boundary, no macOS memory limit, no rate limiting). Remaining owner actions: the personal signature in `docs/security/RISK_ACCEPTANCE.md` section 6, the user acceptance record in `docs/UAT.md`, and the research items in `docs/project-closure/OWNER_ACTION_REGISTER.md`. PRs #1–#3 were merged on 2026-11-30 under the owner's written authorisation.

## Deferred requirements
- Numeric risk score (SD-01), to the first subsequent release.
- FR-10 fetch by contract address: builder ruling D-18, awaiting owner confirmation.

## Test ledger (changes to existing tests, all deliberate)
- `tests/test_api.py`: the Phase 1 expectation of `501 ANALYSIS_NOT_CONNECTED` was removed; Phase 4 replaces that behaviour.
- `tests/test_privacy_logging.py`, `tests/test_api_filename.py`: use a temporary database; the unexpected-error test patches `flare.service.validate_text`, because validation moved into the service. Assertions unchanged.
- `tests/test_models.py`: expected analyzer dict gained `exit_code`, `duration_ms`, `command`.
- `tests/test_rules.py`: `test_every_category_has_a_rule` re-enabled.
- `tests/test_reliability.py`: memory test changed from 64 MB to 16 MB, because 64 MB does not stop Python 3.11 (measured). The assertion is unchanged.
- `tests/test_sandbox.py`: process liveness checks treat zombie processes as dead; status keys include `write_restriction`.
- `tests/test_sandbox.py`: network test now runs on macOS as well as Linux (skips only where the probe says not enforced); added a macOS behavioural write test, `explain` test and a command-selection test. `tests/test_overall_level.py` pins the existing severity rule and was passing when written (characterization). `tests/test_compiler_policy.py`: added an execute-and-compile test per pinned compiler.
- `tests/test_strict_mode.py`, `tests/test_sandbox_status_api.py`, `tests/test_apparmor_profile.py`, `tests/test_acceptance_conditions.py` (the last two pass on creation: they pin conditions that already held): new. `tests/test_api_scan.py`: the pinned OpenAPI set gained `503` on `POST /scan`; the JSON report is compared with the result minus the live `sandbox` field.
