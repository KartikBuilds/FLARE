# QA & Security Validation gate: `phase-2-4-closure` (Phases 1-4), round 2

Reviewer: qa-security-validation (Opus)

- Branch: `phase-2-4-closure`, HEAD `d00f347`. `main` = `9ae9bc8`. Range: `9ae9bc8..d00f347`. Remediation under review: `fc417f4..d00f347` (`09d1835`, `c99830d`, `d00f347`; 15 files, +351/-31).
- Date: 2026-11-29. Read-only review. This file is the only file written in the repository. No code, test, config or other doc was edited. Nothing was committed, pushed, merged, and no branch was switched. Probe files are under `/tmp/qa-gate-2-4/r2/` (round-1 probes in `/tmp/qa-gate-2-4/` were re-run from there).

## Model disclosure (read this first)

- **Remediation changes (`09d1835`, `c99830d`, `d00f347`) were built by Opus. I also run on Opus, so model independence between builder and reviewer is NOT satisfied for the remediation.** Fable, the only other model, needs paid credits and the project budget is zero. The owner must judge whether to accept a same-model review of the remediation. To compensate, I did not rely on the builder's remediation log or tests. I re-ran every round-1 probe, wrote new probes against each changed code path (worker error classification, sandbox probes, CLI exit codes and disclosure, name validation, OpenAPI, build pin), and checked the log's claims against the files. One log claim was false (see M-11).
- Phase 1-4 code outside the remediation was built by Sonnet and Haiku (trailers recorded in round 1). For that code the reviewer model (Opus) is independent. The Phase 0-1 core (Opus-built) has its own Fable gate (`docs/reviews/phase-0-1-engine-core-gate.md`).

## Round 1 summary (commit `fc417f4`)

Verdict FAIL: 0 Critical, 3 Important, 12 Minor. The three Important findings were: I-1, analyzer memory exhaustion on a valid contract reported as `COMPILE_FAILED`; I-2, CLI permissive mode ran with no disclosure of missing sandbox controls; I-3, RUNNING.md and R-10 said only the file name, hash and size are stored, but findings store contract and function identifiers. The Minor findings were M-1 to M-12 (listed with their round-2 status below).

## Environment

- Linux container, x86-64, kernel 6.18.44, running as uid 0. `python -m flare.sandbox` reports all six Linux controls true and `write_restriction` false (n/a on Linux). It takes 4.19 s wall time, most of it the new probes. No stray probe child processes and no `/tmp/flare-probe-*` directories were left behind.
- Python 3.11.15 at `/tmp/py311` (editable install). Python 3.13.18 at `/tmp/ci-venv`. Pinned solc 0.4.26, 0.5.17, 0.6.12, 0.7.6, 0.8.24 and 0.8.39 are installed.
- I had no macOS host. For macOS I used the CI logs only.

## Commands and actual results (round 2)

