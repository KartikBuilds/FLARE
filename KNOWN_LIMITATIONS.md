# Known limitations (as of the phase-2-4-closure review)

## Sandbox and platform controls (verified by probe on each host)
Every control below is reported by `python -m flare.sandbox` (and `--explain` for the raw evidence) only when a probe on that host confirms it. **The status is shown in `GET /health`, `POST /scan` and `GET /results/{id}` (`sandbox.controls`, `sandbox.unavailable`).** It describes the host serving the request, not a snapshot stored with the scan (RISK_ACCEPTANCE.md R-01). A host without a control still runs scans without it: the API now says so, but does not refuse.
- **Network isolation (Linux).** The worker runs in an empty network namespace (`unshare -rn`). Diagnosed on GitHub-hosted runners (CI run `46250228831`): on `ubuntu-22.04` it works unmodified. On `ubuntu-latest` (Ubuntu 26.04, kernel 7.0) it fails with `unshare: write failed /proc/self/uid_map: Operation not permitted`, the kernel log shows `apparmor="DENIED" ... profile="unprivileged_userns" capname="sys_admin"`, and `kernel.apparmor_restrict_unprivileged_userns=1`. Setting that sysctl to 0 makes `unshare -rn` succeed, FLARE's probe report `network_isolation: true`, and `test_network_is_unreachable_from_the_worker` pass. **Cause: runner (OS) configuration, not FLARE's implementation.** Ubuntu 24.04 and later restrict unprivileged user namespaces by default, so FLARE will not isolate the network on a default install of those releases unless the restriction is relaxed or an AppArmor profile permits `unshare`. CI's test job relaxes the setting on its throwaway runner and records the unmodified state first.
- **Network isolation (macOS).** A `sandbox-exec` profile denies `network*`. Confirmed on GitHub-hosted macOS virtual machines (macOS 26.7.2 arm64 and 15.7.9 x86-64): probe true and `test_network_is_unreachable_from_the_worker` run through the real worker. **Not run on physical hardware.** `sandbox-exec` is deprecated by Apple and may be removed in a future macOS release.
- **Write restriction (macOS only).** Writes outside the private work directory are denied by the same profile; behavioural test passed on both macOS VMs. Same hardware caveat.
- **Memory limit.** Linux only (a 64 MB address-space limit stops a 300 MB allocation; probe true on the Linux runners). **Not enforced on macOS** (probe false on both VMs; the POSIX address-space limit is not honoured). A scan on macOS has no memory ceiling.
- **Not a security boundary.** The worker is a restricted process running as the same user. A bug in the compiler or Slither runs with the user's file access. A container or VM is the upgrade path.

## Compilers
- Scans **do not download compilers** by default. The pinned set (0.4.26, 0.5.17, 0.6.12, 0.7.6, 0.8.24, 0.8.39) is installed with `python -m flare.compiler install`. A contract that needs another version fails with `UNSUPPORTED_COMPILER`.
- Setting `FLARE_ALLOW_COMPILER_DOWNLOAD=1` restores on-demand downloads. Downloads then happen inside the API process, not the worker.
- All six pinned compilers were executed and compiled a trivial contract on macOS arm64 and x86-64 (`test_every_pinned_compiler_runs_and_compiles_on_this_host`, CI run `46250560332`). On Linux arm64, the official solc binaries before 0.8.31 are x86-64 only; tests there run them under qemu emulation (D-08).

## Analysis coverage
- **No numeric risk score.** Deferred on the owner's instruction. Results carry the highest classified severity only. The README's Phase 2 risk-scoring criterion is **formally pending an approved specification change** (docs/SPEC_DECISION_SD-01_RISK_SCORING.md).
- **Levels are High, Medium or None found.** No rule emits Low or Critical, although the README's vocabulary has them.
- **Pattern P2 has no detector.** Only ETH is considered. Token-only locks are not checked.
- **Inline-assembly `delegatecall` was not tested** and may be missed.
- **The benchmark is small and synthetic** (3 vulnerable contracts per category). It shows the detectors match their written patterns, not real-world recall or precision.
- **Other analyzers** (Aderyn, Mythril, Securify) were not evaluated.

## Service behaviour
- **Scans are synchronous.** A request waits for the analysis, up to the timeout. There is no queue or progress endpoint.
- **No per-client rate limiting.** Concurrent scans are capped (default 2); extra requests get `BUSY` (429).
- **Stored metadata** includes the file name and SHA-256 and size of the source. These identify a file without containing it.
- **No PDF reports.** Markdown and JSON only.
- **Logs are plain text** with request fields attached as extras.
- **Request bodies are read in full** before the field-level size check; a request with no Content-Length can be read up to the server's own limit.
- **No API versioning** beyond the version string in `/health`.
