# FLARE security risk register and risk-acceptance report (Phases 1-4)

**Status: PENDING OWNER DECISION. No risk is accepted on the owner's behalf. Section 6 is blank and unsigned.**
Code verified at commit `325fcdd` (CI run `46254151583`). Scope: local-first CLI and API bound to 127.0.0.1 (D-01). Public or multi-user deployment is not approved and is out of scope.

Status vocabulary used below: **Implemented** (code exists), **Tested** (a test that can fail), **Verified in CI** (passed on GitHub-hosted runners), **Accepted limitation** (owner has accepted), **Deferred**, **Outstanding approval** (needs the owner).

## 1. What FLARE does with untrusted input

A user submits Solidity source. FLARE validates it, writes it to a private temporary directory, runs the pinned Solidity compiler and Slither in a restricted worker process, stores only findings and metadata (never the source), and deletes the temporary directory. The source is untrusted: it may try to exploit the compiler, Slither or Python, or exhaust CPU, memory, disk or time.

## 2. Controls: what is enforced, and where (Verified in CI)

"Enforced" means a probe on that host passed and a test that runs the real worker passed. A skipped test is not counted.

| Control | Required in strict mode? | Ubuntu 22.04 | Ubuntu 26.04, unmodified | Ubuntu 26.04 + AppArmor profile (R-06 fix) | macOS 26.7.2 arm64 (VM) | macOS 15.7.9 x86-64 (VM) |
|---|---|---|---|---|---|---|
| Environment allow-list | Linux, macOS | Yes | Yes | Yes | Yes | Yes |
| Process-group kill | Linux, macOS | Yes | Yes | Yes | Yes | Yes |
| CPU limit | Linux, macOS | Yes | Yes | Yes | Yes | Yes |
| File-size limit | Linux, macOS | Yes | Yes | Yes | Yes | Yes |
| Network isolation | Linux, macOS | Yes | **No** (scans refused in strict mode) | Yes | Yes | Yes |
| Memory limit | Linux only (optional on macOS, warning) | Yes | Yes | Yes | **No** (warning) | **No** (warning) |
| Write restriction | macOS only | n/a | n/a | n/a | Yes | Yes |

Evidence: run `46254151583` (commit `325fcdd`): Linux test job, both diagnosis jobs and both macOS jobs green; 252 passed, 2 skipped on Linux and on each macOS VM. The 2 skips on Linux are the two macOS-only tests; the 2 skips on each macOS VM are the two memory-limit tests (the control is not enforced on macOS). Skips are not counted as passes. **Physical-Mac testing was not performed.** The owner accepted GitHub-hosted macOS VM results as verification evidence (directive of 2026-11-29).

Strict mode (default): a scan is refused (503 `SANDBOX_UNAVAILABLE`, CLI exit 3) if a required control is not enforced; nothing is analysed or stored. Verified for real on the unmodified Ubuntu 26.04 runner (the refusal branch of `test_strict_scan_follows_this_hosts_real_controls` ran there). `FLARE_SANDBOX_MODE=permissive` runs the scan and discloses every gap in `/health` and results.

## 3. Risk register

Severity: **Critical** = plausible machine control or data loss, unmitigated; **High** = plausible harm to the machine or to a result users rely on; **Medium** = limited harm or an unlikely precondition; **Low** = minor.
"Blocks release" is judged for the approved scope (local single-user use on a trusted machine). Where a risk would block a wider scope, that is stated.