| # | Command / probe | Result |
|---|---|---|
| 1 | `. /tmp/py311/bin/activate && python -m pytest -q -rs` | **273 passed, 2 skipped**, 39.3 s. Skips: `tests/test_sandbox.py:113`, `:118` (sandbox-exec, macOS only). |
| 2 | `/tmp/ci-venv` (3.13) `python -m pytest -q -rs` | **273 passed, 2 skipped** (same two), 40.9 s. |
| 3 | I-1 re-run: `flare scan /tmp/qa-gate-2-4/Big.sol --timeout 200` (default 2048 MB) | After 70 s: `Status: failed` / `Error: ANALYZER_FAILED: The analyzer ran out of memory (a resource limit was reached). This does not mean the source is invalid.` exit 2. Round 1 gave `COMPILE_FAILED`. |
| 4 | I-1 via API, `FLARE_MAX_MEMORY_MB=96` (`r2/api_mem.py`) | `200 failed None {'code': 'ANALYZER_FAILED', 'message': 'The analyzer failed before the compiler reported any error, possibly because a resource limit was reached. This does not mean the source is invalid.'}` |
| 5 | Regression check for the inverse mislabel (real compile errors must stay `COMPILE_FAILED`): 13 broken contracts in `r2/cf/`: syntax errors on 0.4.26/0.6.12/0.7.6/0.8.24, type errors on 0.5.17/0.8.24, undeclared identifier, stack-too-deep, unimplemented non-abstract function, bad NatSpec, and solc's own "Maximum recursion depth" (nested-expression contracts `Deep.sol`, `Deep250.sol`) | All real compile errors: `COMPILE_FAILED` with the right label and line (for example `Syntax error (line 2)`, `Type mismatch (line 2)`). `garbage.sol` and `nopragma.sol`: `NO_PRAGMA`. A nesting depth of 150, which solc accepts, completes with a result. **No real compile error was relabelled ANALYZER_FAILED.** |
| 6 | I-2 re-run: `env PATH=/nonexistent FLARE_SANDBOX_MODE=permissive /tmp/py311/bin/flare scan Cli.sol` (real `unshare` probe fails, no monkeypatching) | exit 1, normal result on stdout. stderr: `WARNING sandbox: network_isolation: required but not enforced on this host; the scan ran anyway because FLARE_SANDBOX_MODE=permissive.` `--format json`: `sandbox.mode=permissive`, `unavailable=['network_isolation','write_restriction']`, same warning in JSON and on stderr. Strict (same env): `SANDBOX_UNAVAILABLE ... network_isolation`, exit 3. No canary in stdout or stderr. |
| 7 | I-3 re-run: `r2/canary_probe.py` (canaries in a comment, a string literal and as identifiers), then a scan of every TEXT column in all three tables | Comment and literal canaries absent from POST/GET/md/json/logs/raw SQLite. The identifier canary is present, **only** in `findings.where_json` (`["QACanaryIdent7783", "QACanaryIdent7783.receive", "QACanaryIdent7783.QACanaryIdent7783fn"]`). This now matches RUNNING.md:4, KNOWN_LIMITATIONS:28, CONTRACT.md Storage and R-10. DB 0600, directory 0700. |
| 8 | M-1 re-run: `prlimit --fsize=1048576:1048576 setpriv --bounding-set -sys_resource python r2/api_rl.py` and the same for `flare scan Cli.sol` | `/health`: `file_size_limit enforced True`, `scan_permitted True`. POST /scan: `500 INTERNAL_ERROR`, log `unhandled error type=SubprocessError`, 0 rows. CLI: `INTERNAL_ERROR: unexpected SubprocessError; the scan did not complete.` exit 2. See M-1 (still open). |
| 9 | M-3: names with control characters, C1/Unicode separators, and a lone surrogate (raw JSON body `"a\ud800.sol"`) | `\x00`, `\n`, `\t`, `\x7f`: 422 `INVALID_FILE_NAME`. `\x85`, ` `, `..sol`, `.sol`, `" .sol"`: 200 complete. **`"a\ud800.sol"`: 500 INTERNAL_ERROR**, log `unhandled error type=UnicodeEncodeError`, 0 rows, no temp directory left (M-3 still open, narrowed). |
| 10 | M-4: `flare scan Cli.sol --timeout=` with `nan`, `-5`, `0`, `inf`, `abc`, `1e400`; `FLARE_MAX_BYTES=abc`; `FLARE_SANDBOX_MODE=bogus`; `--timeout 1e300`; a missing file; a directory | Every bad timeout: argparse usage error, exit 2. Config errors: `CONFIG_INVALID: ...`, exit 2. `1e300`: `INTERNAL_ERROR: unexpected SubprocessError`, exit 2. Missing file or directory: `failed FILE_NOT_FOUND`, exit 2. No traceback and no exit 1 on any error path. |
| 11 | Round-1 validation probe `r2/val.py` (15 bodies, bad JSON, chunked 2 MB, bad IDs) | All codes as in round 1, except that the NUL name is now 422 `INVALID_FILE_NAME`. Chunked oversize gives 413. `X-Request-ID` equals the body request_id. |
| 12 | Strict and permissive API with a real missing control (`env PATH=/nonexistent python r2/api_strict.py`) | Strict: `/health scan_permitted False`; POST 503 `SANDBOX_UNAVAILABLE`, request_id matches the header, 0 rows, no canary in the DB. Permissive: 200, warning in `/health` and the response, 1 row, no canary. The md report does not mention the sandbox; CONTRACT.md documents that reports carry no sandbox snapshot. |
| 13 | Timeout `r2/to.py` (`FLARE_SCAN_TIMEOUT_S=3`, Big.sol) | 200 `incomplete`, `TIMEOUT`, findings `[]`, level `None`, analyzer `timed_out`. The stored copy equals the response. No stray worker and no new temp directory. The md says "No result is available ... does not mean the contract is safe". |
| 14 | DB failure after analysis `r2/dbfail.py` (lock held) | 500 INTERNAL_ERROR, generic message, no canary, 0 rows. A regression test now exists (`test_m10_...`). |
| 15 | OpenAPI dump | `post /scan ['200','413','422','429','500','503']`, with no 404. Other paths unchanged and matching CONTRACT.md. |
| 16 | `pyproject.toml` build-system; `pip download setuptools==84.2.1 --no-deps` | `requires = ["setuptools==84.2.1"]`. The wheel exists on the index (`setuptools-84.2.1-py3-none-any.whl`). The CI install succeeded on all five jobs at HEAD. |
| 17 | Benchmark: `python /tmp/qa-gate-2-4/rebench.py`; `git log 9ae9bc8..HEAD -- benchmark/ flare/detectors* flare/rules.py flare/mapping.py`; `git diff fc417f4..HEAD --stat` on the same paths | **33 compared, 0 diffs.** The last detector/rule commit is still `1f636a6`/`8758419`, both after freeze `b9c6551` and before blind run `a062cb1`. The remediation touched no detector, rule, mapping or benchmark file. |
| 18 | Detector probes `/tmp/qa-gate-2-4/det/*.sol` (15 files) | Identical to round 1. Five safe look-alikes quiet (`None found`). Caught: renamed enum and bool state machines (FL-ST-001), 0.4 fallback receiver (FL-MR-001), reordered payout loop (FL-WF-001), 0.6 immutable-payee stipend (FL-TL-001), renamed delegatecall shell (FL-LD-001). Known disclosed misses: `if (...) revert();` guard (not detected); inline-assembly delegatecall (FL-MR-001 instead of FL-LD-001). |
| 19 | CI (unauthenticated API, runs, jobs and logs) | See "CI evidence". |

