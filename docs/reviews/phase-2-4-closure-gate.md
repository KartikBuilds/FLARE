# QA & Security Validation gate: `phase-2-4-closure` (Phases 1-4)

Reviewer: qa-security-validation (Opus)

- Branch: `phase-2-4-closure`, HEAD `0afa144`. `main` = `9ae9bc8`. Range reviewed: `9ae9bc8..0afa144` (43 commits, 201 files).
- Date: 2026-11-29. Read-only review. This file is the only file written. No code, test, config or doc was edited; nothing was committed, pushed or merged.

## Builder vs reviewer models (disclosure)

- Reviewer: Opus. Fable, the planned reviewer for Phase 2 (docs/process/departments.md), was unavailable: it needs paid credits and the project budget is zero.
- Builders, taken from the `Co-Authored-By` trailers in the range:
  - Phase 2-4 closure work: Sonnet (most commits) and **Haiku in five commits**: `66e7285` (Phase 1 backend foundation), `498a533` (compiler policy, host-probed sandbox controls, OpenAPI contract), `d8069e6`, `8e3c5f1`, `ec83896`. The briefing I was given said Haiku built one commit (`ec83896`). The trailers show five. I am recording the correction here. It does not change model independence, because none of these commits is Opus-built.
  - Opus-built commits in the range: the Phase 0-1 engine core (`b71ea5c`..`c36b291`), which already has its own independent Fable gate (`docs/reviews/phase-0-1-engine-core-gate.md`, Verdict PASS), and `e45afa5` (research R1, documentation only). I did not re-judge the research content (see "Declined to judge").
  - The merge commit `67e4ba5` has no trailer.
- So the reviewer model (Opus) differs from the builder of all Phase 1-4 code under review. The only same-model code in the range is the Phase 0-1 core, which was gated by Fable.

## Environment

- Linux container, x86-64, kernel 6.18.44, Ubuntu 24.04.5, running as uid 0. `unshare -rn` works here: `python -m flare.sandbox --explain` reports all six Linux controls enforced and `write_restriction: false` (n/a on Linux).
- Python 3.11.15 venv `/tmp/py311` (editable install). Python 3.13.18 venv `/tmp/ci-venv`. Pinned solc 0.4.26, 0.5.17, 0.6.12, 0.7.6, 0.8.24 and 0.8.39 are installed.
- Probe files are under `/tmp/qa-gate-2-4/`, not in the repository.
- GitHub Actions run `46259535600` (head_sha `0afa1446…`, branch `phase-2-4-closure`, conclusion success). I read its jobs and logs through the unauthenticated API.

## Commands and results

