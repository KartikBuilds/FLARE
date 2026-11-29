# FLARE security risk register and risk-acceptance report (Phases 1-4)

**Status: OWNER DECISIONS RECORDED (written approval, 2026-11-29 17:23 IST), conditional and limited to local, trusted-machine use. The personal signature field in section 6 is intentionally blank for the owner to complete; no signature has been made on the owner's behalf.**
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
| **R-06** Linux network isolation blocked by AppArmor on Ubuntu 24.04+ | Default Ubuntu 24.04+ hosts: no network isolation; global sysctl relaxation widens kernel attack surface | Medium | **Fixed.** Narrow AppArmor profile permitting only `/usr/bin/unshare` (`docs/security/apparmor/flare-unshare`). Verified in CI on Ubuntu 26.04 with the global sysctl left at 1: `unshare -rn true` exit 0 and the real network-isolation test passed. Regression test `tests/test_apparmor_profile.py`. Strict mode refuses scans until it is installed | Low-Medium. Operators must install the profile. The profile lets any local user run `unshare -r <program>`, i.e. create user namespaces through `unshare` (narrower than the global sysctl, which applies to every program, but not limited to FLARE; review M-9) | Hosts without the profile cannot scan (strict) | **Accept** | No |
| **R-07** No per-client rate limiting; synchronous scans | One local client can hold both scan slots | Low (local) | Concurrency cap 2, timeouts, 429 `BUSY`, nothing stored | Low locally | Self-inflicted denial of service only | **Accept** for local use | No (local). **Yes** before any shared use |
| **R-08** Detector coverage is limited; a clean result can be wrong | Any user who reads "None found" as safety | High (over-reliance) | Wording is "None found", never "safe"; every result carries the disclaimer and a `not_checked` list. Inherent to a triage tool | High for over-reliance | Users may miss real vulnerabilities FLARE cannot see (P2 token locks, inline-assembly `delegatecall`, anything outside the 33-contract benchmark) | **Accept** and keep the wording everywhere; never describe FLARE as an audit | No, if the disclaimer stays |
| **R-09** Numeric score deferred; coarse levels | Users comparing contracts | Low | **Deferred by owner (SD-01, Option C), README amended.** Only High, Medium or "None found" levels exist | Low | The original FR-05 requirement is not met in this release | **Accept** (already your decision) | No |
| **R-10** Stored metadata identifies a file | Anyone who can read `~/.flare/flare.db` | Low | File name, SHA-256, size, and per finding up to five contract and function identifiers from the source (`where`). Comments, literals and statements are never stored (tested). **Corrected after the independent review (I-3): the earlier text omitted the identifiers.** Directory 0700, file 0600 | Low | Someone with file access can confirm a known contract was scanned | **Accept** | No |
| **R-11** Dependencies not audited for vulnerabilities | Every user of the pinned versions | Medium (before audit) | **Done.** `pip-audit` 2.10.1 on FLARE's installed pinned dependencies: "No known vulnerabilities found" (run `46254151583`, local run 2026-11-29). Now a CI step. Finding: the first CI audit flagged `setuptools` 79.0.1 (PYSEC-2026-3447, GHSA-xmj3-9gf7-h52w). Nothing in FLARE requires setuptools at runtime; it is the runner's build tooling, updated in the CI step. `pyproject` build backend is `setuptools==84.2.1` (not pinned with `==`, build-time only) | Low-Medium (new advisories appear over time; the audit only checks known ones) | A future advisory is caught by CI, not prevented | **Accept**; keep the audit step | No |
| **R-12** Local web interface reachable from the browser (added at release closure, Phases 5–6) | Results readable by a malicious web page through DNS rebinding; cross-site POSTs | Medium (before fix) | **Fixed.** The server answers only to `127.0.0.1`, `localhost` and `[::1]` (400 `INVALID_HOST` otherwise; `tests/test_host_check.py`). Cross-site POSTs need a JSON content type, which forces a CORS preflight the server never grants. CSP `frame-ancestors 'none'`, `X-Frame-Options: DENY` | Low: another local process on the same machine can still call the API (same as R-02) | Same trust boundary as R-02 | Keep the host check and headers | No (local); a hosted deployment needs authentication |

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

## 6. Owner decisions

Recorded from the owner's written message of 2026-11-29 17:23 IST. **Scope of every acceptance: local use on a trusted machine only. These acceptances do not authorise shared, untrusted-source or public deployment.**