## Findings (round 2, open items)

| ID | Severity | Location | Reproduction | Actual output |
|---|---|---|---|---|
| M-1 | Minor (open, narrowed) | `flare/sandbox.py:187-198` vs `flare/engine.py:109` | `prlimit --fsize=1048576:1048576 setpriv --bounding-set -sys_resource python /tmp/qa-gate-2-4/r2/api_rl.py` | `health permitted True fsize enforced True`, then POST `500 INTERNAL_ERROR` (`SubprocessError`), rows 0. The new probes exist, but they test different limit values from the ones scans use: the file-size probe uses `fsize_mb=1` and the CPU probe `cpu_s=1`, while scans use `fsize_mb=FSIZE_MB` and `cpu_s=timeout+5`. Under a lower hard limit the probe passes and every real scan fails. This fails closed (Popen raises, nothing runs unrestricted and nothing is stored), but `/health` still reports a control as enforced that scans cannot apply. Also, the file-size, CPU and memory probes count *any* non-zero exit with no success marker as "enforced". |
| M-3 | Minor (open, narrowed) | `flare/api.py:113-115`, `flare/engine.py:105` | POST /scan with raw body `{"name":"a\ud800.sol","source":...}` | `500 INTERNAL_ERROR`, log `unhandled error type=UnicodeEncodeError`. Control characters are now rejected with 422, but a lone surrogate in the name still reaches `Path(work)/source.name` and fails there. It happens before analysis, nothing is stored and nothing leaks. |
| M-4 | Minor (open, residual) | `flare/cli.py:59,71` | `FLARE_MAX_MEMORY_MB=96 flare scan Big.sol` (code reading: the CLI calls `run_scan(args.path, timeout_s=args.timeout)`, so memory is always `DEFAULT_MEMORY_MB=2048`) | The exit-code collisions are fixed (experiment 10). The CLI still validates but ignores `FLARE_MAX_MEMORY_MB` and `FLARE_SCAN_TIMEOUT_S`, and no doc says so. No false clean results from it. |
| M-5 | Minor (open, residual) | `docs/RUNNING.md:37` | Read | "Run `python -m flare.sandbox --explain` to see what your host enforces; **the API does not report it**." `/health` reports it (RUNNING.md:35 says so two lines earlier). The clone, branch and `flare scan` fixes from round 1 are done. |
| M-11 | Minor (open, partial) | `PHASE_COMPLETION_REPORT.md:17-21,100-106`; `docs/reviews/phase-2-4-closure-remediation.md:22,25` | `git log --oneline -1 -- PHASE_COMPLETION_REPORT.md` gives `0afa144` | D-07 is corrected. The completion report was **not** changed by the remediation: it still quotes 252 passed (now 273), its run list ends at `46254151583`, and it says Phase 3 "All criteria satisfied", with no mention of the round-1 FAIL. The remediation log says "completion report counts updated" and "see the completion report for the exact counts and CI run". Both statements are untrue. |
| N-1 | Minor (new) | `flare/sandbox.py:238-246`, `:323-334` | Code reading only. UNVERIFIED on macOS (no host). | `_worker_sandbox_ok` is `lru_cache(maxsize=1)` keyed by the work path. `status()` now passes a fresh `_probe_dir()` each call, and `restricted_command` passes each scan's own directory, so the cache never hits. On macOS every `status()` call (each `/health`, plus `enforce` and `describe` per scan) re-runs the sandbox-exec canary, and the canary that decides the wrapper runs separately from the one reported. This costs performance and leaves a small window in which the two can disagree. It is not a fail-open path: if the canary fails at scan time the worker runs unwrapped, but the same call path reports false on the next `status()`. |