| # | Command | Result |
|---|---|---|
| 1 | `. /tmp/py311/bin/activate && python -m pytest -q -rs` | **257 passed, 2 skipped**, 1 warning, 25.65 s. Skips: `tests/test_sandbox.py:113` and `:118`, "sandbox-exec exists only on macOS". |
| 2 | `. /tmp/ci-venv/bin/activate && python -m pytest -q -rs` (3.13) | **257 passed, 2 skipped** (same two), 28.94 s. |
| 3 | CI run 46259535600, job logs | Linux `test`: 257 passed, 2 skipped (macOS-only). macos-latest and macos-15-intel: 257 passed, 2 skipped each (`test_reliability.py:57` memory limit not enforced, `test_sandbox.py:70` Linux-only). Phase 4 smoke passed on both macOS VMs (8 checks, `"passed": true`). Diagnosis ubuntu-latest: baseline `unshare -rn` fails (uid_map EPERM, sysctl=1). `test_strict_scan_follows_this_hosts_real_controls` PASSED there, so the refusal branch ran. Step 4c with the AppArmor profile: sysctl still 1, `unshare -rn true` exit=0, `test_network_is_unreachable_from_the_worker` PASSED. `merge-gate` skipped (push event). Skips are reported as skips, not passes. |
| 4 | Canary probe through the API (`/tmp/qa-gate-2-4/canary_probe.py`): canaries placed in a comment, a string literal, and a contract/function identifier | Comment and string canaries are **absent** from the POST/GET bodies, md/json reports, captured logs (all records with extras) and the raw SQLite bytes. Compile-failure and validation-error bodies contain no canary. The **identifier canary is present** in POST/GET, both reports and raw SQLite (the `where` field). See I-3. DB file 0600, directory 0700. |
| 5 | CLI canary (`flare scan Cli.sol / CliBad.sol`, text and json) | No canary in stdout or stderr. Exit codes: 1 (findings), 2 (compile failure). |
| 6 | Strict mode with a real missing control (`env PATH=/nonexistent`, so the real `unshare` probe fails; no monkeypatching) | CLI prints `SANDBOX_UNAVAILABLE ... network_isolation`, exit 3. API: `/health` shows `scan_permitted:false`, `network_isolation.enforced:false`. POST /scan returns 503 `SANDBOX_UNAVAILABLE` with the request_id matching the header, 0 rows stored, no canary in the DB. API permissive mode: 200, `/health` and the response carry the warning. **CLI permissive mode: the scan runs and prints a normal result with no disclosure** (I-2). |
| 7 | rlimit cannot be applied (`prlimit --fsize=1MiB:1MiB setpriv --bounding-set -sys_resource …`) | `/health`: `file_size_limit.enforced:true`, `scan_permitted:true`. POST /scan: 500 INTERNAL_ERROR, 0 rows. CLI: Python traceback (`SubprocessError: Exception occurred in preexec_fn`), exit 1 (M-1, M-4). |
| 8 | Memory exhaustion, 700-function valid contract `Big.sol` (`solc 0.8.39` compiles it in 0.3 s) | `flare scan Big.sol --timeout 200` at the default 2048 MB gives `Status: failed`, **`COMPILE_FAILED: The source did not compile.`** after 68 s. The API with `FLARE_MAX_MEMORY_MB=96` and the default timeout gives 200 `failed` `COMPILE_FAILED`. Root cause confirmed: `Slither(...)` raises `MemoryError('')` under a 2 GiB address-space limit (I-1). No level is given, so this is not a false clean. |
| 9 | Timeout, API `FLARE_SCAN_TIMEOUT_S=3` on `Big.sol` | 200 `incomplete`, `TIMEOUT`, findings `[]`, level `null`, analyzer `timed_out`. The stored copy equals the response. No stray `flare.worker` process and no new `/tmp/flare-*` directory. The md report says "No result is available … does not mean the contract is safe". |
| 10 | Input validation (`/tmp/qa-gate-2-4/val.py`, 15 bodies plus bad JSON, a chunked 2 MB body and bad IDs) | Correct codes and envelopes for: surrogate, NUL in source, empty, import, >3000 lines, >500 kB, missing or non-string source, `.txt`, long name, bad JSON, chunked oversize (413), invalid ID (422), unknown ID (404), `/benchmark` and `/recommendations` (404). The `X-Request-ID` header equals the body request_id. **NUL in the file name returns 500 INTERNAL_ERROR** (M-3). |
| 11 | Compiler policy: the whole CLI run inside `unshare -rn` (no network) | Pragma `^0.8.0` completes. `0.8.20` (not installed) gives `UNSUPPORTED_COMPILER`, both by default and with `FLARE_ALLOW_COMPILER_DOWNLOAD=1` (offline fallback). No scan-time download. |
| 12 | DB failure after analysis (exclusive lock held during POST /scan) | 500 INTERNAL_ERROR, generic message, no canary, 0 rows. Behaviour is correct but no test covers it (M-10). |
| 13 | OpenAPI dump vs `docs/api/CONTRACT.md` | Paths and codes match the contract and `EXPECTED_OPENAPI`. `ScanRecord` has every documented field plus `sandbox`. POST /scan also declares a 404 that cannot occur (M-6). |
| 14 | Benchmark: `git log` order, frozen hash, and a re-run of today's engine on all 33 frozen contracts vs saved `blind-1/raw` | Freeze `b9c6551` (08:03) comes before rules `8758419` (08:06) and detectors `1f636a6` (08:10). No detector, rule or mapping commit after the blind run `a062cb1`. **33/33 identical** (status, rule IDs and lines). No dev fixture is byte-identical to a corpus file. `tests/test_benchmark_frozen.py`, `test_benchmark_results.py` and `test_parser.py`: 13 passed. |
| 15 | Detector probes (`/tmp/qa-gate-2-4/det/`, 13 throwaway contracts) | Safe look-alikes (reopenable state, pull payments, changeable payee, delegatecall shell with a rescue path, sweepable receiver) were all quiet, so no false alarms. Vulnerable variants caught: renamed enum state machine (0.8), bool state machine in 0.5 syntax, old 0.4 fallback-only receiver, reordered payout loop, 0.6 immutable-payee stipend, renamed delegatecall shell. Misses: `if (closed) revert();` guard (not detected) and inline-assembly delegatecall (classified FL-MR-001 instead of FL-LD-001). Both are already disclosed in `not_checked`. |
| 16 | `pyproject.toml` | All 7 runtime and 2 dev dependencies use `==`. Build-system `setuptools>=68` does not (M-7, disclosed as deferred). |

