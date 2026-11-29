# FLARE security risk-acceptance report (Phases 1-4)

**Status: DRAFT for owner decision. Nothing here is accepted until the owner signs section 6.**
Prepared 2026-11-29 from `KNOWN_LIMITATIONS.md`, CI runs `46250228831` and `46250560332` and later, and the code on branch `phase-2-4-closure`.
Scope: the local-first backend (CLI and API on 127.0.0.1). Public deployment is out of scope and not approved (DECISIONS D-01).

## 1. What FLARE does with untrusted input

A user submits Solidity source. FLARE validates it, writes it to a private temporary directory, runs the Solidity compiler and Slither inside a restricted worker process, stores only the findings and metadata (never the source), and deletes the temporary directory. The source is untrusted: a malicious file may try to exploit the compiler, Slither or Python, or exhaust CPU, memory, disk or time.

## 2. Controls and the evidence for each

| Control | Linux | macOS (GitHub-hosted VMs) | Evidence |
|---|---|---|---|
| Scrubbed environment (allow-list; secrets not inherited) | Verified | Verified | `test_environment_is_an_allow_list`, passes on all hosts |
| Own process group, SIGKILL on timeout, strays reaped | Verified | Verified | `test_timeout_kills_the_whole_process_group`, `test_stray_child_is_reaped_after_normal_exit` |
| CPU-time limit | Verified | Verified | `test_cpu_limit_stops_a_busy_loop` |
| Output file-size limit | Verified | Verified | `test_file_size_limit_stops_large_writes` |
| Memory (address-space) limit | Verified | **Not enforced** | probe + `test_memory_limit_stops_large_allocation`; skipped on macOS because the probe is false |
| Network isolation | **Conditional**: works on `ubuntu-22.04`; blocked by default on Ubuntu 24.04+ (AppArmor) | Verified on VMs; not on physical hardware | `test_network_is_unreachable_from_the_worker`, `network-isolation-diagnosis` job |
| Writes confined to the work directory | Not implemented | Verified on VMs; not on physical hardware | `test_macos_worker_cannot_write_outside_its_work_directory_but_can_inside` |
| Source never stored or logged | Verified | Verified | canary tests; `scripts/phase4_smoke` `source_not_stored` check over a live server |
| Compiler never downloaded during a scan | Verified | Verified | `tests/test_compiler_policy.py` |
| Input size and syntax limits before analysis | Verified | Verified | `tests/test_api.py`, `tests/test_validate_text.py` |
| Concurrency cap (default 2, then HTTP 429) | Verified | Verified | `tests/test_api_scan.py` |

"Verified" means a test that runs the real worker and can fail. A skipped test is not counted as verified.

## 3. Residual risks

| ID | Risk | Likelihood (local use) | Impact | Current mitigation | Residual | Recommended action |
|---|---|---|---|---|---|---|
| R-01 | **A host without a control runs scans without it, and the user is not told.** `flare.sandbox.status()` is not surfaced by the API or in scan results. Example: a default Ubuntu 24.04+ install has no network isolation. | Medium (depends on host OS) | High if combined with a compiler/Slither exploit | `python -m flare.sandbox` shows the truth; docs say so | Silent downgrade | Decide: (a) surface the status in `/health` and each result, and/or (b) add a strict mode that refuses to scan when a required control is missing. Not implemented; needs a decision. |
| R-02 | **Worker is not a security boundary.** Same OS user; a compiler or Slither exploit reads the user's files. | Low (needs a 0-day or unpatched bug in solc, Slither or Python) | High | Scrubbed env, private temp dir, no network where available, rlimits | Moderate | Accept for local single-user use. Run in a container or VM for any untrusted-source workflow. |
| R-03 | **No memory limit on macOS.** A hostile contract can exhaust RAM. | Low-Medium | Medium (denial of service on the owner's machine; timeout still applies) | CPU and wall-clock timeout, concurrency cap | Moderate | Accept locally, or run in a Linux container. |
| R-04 | **`sandbox-exec` is deprecated by Apple.** The macOS network and write controls may disappear in a future release. | Medium over time | Medium | Probes detect absence and report it | Low (loss is detected, but see R-01) | Accept; revisit if macOS removes it. |
| R-05 | **macOS controls verified on GitHub-hosted VMs, not physical hardware.** | Low | Low-Medium | `docs/MACOS_VERIFICATION.md` lets the owner run the same checks on their Mac | Low once run | Owner runs the procedure and records the output. |
| R-06 | **Linux network isolation depends on unprivileged user namespaces.** Where the OS restricts them, isolation is off; relaxing the restriction (`kernel.apparmor_restrict_unprivileged_userns=0`) widens the kernel attack surface for every local user. | Medium | Medium | Not relaxed by default; CI relaxes it only on a disposable runner | Moderate | Prefer an AppArmor profile that permits only FLARE's `unshare`, or run in a container, over a global sysctl change. Not implemented. |
| R-07 | **Synchronous scans, no per-client rate limiting.** One client can occupy both scan slots. | Low locally | Low-Medium | Concurrency cap, 429 BUSY | Low | Accept for local use. Required work before any shared or public use. |
| R-08 | **Detector coverage is limited.** A clean result can be wrong: pattern P2 has no detector, inline-assembly `delegatecall` untested, benchmark is 33 synthetic contracts. | High | High if a user relies on "None found" as safety | Output says "None found", never "safe"; every result carries the disclaimer and a not-checked list | Inherent to the tool | Keep the wording. Do not market as an audit. |
| R-09 | **Only High/Medium levels exist; no numeric score.** Coarse; cannot rank inside a level. | Certain | Low | Documented; SD-01 awaits owner decision | Low | Owner decides SD-01. |
| R-10 | **Stored metadata** (file name, SHA-256, size) in `~/.flare/flare.db` identifies a file without containing it. Directory 0700, file 0600. | Certain | Low | No source stored | Low | Accept. |
| R-11 | **Dependencies**: Slither, solc, crytic-compile, FastAPI and others are pinned (`==`) but not continuously scanned for CVEs. | Medium over time | Medium | Pins; CI reproducibility | Moderate | Add a dependency audit step (for example `pip-audit`) in a later phase. Not run in this review. |

## 4. Not claimed

- FLARE does not claim to contain a compromised compiler or analyzer.
- FLARE does not claim network isolation on a host where its probe reports false.
- No memory limit is claimed on macOS.
- A passing CI run on a GitHub-hosted VM is not evidence about the owner's machine.
- No penetration test, fuzzing campaign or third-party audit of FLARE itself has been done.

## 5. Recommendation (engineering view, owner decides)

Accept R-02 to R-05 and R-07 to R-10 for **local single-user use only**. Do not accept any public or multi-user deployment on the current controls. Treat R-01 as the first item to fix before relying on the sandbox claims in any document: surface the status or fail closed. Treat R-06 and R-11 as follow-up work.

## 6. Owner decision (to be completed by the owner)

| Risk | Accept / Fix first / Reject | Note |
|---|---|---|
| R-01 | | |
| R-02 | | |
| R-03 | | |
| R-04 | | |
| R-05 | | |
| R-06 | | |
| R-07 | | |
| R-08 | | |
| R-09 | | |
| R-10 | | |
| R-11 | | |

Approved by: ____________________  Date: ____________________