Critical: 0. Important: 0. Minor open: 6 (M-1, M-3, M-4, M-5, M-11, N-1). Plus 1 Minor accepted as documented (M-12).

Observations, not counted as findings:
- An empty file with only a pragma (`r2/cf/nocontract.sol`) gives `complete` / `None found`, exit 0. There is no contract, so nothing can hold funds. The result is accurate and carries the disclaimer.
- CLI text mode prints the permissive disclosure on stderr only. `flare scan X.sol > out.txt` keeps the result without the warning. JSON mode includes it in the output.
- The probes are cached for the life of the process. A transient probe failure (for example the 2 s process-group kill window on a heavily loaded host) makes strict mode refuse every scan until restart. This fails closed.

## Status of each round-1 finding

| Round-1 ID | Status | Evidence |
|---|---|---|
| I-1 analyzer OOM labelled COMPILE_FAILED | **RESOLVED** | Experiments 3 and 4 give ANALYZER_FAILED with "does not mean the source is invalid". Experiment 5 shows that real compile errors on every pinned major version are still `COMPILE_FAILED`, so there is no inverse regression. `test_i1_...` passed in CI Linux. It is skipped on macOS (memory limit not enforced there), and the skip is reported as a skip. |
| I-2 CLI permissive silent | **RESOLVED** | Experiment 6 used a real missing control, with no monkeypatch. Text: stderr warning. JSON: `sandbox` object plus the stderr warning. |
| I-3 privacy docs understated storage | **RESOLVED** (docs). R-10 owner re-confirmation is an **owner action**, recorded at RISK_ACCEPTANCE.md:79, and is not a defect. | Experiment 7: identifiers only in `findings.where_json`. RUNNING.md:4, KNOWN_LIMITATIONS:28, CONTRACT.md Storage and R-10 (line 46) now say exactly this. |
| M-1 hard-coded controls | **OPEN (narrowed)** | Probes were added, but the round-1 reproduction still gives `enforced:true` and then 500 (see M-1 above). |
| M-2 macOS flags ignore wrapper canary | **RESOLVED** (logic). The failing-canary branch on real macOS is UNVERIFIED. | `status()` now ANDs the flags with `_worker_sandbox_ok`. The logic test passes. On both macOS CI VMs the canary passes (`network_isolation:true`, `write_restriction:true`, and the smoke scan completes). New perf note N-1. |
| M-3 NUL name gave 500 | **OPEN (narrowed)** | NUL and control characters give 422. A lone surrogate still gives 500. |
| M-4 CLI exit codes | **RESOLVED** for exit codes and tracebacks. **OPEN** residual: env limits are ignored by the CLI and this is undocumented. | Experiment 10. |
| M-5 stale RUNNING.md | **OPEN (residual)** | Lines 10 and 16 are fixed. Line 37 is still stale. |
| M-6 config table / OpenAPI 404 | **RESOLVED** | CONTRACT.md:74-75. Experiment 15. |
| M-7 build backend not pinned | **RESOLVED** | `setuptools==84.2.1`. Experiment 16. |
| M-8 AppArmor CI step continue-on-error | **RESOLVED** | `ci.yml:92-101` has no `continue-on-error`. The job has no job-level override. `unshare -rn true` under bash `-e` would fail the step. The test checks the step. At HEAD the step printed `exit=0` and `17 passed`. |
| M-9 AppArmor profile breadth | **RESOLVED** (doc) | R-06 residual is now "Low-Medium ... lets any local user run `unshare -r <program>` ... not limited to FLARE". Semantics untested here (no userns restriction in this container). |
| M-10 no DB-failure test | **RESOLVED** | `test_m10_...` passes. Experiment 14 is consistent with it. |
| M-11 stale D-07 / report counts | **OPEN (partial)** | D-07 fixed. The completion report is unchanged, and the remediation log claims otherwise. |
| M-12 weak "no sample findings" test | **ACCEPTED-AS-DOCUMENTED** | Not changed, recorded in the remediation log. Experiments 17 and 18 give the stronger evidence: 33/33 reproduction and input-dependent results. |