## Findings

| ID | Severity | Location | Triggering input / reproduction | Evidence (actual output) |
|---|---|---|---|---|
| I-1 | **Important** | `flare/worker.py:92-103` | Analyzer resource exhaustion is reported as the user's compile error. A valid 700-function contract (`/tmp/qa-gate-2-4/Big.sol`; `solc-0.8.39 --bin` exits 0) run with `flare scan Big.sol --timeout 200` (default 2048 MB), or through the API with `FLARE_MAX_MEMORY_MB=96` | `Status: failed` / `Error: COMPILE_FAILED: The source did not compile. The compiler reported an error.` Under `prlimit --as=2GiB`, `Slither(...)` raises `MemoryError ''`. `except Exception` at line 94 catches it. The text has no compiler header, `_compiler_runs()` (solc --version) succeeds, so the worker emits COMPILE_FAILED. Any other non-compile Slither exception takes the same path. Status stays `failed` with no level (CLAUDE.md rule 3 holds), but README Phase 3 requires failures to be "clear", and this message tells the user their valid source is wrong. `test_memory_exhaustion_is_a_failure_not_a_result` only covers 16 MB, where the interpreter cannot start (ANALYZER_FAILED), so this path is untested. |
| I-2 | **Important** | `flare/cli.py:207-213` | `env PATH=/nonexistent FLARE_SANDBOX_MODE=permissive flare scan Cli.sol` on a host where network isolation is not enforced. The same applies to `--format json`. | Prints a normal `Status: complete / Overall level: High` result with nothing on stdout or stderr about the missing control. The JSON has no `sandbox` key. `docs/RUNNING.md:35` says "every result and /health list what was not enforced", `KNOWN_LIMITATIONS.md:5` says permissive "discloses every missing control", and R-01 is marked **Fixed** and accepted on the basis that "`permissive` is an explicit, disclosed override". On the CLI it is silent, so the R-01 silent-downgrade gap is still open on one of the two entry points. The same CLI path would also omit the macOS memory-limit warning that the R-03 condition relies on ("per-result warning in `sandbox.warnings`"); that part comes from code reading, because I could not test on macOS. No test covers CLI output in permissive mode. |
| I-3 | **Important** | `docs/RUNNING.md:4`, `docs/security/RISK_ACCEPTANCE.md:46` (R-10) | Canary as a contract/function name (`/tmp/qa-gate-2-4/canary_probe.py`) | `LEAK post/get/md/json/sqlite QACanaryIdent7783`. Findings store `where` = contract and function identifiers taken from the submitted source (`['QACanaryIdent7783', 'QACanaryIdent7783.receive', 'QACanaryIdent7783.QACanaryIdent7783fn']`). RUNNING.md says "Results store **only** the file name, SHA-256 and size", and R-10 says "File name, SHA-256 and size only". The owner accepted R-10 on condition that "the metadata and file-identification implications [are] documented". The user-facing privacy statement and the risk the owner accepted both understate what is persisted. README §11.3 asks to "document what is retained". Storing identifiers is a reasonable design and is described in the `flare/store.py` docstring and in CONTRACT.md's field list. The defect is that the privacy statements contradict tested behaviour. Comment and literal canaries are not stored (verified). |
| M-1 | Minor | `flare/sandbox.py:163-168` vs `:12-13`, `docs/api/CONTRACT.md:94`, `KNOWN_LIMITATIONS.md:4`, RISK_ACCEPTANCE §2 | `prlimit --fsize=1MiB:1MiB setpriv --bounding-set -sys_resource …` and then `/health` and POST /scan | `environment_allow_list`, `process_group_kill`, `cpu_limit` and `file_size_limit` are hard-coded true (`os.name == "posix"`) with no probe, although the docs say every enforced flag is probe-confirmed. Reproduced: `/health` shows `file_size_limit.enforced:true, scan_permitted:true` while every scan fails with 500. It fails closed (Popen raises), so no scan runs without the control, but the "probe-confirmed" claim is untrue for 4 of 7 controls. |
| M-2 | Minor | `flare/sandbox.py:240-263` | Code reading only. UNVERIFIED on macOS (no macOS host available). | On macOS, `restricted_command` wraps the worker only if `_worker_sandbox_ok()` passes an extra canary run. If that canary fails while the network and write probes passed, the worker runs **unwrapped**, but `status()` still reports both controls enforced and strict mode permits the scan. This is a narrow fail-open path that has low likelihood (the canary uses the same wrapper the probes already exercised). |
| M-3 | Minor | `flare/api.py:113-117`, `flare/engine.py:240` | POST /scan `{"name":"a\u0000b.sol", ...}` | `500 INTERNAL_ERROR`; log `unhandled error type=ValueError`. Malformed input is not rejected with 422 before analysis. Nothing is stored and nothing leaks. |
| M-4 | Minor | `flare/cli.py:198-216` | `flare scan Cli.sol --timeout nan`; `FLARE_MAX_BYTES=abc flare scan Cli.sol`; experiment 7 | NaN gives a traceback and exit 1. Any uncaught exception exits 1, which is documented as "complete with findings". A config error exits 3, which is documented as "sandbox refused". `--timeout -5` is accepted ("did not finish within -5 s"). The CLI ignores `FLARE_MAX_MEMORY_MB` and `FLARE_SCAN_TIMEOUT_S` (it always uses 2048 MB and its own `--timeout`). None of these produce a false clean. |
| M-5 | Minor | `docs/RUNNING.md:10,16,37` | Following RUNNING.md | Line 10 tells users to `git checkout phase-1-backend-foundation`, which lacks strict mode and everything after it. Line 16 says `flare path/to/Contract.sol`, which fails with `argument command: invalid choice` (exit 2); the command is `flare scan …`. Line 37 says "the API does not report it", which is stale: `/health` now reports sandbox status. |
| M-6 | Minor | `docs/api/CONTRACT.md:65-73`, `flare/api.py:178` | Read against `flare/config.py` and `flare/compiler.py` | The configuration table omits `FLARE_SANDBOX_MODE` (validated at startup) and `FLARE_ALLOW_COMPILER_DOWNLOAD`. The OpenAPI for POST /scan declares 404, which the endpoint cannot return. |
| M-7 | Minor | `pyproject.toml:2` | Read | `requires = ["setuptools>=68"]` is not `==` (CLAUDE.md rule 4). It is disclosed as deferred in PHASE_COMPLETION_REPORT and R-11. There is no lock for transitive dependencies. |
| M-8 | Minor | `.github/workflows/ci.yml:94` | Read, plus the CI log | The R-06 verification step (4c) is `continue-on-error: true`, and `test_r06_ci_still_verifies_the_apparmor_profile` only checks that the string is present. A regression of the AppArmor fix would leave CI green. At HEAD the step really passed (log lines 543-555). |
| M-9 | Minor | `docs/security/apparmor/flare-unshare:10-12`, RISK_ACCEPTANCE R-06 | Reasoning. UNVERIFIED by test (this container has no AppArmor userns restriction). | `profile flare-unshare /usr/bin/unshare flags=(unconfined) { userns, }` lets any local user run `unshare -r <any program>`, which is close in effect to relaxing the global sysctl for local users. The register calls it "narrow" with "Low" residual. The fact that it works "for any user" is disclosed, but its equivalence to a bypass of the hardening is not. |
| M-10 | Minor | `tests/` | `grep` found no DB-failure test | README §11.3 lists "database failure after analysis" among the paths that need tests. My probe (experiment 12) shows correct behaviour, but there is no regression test. |
| M-11 | Minor | `DECISIONS.md:36`, `PHASE_COMPLETION_REPORT.md` | Read | D-07 still says fastapi 0.115.6, but 0.165.0 is pinned. The completion report says the final commit's run is "listed in the final report", but run `46259535600` is not listed, and the counts quoted (252) predate HEAD (257). |
| M-12 | Minor | `tests/test_api_scan.py:157-159` | Read | The "no sample findings" test is a keyword regex over `flare/*.py`, which is weak evidence on its own. The stronger evidence is my 33/33 benchmark reproduction and input-dependent probe results, which show real analyzer output. |

