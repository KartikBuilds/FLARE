# FLARE security risk register and risk-acceptance report (Phases 1-4)

**Status: PENDING OWNER REVIEW. No risk is accepted. Section 6 is intentionally blank and unsigned.**
Prepared 2026-11-29 for branch `phase-2-4-closure`. Scope: local-first CLI and API bound to 127.0.0.1 (DECISIONS D-01). Public or multi-user deployment is out of scope and not approved.

## 1. What FLARE does with untrusted input

A user submits Solidity source. FLARE validates it, writes it to a private temporary directory, runs the pinned Solidity compiler and Slither in a restricted worker process, stores only findings and metadata (never the source), and deletes the temporary directory. The source is untrusted: it may try to exploit the compiler, Slither or Python, or exhaust CPU, memory, disk or time.

## 2. Controls: what is enforced, and where

"Enforced" means a test that runs the real worker passed on that host, and the host's probe confirmed it. A skipped test is not counted.

| Control | Linux, Ubuntu 22.04 (CI) | Linux, Ubuntu 26.04 unmodified (CI) | Linux, 26.04 after relaxing AppArmor userns (CI test job) | macOS 26.7.2 arm64 VM | macOS 15.7.9 x86-64 VM | Physical Mac |
|---|---|---|---|---|---|---|
| Environment allow-list | Yes | Yes | Yes | Yes | Yes | Not tested |
| Process-group kill on timeout | Yes | Yes | Yes | Yes | Yes | Not tested |
| CPU limit | Yes | Yes | Yes | Yes | Yes | Not tested |
| File-size limit | Yes | Yes | Yes | Yes | Yes | Not tested |
| Memory limit | Yes | Yes | Yes | **No** | **No** | Not tested |
| Network isolation | Yes | **No** | Yes | Yes | Yes | Not tested |
| Write restriction | No (not implemented on Linux) | No | No | Yes | Yes | Not tested |

Evidence: CI run `46250228831` (diagnosis job), run `46250959862` (test and macOS jobs, commit `4ce7b9c`), run `46250560332` (failed, one defect, fixed).

From this change onward, the live status is exposed: `GET /health` and every scan or result response carry `sandbox.controls` (each with `enforced` and `reason`) and `sandbox.unavailable`. A control listed as unavailable did not apply to the scan.

## 3. Risk register

Severity scale used here: **Critical** = plausible loss of user data or machine control with no mitigation; **High** = plausible harm to the user's machine or to the correctness of a result the user relies on; **Medium** = limited harm or requires an unlikely condition; **Low** = minor or informational. Exposure is who or what is affected, and when.

### R-01 Silent sandbox downgrade (was: status hidden)
- **Description:** A host that lacks a control runs scans without it. Before this change the API did not say so; only `python -m flare.sandbox` showed it. Example: a default Ubuntu 24.04+ install does not get network isolation.
- **Severity:** High.
- **Exposure:** Any user whose host lacks a control, when scanning untrusted source. Affects every scan on that host.
- **Mitigation now:** Status is exposed in `/health`, `POST /scan` and `GET /results/{id}` (`sandbox.controls`, `sandbox.unavailable`), tested in `tests/test_sandbox_status_api.py`. Each control is `enforced: true` only when its probe passed on that host.
- **Residual risk:** Medium. A client that ignores the `sandbox` field still runs scans without the control. The status describes the host serving the request, not a snapshot taken when the scan ran. Results stored on one host and read on another show the reader's host. Because no status is stored, this is a known limit (schema unchanged).
- **Recommendation:** Accept the surfacing. Separately decide whether to refuse scans when a required control is missing (a strict mode). Not implemented; needs your decision.

### R-02 Worker is not a security boundary
- **Description:** The worker runs as the same OS user as FLARE. A compiler or Slither exploit can read and write the user's files.
- **Severity:** High (if exploited). Likelihood: low, because it needs a bug in solc, Slither or Python.
- **Exposure:** The user's files and credentials on the machine that runs FLARE.
- **Mitigation now:** Scrubbed environment (no secrets inherited, tested), private temporary directory, network isolation where available, CPU and file-size limits.
- **Residual risk:** Medium-High for untrusted input. Acceptable only for the owner's own contracts on a machine they trust.
- **Recommendation:** Accept for local use on trusted machines only. For untrusted source, run FLARE in a container or VM. No change in this phase.