## Per-phase exit-criterion checklist (README §8)

### Phase 1: Backend foundation
| Criterion | Verdict | Basis |
|---|---|---|
| Starts with valid config; fails clearly on invalid | Met | `CONFIG_INVALID` messages. The CLI now exits 2 (experiment 10). |
| Schema applies cleanly to a fresh DB | Met | A fresh DB was created in every probe. `tests/test_store.py`. |
| API shapes documented and validated | Met | OpenAPI matches CONTRACT.md (experiment 15). |
| Malformed/oversized input rejected before analysis | Met except M-3 residual | Experiments 9 and 11 |
| One documented error format | Met | Every error probed uses the envelope, with a matching `X-Request-ID`. |
| Tests prove source not written to logs | Met | `tests/test_privacy_logging.py`. Experiment 7 (captured logs). |
| CI runs documented checks | Met | Run `46266598250` green at HEAD. |

### Phase 2: Core analysis engine
| Criterion | Verdict | Basis |
|---|---|---|
| Real analyzer output; no sample findings | Met | Experiments 17 and 18 |
| Parser tests: normal, empty, malformed, partial | Met | `tests/test_parser.py` |
| Classifications traceable to rule and evidence | Met | `rule_id`, `rule_version` and `evidence` on each finding |
| Unknown findings visible | Met | `unclassified` list |
| Risk scoring boundary tests and rationale | **Deferred (SD-01 Option C): not met, not claimed as met** | The deferral is recorded honestly (README markers, SD-01, D-15, R-09, KNOWN_LIMITATIONS, completion report line 45). No score code was invented. `test_overall_level.py` is labelled as characterization. The owner's authorisation message is not in the repository, so it is UNVERIFIED. |
| Benchmark tables regenerable from raw | Met | Experiment 17 |
| Accuracy claims limited to dataset | Met | `benchmark/README.md` (n=3 per category, Wilson 0.44) |

### Phase 3: Security and reliability
| Criterion | Verdict | Basis |
|---|---|---|
| Isolation demonstrated by tests | Met where enforced (Linux here; CI for both macOS VMs and Ubuntu 22.04/26.04). M-1 qualifies the `/health` accuracy under externally lowered rlimits, and this fails closed. |
| Timeout and resource-limit tests pass | Met | Suite, plus experiments 3 and 13 |
| Temp cleanup on success and failure | Met | No `/tmp/flare-*` or `/tmp/flare-probe-*` left by any r2 probe. The `/tmp/flare-clean2` directory predates round 1. |
| Known source string absent from records, logs, errors, monitoring | Met as documented | Literals and comments are absent. Identifiers are stored in `where` and now documented (I-3). No monitoring exists. |
| Failures clear or accurately labelled partial | **Met** (I-1 resolved) | Experiments 3, 4 and 5 |
| No error path gives a normal-looking success | Met | Every failed or incomplete result probed has no level and no findings. CLI internal errors exit 2. |
| Remaining risks documented and accepted or fixed | Met, with owner actions pending | All 11 risks are documented. The R-01 and R-10 statements are now accurate. **Owner actions (not defects):** the personal signature line in RISK_ACCEPTANCE §6 (line 86) is blank, and R-10 re-confirmation is requested (line 79). The owner's written messages are not in the repository, so they are UNVERIFIED. |