| ID | Exposure | Severity | Existing mitigation | Residual risk | Consequence of acceptance | Recommendation | Blocks release? |
|---|---|---|---|---|---|---|---|
| **R-01** Silent sandbox downgrade | Any host lacking a control, on every scan | High (was) | **Fixed.** Status in `/health`, scan and result responses; strict mode refuses scans when a required control is missing (D-16). Implemented, tested, verified in CI | Low. Status is live host status, not stored, so a result read on another host shows that host. `permissive` is an explicit, disclosed override. | You accept that retrieved results describe the serving host, and that an operator can choose `permissive` | **Accept** | No |
| **R-02** Worker is not a security boundary (same OS user) | The user's files and credentials if a compiler or Slither exploit succeeds | High if exploited; likelihood low | Scrubbed environment, private temp dir, network isolation (required in strict mode), CPU and file-size limits. Cannot be fixed inside the current architecture | Medium-High for untrusted source | An exploit of solc, Slither or Python could read or write the user's files | **Accept for trusted-machine, own-contracts use only.** For untrusted source run FLARE in a container or VM | No for local trusted use. **Yes** for any untrusted or shared use |
| **R-03** No memory limit on macOS | A crafted file can consume RAM on macOS; machine may slow or hang | Medium | CPU and wall-clock timeout, concurrency cap 2, disclosed as a warning in every result and `/health`. A polling RSS watchdog was assessed and rejected: it cannot guarantee a ceiling (a fast allocation outruns the poll) and would claim more than it delivers | Medium | A macOS user can be denied service by a hostile file | **Accept** for local use, or run on Linux where the limit is enforced | No (local). Yes for shared use |
| **R-04** `sandbox-exec` deprecated by Apple | macOS network and write controls may disappear in an OS update | Medium | Probes detect it; **strict mode now refuses scans** if the control is gone (fail closed) | Low | After an update, scans on macOS are refused until another control exists | **Accept**; recheck each macOS major release | No |
| **R-05** macOS controls verified on GitHub-hosted VMs, not a physical Mac | The owner's own Mac | Medium (verification gap) | Same tests on two macOS VMs (arm64 26.7.2, x86-64 15.7.9) in CI; `docs/MACOS_VERIFICATION.md` for physical verification. The owner accepted VM results as verification evidence | Low | A difference between VM and hardware would go unnoticed until you run the guide | **Accept** (verification already accepted by the owner; residual still needs your sign-off) | No |
| **R-06** Linux network isolation blocked by AppArmor on Ubuntu 24.04+ | Default Ubuntu 24.04+ hosts: no network isolation; global sysctl relaxation widens kernel attack surface | Medium | **Fixed.** Narrow AppArmor profile permitting only `/usr/bin/unshare` (`docs/security/apparmor/flare-unshare`). Verified in CI on Ubuntu 26.04 with the global sysctl left at 1: `unshare -rn true` exit 0 and the real network-isolation test passed. Regression test `tests/test_apparmor_profile.py`. Strict mode refuses scans until it is installed | Low. Operators must install the profile; the profile lets `unshare` create user namespaces for any user | Hosts without the profile cannot scan (strict) | **Accept** | No |
| **R-07** No per-client rate limiting; synchronous scans | One local client can hold both scan slots | Low (local) | Concurrency cap 2, timeouts, 429 `BUSY`, nothing stored | Low locally | Self-inflicted denial of service only | **Accept** for local use | No (local). **Yes** before any shared use |
| **R-08** Detector coverage is limited; a clean result can be wrong | Any user who reads "None found" as safety | High (over-reliance) | Wording is "None found", never "safe"; every result carries the disclaimer and a `not_checked` list. Inherent to a triage tool | High for over-reliance | Users may miss real vulnerabilities FLARE cannot see (P2 token locks, inline-assembly `delegatecall`, anything outside the 33-contract benchmark) | **Accept** and keep the wording everywhere; never describe FLARE as an audit | No, if the disclaimer stays |
| **R-09** Numeric score deferred; coarse levels | Users comparing contracts | Low | **Deferred by owner (SD-01, Option C), README amended.** Only High, Medium or "None found" levels exist | Low | The original FR-05 requirement is not met in this release | **Accept** (already your decision) | No |
| **R-10** Stored metadata identifies a file | Anyone who can read `~/.flare/flare.db` | Low | File name, SHA-256 and size only; source never stored (tested). Directory 0700, file 0600 | Low | Someone with file access can confirm a known contract was scanned | **Accept** | No |
| **R-11** Dependencies not audited for vulnerabilities | Every user of the pinned versions | Medium (before audit) | **Done.** `pip-audit` 2.10.1 on FLARE's installed pinned dependencies: "No known vulnerabilities found" (run `46254151583`, local run 2026-11-29). Now a CI step. Finding: the first CI audit flagged `setuptools` 79.0.1 (PYSEC-2026-3447, GHSA-xmj3-9gf7-h52w). Nothing in FLARE requires setuptools at runtime; it is the runner's build tooling, updated in the CI step. `pyproject` build backend is `setuptools>=68` (not pinned with `==`, build-time only) | Low-Medium (new advisories appear over time; the audit only checks known ones) | A future advisory is caught by CI, not prevented | **Accept**; keep the audit step | No |

## 4. Not claimed

- FLARE does not claim to contain a compromised compiler or analyzer.
- FLARE does not claim network isolation on a host where its status reports it off; in strict mode it refuses to scan there.
- No memory limit is claimed on macOS.
- A passing CI run on a GitHub-hosted VM is not evidence about a physical Mac. **Physical-Mac testing did not occur.**
- No penetration test, fuzzing campaign or third-party audit of FLARE has been done.
- Results are not safety verdicts.

## 5. Consolidated view

- **Fixed without needing your acceptance:** R-01, R-06 (R-11 audit performed; low residual).
- **Needs your personal acceptance:** R-02, R-03, R-08 carry material residual risk; R-04, R-05, R-07, R-09, R-10, R-11 are low.
- **Release blockers for the approved scope:** none, provided you accept the residuals above. **Blockers for any wider scope (shared, public or untrusted-source use):** R-02, R-03, R-07.

## 6. Owner decision (intentionally blank: not signed on the owner's behalf)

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

Owner: ____________________  Date: ____________________