### R-03 No memory limit on macOS
- **Description:** A hostile contract can drive memory use up on macOS. The address-space limit is not honoured there (probe false on both macOS VMs).
- **Severity:** Medium.
- **Exposure:** A macOS user scanning a crafted file; the machine may slow or hang. Wall-clock and CPU limits still apply.
- **Mitigation now:** Timeout and CPU limit; concurrency cap of 2; status reports `memory_limit: false`.
- **Residual risk:** Medium (denial of service on the user's machine).
- **Recommendation:** Accept for local use, or run on Linux (where the limit is enforced).

### R-04 `sandbox-exec` deprecated by Apple
- **Description:** The macOS network and write controls depend on `sandbox-exec`, which Apple has deprecated. It may be removed or changed.
- **Severity:** Medium.
- **Exposure:** macOS users, after an OS update.
- **Mitigation now:** Probes detect absence or change, so the status would report the control as off (R-01 surfacing applies).
- **Residual risk:** Low-Medium. Detection now works; the control itself would be gone.
- **Recommendation:** Accept. Re-check on each macOS major release.

### R-05 macOS controls verified on GitHub-hosted VMs, not on physical hardware
- **Description:** The evidence comes from GitHub-hosted macOS virtual machines. No physical Mac was tested.
- **Severity:** Medium (verification gap, not a known defect).
- **Exposure:** The owner's own Mac.
- **Mitigation now:** Same tests run on two macOS VMs (arm64 26.7.2, x86-64 15.7.9) in CI run `46250959862`, all passing. `docs/MACOS_VERIFICATION.md` gives the owner the procedure.
- **Residual risk:** Low-Medium.
- **Recommendation:** Accept the VM evidence, or run `docs/MACOS_VERIFICATION.md` on your Mac and record the output. Per your instruction, this report does not claim physical-Mac testing.

### R-06 Linux network isolation needs unprivileged user namespaces
- **Description:** `unshare -rn` needs unprivileged user namespaces. Ubuntu 24.04+ (and the GitHub `ubuntu-latest` image) restrict them through AppArmor. Network isolation is therefore off by default there. Relaxing the restriction with `kernel.apparmor_restrict_unprivileged_userns=0` widens the kernel attack surface for every local user.
- **Severity:** Medium.
- **Exposure:** Linux users on Ubuntu 24.04+, and any user who relaxes the sysctl.
- **Mitigation now:** Not relaxed by default. CI relaxes it only on a disposable runner, and records the unmodified state first. R-01 surfacing reports the control as off.
- **Residual risk:** Medium on default Ubuntu 24.04+ installs (no network isolation).
- **Recommendation:** Prefer an AppArmor profile that permits only FLARE's `unshare` over a global sysctl change. Not implemented; needs your decision.

### R-07 No per-client rate limiting; synchronous scans
- **Description:** Scans are synchronous. Concurrent scans are capped at 2 (HTTP 429 `BUSY` beyond that), but there is no per-client limit, so one client can hold both slots.
- **Severity:** Low (local use). Would be High for any shared deployment.
- **Exposure:** Local user (self-inflicted denial of service only).
- **Mitigation now:** Concurrency cap, timeouts, 429 with nothing stored.
- **Residual risk:** Low for local use.
- **Recommendation:** Accept for local use. Required work before any shared or public use (not in scope).

### R-08 Detector coverage is limited: a clean result can be wrong
- **Description:** Pattern P2 has no detector; inline-assembly `delegatecall` is untested; the benchmark is 33 synthetic contracts, so detector recall says little about real contracts. A "None found" result can therefore miss real issues.
- **Severity:** High (a user may rely on a clean result).
- **Exposure:** Any user who reads "None found" as safety.
- **Mitigation now:** Results say "None found", never "safe"; every result carries the disclaimer "FLARE is a triage aid, not an audit. An empty report does not mean the contract is safe." Results include a `not_checked` list.
- **Residual risk:** High for over-reliance. This is inherent to a static-analysis triage tool.
- **Recommendation:** Accept the current wording, and keep it in every output. Do not describe FLARE as an audit.

### R-09 No numeric risk score; coarse levels
- **Description:** The owner deferred the numeric score (SD-01 Option C). Results carry only High, Medium, or "None found". No rule emits Low or Critical. Users cannot rank contracts within a level.
- **Severity:** Low (a scope limitation, not a safety defect).
- **Exposure:** Users comparing contracts.
- **Mitigation now:** Scope change recorded in `docs/SPEC_DECISION_SD-01_RISK_SCORING.md` and DECISIONS D-15. No score is claimed.
- **Residual risk:** Low. The original README requirement remains unmet and is rescheduled.
- **Recommendation:** Accept for the deferral. Note that the Phase 2 criterion stays open until the README is amended.

### R-10 Stored metadata identifies a file
- **Description:** The database keeps file name, SHA-256 and size. These identify a file (for example, someone can confirm they scanned a known contract) but do not contain it.
- **Severity:** Low.
- **Exposure:** Anyone who can read `~/.flare/flare.db`.
- **Mitigation now:** Directory mode 0700, database file mode 0600, source never stored (tested by canary and by the Phase 4 smoke check over a live server).
- **Residual risk:** Low.
- **Recommendation:** Accept.

### R-11 Dependencies not continuously audited for vulnerabilities
- **Description:** Dependencies are pinned with `==`, which makes builds reproducible. Nothing checks them against published vulnerability databases. No audit was run in this review.
- **Severity:** Medium (unknown until audited).
- **Exposure:** Every user of the pinned versions.
- **Mitigation now:** Exact pins; CI reproducibility; the compilers are the pinned set.
- **Residual risk:** Medium until audited.
- **Recommendation:** Add a dependency audit (for example `pip-audit`) in a later phase, and run it once now before sign-off. Not done in this change.

## 4. Not claimed

- FLARE does not claim to contain a compromised compiler or analyzer.
- FLARE does not claim network isolation on a host where its status reports it off.
- No memory limit is claimed on macOS.
- A passing CI run on a GitHub-hosted VM is not evidence about the owner's physical Mac.
- No penetration test, fuzzing campaign or third-party audit of FLARE has been done.
- Results are not safety verdicts.

## 5. Engineering observations (not decisions)

- R-01 is partly mitigated (surfaced) but not closed: refusing to scan is a separate product decision.
- R-02, R-06 and R-11 carry the highest residual risk for untrusted input. R-11 should be checked before sign-off.

## 6. Owner review (intentionally blank: not signed on the owner's behalf)

| Risk | Owner decision: Accept / Fix first / Reject | Owner note |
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