### Phase 4: Backend integration
| Criterion | Verdict | Basis |
|---|---|---|
| Real contract via API gives a traceable result | Met | Experiment 7 (FL-MR-001, rule version, evidence) |
| Stored results match the completed scan | Met | Experiment 13 (`stored equals True`) |
| Invalid/failed/timed-out/partial documented | Met | CONTRACT.md outcomes match experiments 3 to 14 |
| Report generation works | Met | md/json from the stored record |
| Tests pass from a clean environment | Met | Fresh CI runners at HEAD (Linux, two macOS VMs) |
| No sample findings in the production path | Met | See Phase 2 |
| Acceptance evidence recorded | Met, with staleness (M-11) | PHASE_COMPLETION_REPORT quotes older counts and runs |

## CI evidence (GitHub Actions, unauthenticated API)

| Run | Commit | Event | Conclusion | Jobs |
|---|---|---|---|---|
| `46266598250` | `d00f347` (HEAD) | push | **success** | `test` success (log: **273 passed, 2 skipped**, the skips are `test_sandbox.py:113/118` macOS-only; `pip-audit` "No known vulnerabilities found"; `test_i1`, `test_i2[text/json]`, `test_m1`, `test_m2`, `test_m10` PASSED). **`macos (macos-latest)` success: 272 passed, 3 skipped** (`test_reliability.py:57`, `test_review_round_2_4.py:29`, memory limit not enforced; `test_sandbox.py:70`, Linux only); Phase 4 smoke `"passed": true`, sandbox `network_isolation:true, write_restriction:true, memory_limit:false`, the other four controls true. **`macos (macos-15-intel)` success: 272 passed, 3 skipped** (same three); smoke `"passed": true`, same flags. `network-isolation-diagnosis (ubuntu-latest)` success: step 4c, now without continue-on-error, printed `exit=0` and `17 passed`. `network-isolation-diagnosis (ubuntu-22.04)` success. `merge-gate` skipped (push event). |
| `46266602605` | `d00f347` | pull_request | failure | Only `merge-gate` failed (step "Check independent review gate": `gate verdict is FAIL`, which reads the round-1 file). The other five jobs succeeded. |
| `46266435715` / `46266440343` | `c99830d` | push / PR | failure | Both macOS jobs failed `test_i2_...[json]` (`JSONDecodeError: Expecting value`). Cause: the test forced `sys.platform="linux"`, so the CLI tried `unshare` on macOS and hit its INTERNAL_ERROR path (empty stdout). Fixed in `d00f347` by removing the platform override. It was a test defect, not a product defect. |
| `46266404554` / `46266409778` | `09d1835` | push / PR | failure | Same jobs. Superseded. |

Skips are reported as skips in every log I read.

## Honesty checks
- Skips are never counted as passes (local, CI, completion report).
- No physical-Mac claim was found. All macOS evidence is from GitHub-hosted VMs.
- No fabricated metrics: the 33/33 benchmark reproduces from today's engine.
- One false statement was found in the builder's remediation log (M-11: "completion report counts updated").

## Declined to judge / UNVERIFIED
- Same-model review of the remediation (see disclosure). The owner decides whether it is acceptable.
- The owner's written approvals (SD-01; risk decisions 2026-11-29 17:23 IST; CLASSIFICATIONS). They are quoted but are not artifacts in the repository.
- macOS behaviour beyond the CI logs: the failing-canary branch of M-2 and the N-1 cache behaviour come from code reading.
- AppArmor profile semantics (M-9): no userns restriction exists in this container.
- Research content (`research/`, CLASSIFICATIONS incident labels). That belongs to the academic-research-docs gate, and the R1 research commit is Opus-built.
- finecomb, `gstack cso` and `codex` machine checks (owner's Mac) were not run.
- Whether Slither silently skips unparseable constructs while reporting `complete`. No reproducer was found in either round.

## Release quality rating
7.5/10 (round 1: 6.5). All three Important findings are fixed. Each fix was verified with real inputs, not mocks. The worker split did not cause real compile errors to be relabelled. The CLI now discloses the permissive downgrade and has consistent exit codes. The privacy docs match the stored bytes. Points are lost for: probes that check different limit values from the ones scans apply (M-1), an incomplete name validation (M-3), residual stale docs and a false claim in the remediation log (M-5, M-11), and the fact that the remediation was reviewed by the same model that built it.

Verdict: PASS