Critical: 0. Important: 3. Minor: 12.

Known detector limitations seen in probes and already disclosed in `not_checked` (not counted as findings): if/revert guards in the state-machine check, and inline-assembly `delegatecall`.

## Per-phase exit-criterion checklist (README §8)

### Phase 1: Backend foundation
| Criterion | Verdict | Basis |
|---|---|---|
| Starts with valid config; fails clearly on invalid | Met | `tests/test_config.py`. `FLARE_SANDBOX_MODE=bogus` gives `CONFIG_INVALID: FLARE_SANDBOX_MODE must be strict or permissive.` (CLI exit code nit, M-4) |
| Schema applies cleanly to a fresh DB | Met | `tests/test_store.py`. Fresh DBs were created in every probe. |
| API shapes documented and validated | Met, with nits | CONTRACT.md vs OpenAPI dump (M-6) |
| Malformed/oversized input rejected before analysis | Met except M-3 | Experiment 10 |
| One documented error format | Met | All error responses probed use the envelope with matching `X-Request-ID` |
| Tests prove source not written to logs | Met | `tests/test_privacy_logging.py`. Canary absent from captured logs (experiment 4) |
| CI runs documented checks | Met | Run 46259535600 green on HEAD |

### Phase 2: Core analysis engine
| Criterion | Verdict | Basis |
|---|---|---|
| Real analyzer output; no sample findings | Met | 33/33 reproduction; results vary with probe inputs |
| Parser tests: normal, empty, malformed, partial | Met | `tests/test_parser.py` (6) |
| Classifications traceable to rule and evidence | Met | Each finding carries `rule_id`, `rule_version`, `evidence` (`flare/rules.py`) |
| Unknown findings visible | Met | `unclassified` list (for example `unused-state` seen in worker output) |
| Risk scoring boundary tests and rationale | **Deferred (SD-01 Option C); not met, and not claimed as met** | The deferral is recorded honestly: inline README markers at FR-05, the §3.1 bullet, §7.3, the Phase 2 scope and exit criterion, §9.5 and §16.4; SD-01 §7; D-15; R-09; KNOWN_LIMITATIONS. No formula was invented (`grep` found no score code). `test_overall_level.py` is labelled as a characterization test, not as a score test. The owner authorisation itself is UNVERIFIED (quoted, but not in the repository). |
| Benchmark tables regenerable from raw | Met | `test_metrics_are_reproducible_from_raw_files`; my re-run matches |
| Accuracy claims limited to dataset | Met | `benchmark/README.md` states the n=3 per category and the Wilson bound 0.44, and lists the cross-category flag |