| Risk | Decision | Condition or limit stated by the owner | Residual risk (as accepted) | How the condition is kept true |
|---|---|---|---|---|
| R-01 | **Accept** | none | Low: status is live host status, not stored; `permissive` is an explicit, disclosed override | `tests/test_sandbox_status_api.py`, `tests/test_strict_mode.py` |
| R-02 | **Accept for local use on a trusted machine only** | Not approved for shared, untrusted or public deployment | Medium-High: a compiler or Slither exploit runs as the user | `docs/RUNNING.md` "Approved scope" section; KNOWN_LIMITATIONS |
| R-03 | **Accept for local trusted use** | Document the missing macOS memory limit and recommend Linux where stronger resource isolation is required | Medium: a hostile file can consume RAM on macOS | `docs/RUNNING.md`, KNOWN_LIMITATIONS, per-result warning in `sandbox.warnings` |
| R-04 | **Accept**, provided strict mode continues to fail closed | Strict mode must keep failing closed | Low | `test_r04_strict_mode_is_the_default_and_fails_closed` (`tests/test_acceptance_conditions.py`), `tests/test_strict_mode.py` |
| R-05 | **Accept** GitHub-hosted macOS VM verification as the documented evidence | Do not claim physical-Mac testing | Low: physical-hardware differences would be unnoticed | Physical-Mac testing did not occur; stated in this register, the completion report and KNOWN_LIMITATIONS |
| R-06 | **Accept**, provided the AppArmor fix and regression test remain | Profile and test must remain | Low: operators must install the profile | `tests/test_apparmor_profile.py`, `test_r06_ci_still_verifies_the_apparmor_profile`, CI diagnosis job |
| R-07 | **Accept for local use only** | Shared or public deployment requires rate limiting | Low locally | Listed as a release blocker for any wider scope (section 5) |
| R-08 | **Accept**, provided the limitations and the explicit "not a security audit" disclaimer remain prominent | Disclaimer stays prominent | High for over-reliance (inherent to a triage tool) | `test_r08_disclaimer_states_it_is_not_an_audit`; disclaimer in every result; `docs/RUNNING.md` opening section |
| R-09 | **Accept** the numerical risk-scoring deferral under SD-01 | none | Low: the original FR-05 requirement is not met in this release | SD-01 record, README markers, D-15 |
| R-10 | **Accept** (decision given on the earlier, incomplete description; **owner re-confirmation requested** for the corrected description that includes contract and function identifiers), with the metadata and file-identification implications documented | Implications must be documented | Low: file name, SHA-256, size and contract/function identifiers can identify a known file | `docs/RUNNING.md`, KNOWN_LIMITATIONS "Stored metadata"; DB directory 0700, file 0600 |
| R-11 | **Accept**, provided dependency auditing remains in CI | Audit stays in CI | Low-Medium: audit only catches known advisories | `test_r11_dependency_audit_remains_in_ci`, CI step `Dependency vulnerability audit` |

**Fund-access classifications (owner confirmation, same message):** the four classifications remain research labels from `docs/CLASSIFICATIONS.md` and are not computed per finding. No inferred classification is attached to individual findings without a separately approved mapping and documented assumptions (D-17).

**Wider scope remains unapproved:** R-02, R-03 and R-07 block any shared, untrusted-source or public use. Rate limiting (R-07) is required before shared or public deployment.

### 6.1 Owner authorisation recorded at release closure (2026-11-30)

On 2026-11-30 the owner wrote in the project conversation (approval method: written message in the
Claude conversation that runs this project; not a signed document):

> "I authorise the previously documented risk decisions and their stated conditions as the owner's
> approval of those decisions."

This authorisation covers R-01 to R-11 as written in this register on that date, including the
corrected R-10 description (file name, SHA-256, size and up to five contract or function identifiers
per finding), which was in this register before the authorisation was given. It did not change the
substance of any risk. R-12 was found and fixed after that message; it is a mitigated risk under the
same local-only scope and is listed for the owner's information.

This record is not a personal signature. The repository's governance asks for one, so the line below
is left for the owner to complete in person. Suggested entry: name, date, and "I have read section 3
(R-01 to R-12) and section 6 and accept them for local use on a trusted machine only."

Owner signature (personal; to be completed by the owner): ____________________  Date: ____________________