### Phase 3: Security and reliability
| Criterion | Verdict | Basis |
|---|---|---|
| Isolation demonstrated by tests | Met where probed (Linux here, CI logs for macOS VMs and Ubuntu 22.04/26.04). M-1 and M-2 qualify the "probe-confirmed" wording. |
| Timeout and resource-limit tests pass | Met | Suite, plus experiment 9 |
| Temp cleanup on success and failure | Met | `tests/test_reliability.py`; no leftover `/tmp/flare-*` from my probes (the `/tmp/flare-clean2` directory predates them, 16:20) |
| Known source string absent from records, logs, errors, monitoring | Met for literals and comments. **Identifiers are persisted by design** (I-3). Monitoring: none exists. |
| Failures clear or accurately labelled partial | **Not fully met**: I-1 (resource exhaustion labelled COMPILE_FAILED). Timeouts, worker crashes and unsupported compilers are labelled correctly. |
| No error path gives a normal-looking success | Met. Failed and incomplete scans have no level and no findings, and I found no path that produces a false "None found". The CLI-permissive non-disclosure (I-2) is a disclosure gap, not a false success. |
| Remaining risks documented and accepted or fixed | **Partially met**. All 11 risks are documented and the owner decisions are recorded in RISK_ACCEPTANCE §6. The owner's personal signature line is intentionally blank (owner action, not a code defect). Two acceptances rest on statements that are not accurate: R-01 "disclosed override" (I-2) and R-10 "only name, hash, size" (I-3). The owner's written message is UNVERIFIED (not in the repository). |

### Phase 4: Backend integration
| Criterion | Verdict | Basis |
|---|---|---|
| Real contract via API gives a traceable result | Met | Experiment 4 (FL-MR-001, rule version, evidence) |
| Stored results match the completed scan | Met | GET equals POST minus the live `sandbox` field (experiment 9 and test) |
| Invalid/failed/timed-out/partial documented | Met | CONTRACT.md "Scan outcomes" matches observed behaviour; the I-1 label is the exception |
| Report generation works | Met | md/json are built from the stored record only (`flare/report.py`); PDF is documented as out of scope |
| Tests pass from a clean environment | Met | Fresh CI runners (Linux and two macOS VMs) on HEAD |
| No sample findings in the production path | Met | See Phase 2 |
| Acceptance evidence recorded | Met | PHASE_COMPLETION_REPORT (staleness, M-11) |

## Honesty checks
- Skips are reported as skips everywhere I checked (local runs, CI logs, report text).
- No physical-Mac claim exists. Every mention says GitHub-hosted VMs, and "Physical-Mac testing did not occur".
- No fabricated metrics: the benchmark raw files reproduce exactly from today's engine.
- Overstatements found: I-2, I-3, M-1 (probe-confirmed wording), M-9 ("narrow").

## Declined to judge / UNVERIFIED
- The owner's written approvals (SD-01 on 2026-11-29 16:11 IST; risk decisions at 17:23 IST; CLASSIFICATIONS "owner-approved"). These are quoted in the docs but are not artifacts in the repository. UNVERIFIED.
- macOS behaviour: I relied on the CI logs only. M-2 and the macOS part of I-2 come from code reading.
- AppArmor profile semantics (M-9): this container has no userns restriction to test against.
- Research content (`research/`, `docs/CLASSIFICATIONS.md` incident classifications, Percent Finance root cause). That belongs to the academic-research-docs gate, and the R1 research commit is Opus-built (same model as me).
- finecomb and `gstack cso`/`codex` (departments.md machine checks) were not run. They run on the owner's Mac.
- Whether Slither silently skips unparseable functions while still reporting `complete`. I did not find a reproducer (new `transient` and `layout at` syntax was handled), so this is not shown either way.

## Release quality rating
6.5/10. The engineering is careful: it fails closed in strict mode, has a real analyzer path, the benchmark reproduces exactly, the privacy handling of literals and comments is solid, and skips are reported honestly. It loses points for one mislabelled failure class (I-1), a disclosure property that holds on the API but not on the CLI (I-2), privacy and risk documents that understate what is stored (I-3), and a set of stale or overstated docs. All three Important items are small to fix (an exception split in the worker, a CLI disclosure line, a doc correction plus owner re-acknowledgement of R-10).

Verdict: FAIL
