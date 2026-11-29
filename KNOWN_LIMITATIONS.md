# Known limitations (release 1.0.0)

## Sandbox and platform controls (verified by probe on each host)
Every control below is reported as enforced only when a probe on that host confirms it. Status is shown in `GET /health`, `POST /scan` and `GET /results/{id}` (`sandbox.controls`, `unavailable`, `warnings`, `mode`, `scan_permitted`) and by `python -m flare.sandbox --explain`. **It describes the host serving the request, not a snapshot stored with the scan** (RISK_ACCEPTANCE.md R-01).
- **Strict mode (default).** A scan is refused (503 `SANDBOX_UNAVAILABLE`, CLI exit 3) when a required control is not enforced; nothing is analysed or stored. Required on Linux: environment allow-list, process-group kill, CPU limit, file-size limit, network isolation, memory limit. Required on macOS: the same without memory limit, plus write restriction. `FLARE_SANDBOX_MODE=permissive` runs scans anyway and discloses every missing control. Implemented, tested, verified in CI (run `46254151583`).
- **Network isolation (Linux).** `unshare -rn` (empty network namespace). Works on Ubuntu 22.04. On Ubuntu 24.04+ AppArmor blocks it by default (`kernel.apparmor_restrict_unprivileged_userns=1`; error `uid_map: Operation not permitted`). **Cause: operating-system configuration, not FLARE's implementation** (CI run `46250228831`). Fix without a global sysctl change: install `docs/security/apparmor/flare-unshare`; verified in CI on Ubuntu 26.04 (`unshare -rn true` exit 0, network test passed, sysctl still 1). Until then strict mode refuses scans on such hosts.
- **Network isolation and write restriction (macOS).** A `sandbox-exec` profile. Verified on GitHub-hosted macOS virtual machines (26.7.2 arm64, 15.7.9 x86-64): behavioural tests passed through the real worker. **Not run on physical hardware; the owner accepted VM results as verification evidence.** `sandbox-exec` is deprecated by Apple; if it disappears, probes report the control off and strict mode refuses scans.
- **Memory limit.** Linux only. **Not enforced on macOS** (probe false on both VMs): optional there, disclosed as a warning. A polling watchdog was assessed and rejected because it cannot guarantee a ceiling.
- **Not a security boundary.** The worker is a restricted process running as the same user. A bug in the compiler or Slither runs with the user's file access. A container or VM is the upgrade path (R-02).

## Compilers
- **Compilers live inside the virtual environment** FLARE runs from (`.venv/.solc-select`). Compilers installed earlier under `~/.solc-select` are not used: run `python -m flare.compiler install` once after upgrading.
- Scans **do not download compilers** by default. The pinned set (0.4.26, 0.5.17, 0.6.12, 0.7.6, 0.8.24, 0.8.39) is installed with `python -m flare.compiler install`. A contract that needs another version fails with `UNSUPPORTED_COMPILER`.
- Setting `FLARE_ALLOW_COMPILER_DOWNLOAD=1` restores on-demand downloads. Downloads then happen inside the API process, not the worker.
- All six pinned compilers were executed and compiled a trivial contract on macOS arm64 and x86-64 (`test_every_pinned_compiler_runs_and_compiles_on_this_host`, CI run `46250560332`). On Linux arm64, the official solc binaries before 0.8.31 are x86-64 only; tests there run them under qemu emulation (D-08).

## Analysis coverage
- **No numeric risk score.** Deferred on the owner's instruction. Results carry the highest classified severity only. The README's Phase 2 risk-scoring criterion is **deferred to the first subsequent release** by owner decision SD-01 (Option C); the README is amended. It is not implemented and not claimed as met (docs/SPEC_DECISION_SD-01_RISK_SCORING.md).
- **Fund-access classifications are research labels** (`docs/CLASSIFICATIONS.md`); FLARE does not compute them per finding (D-17).
- **Levels are High, Medium or None found.** No rule emits Low or Critical, although the README's vocabulary has them.
- **Pattern P2 has no detector.** P2 (a mandatory external dependency on every exit path, including its own replacement) is the pattern of the Percent Finance incident, one of the two verified real-world incidents behind the taxonomy. FLARE does not detect it.
- **Only ETH is checked for being locked.** Tokens held by a contract are not checked (the unchecked-transfer rule FL-TL-002 is a different issue).
- **Inline-assembly `delegatecall` was not tested** and may be missed.
- **The benchmark is small and synthetic** (3 vulnerable contracts per category). It shows the detectors match their written patterns, not real-world recall or precision.
- **Other analyzers** (Aderyn, Mythril, Securify) were not evaluated.

## Service behaviour
- **Scans are synchronous.** A request waits for the analysis, up to the timeout. There is no queue or progress endpoint.
- **No per-client rate limiting.** Concurrent scans are capped (default 2); extra requests get `BUSY` (429).
- **Stored metadata** is the file name, SHA-256 and size of the source, plus, for each finding, up to five contract and function identifiers taken from the source (for example `DonationBox.donate`) to locate it. Comments, string literals and statements are never stored (tested: `test_i3_stored_result_keeps_identifiers_but_not_comments_literals_or_statements`). These identify a file, and reveal contract and function names, without containing the source.
- **PDF reports use the PDF core fonts.** Characters outside Latin-1 (for example in a file name) are shown as `?` in the PDF; Markdown and JSON keep them.
- **No scan by contract address (FR-10).** Paste or upload the source. Fetching from a block explorer needs outbound network access, which the local-first design excludes (D-18).
- **Web interface needs a one-time build** with Node 22 (`npm ci && npm run build` in `frontend/`). Without it, `/ui/` answers 404 `UI_NOT_BUILT`.
- **The web interface cannot cancel a running scan.** Leaving the page does not stop it; the result is stored when it finishes.
- **Loopback host names only.** The server refuses requests whose `Host` is not `127.0.0.1`, `localhost` or `[::1]` (R-12), so opening it by machine name or LAN address does not work.
- **No authentication.** Anyone who can reach the port can scan and read stored results. Approved for local use on a trusted machine only (R-02, R-07).
- **Logs are plain text** with request fields attached as extras.
- **Request bodies are read in full** before the field-level size check; a request with no Content-Length can be read up to the server's own limit.
- **No API versioning** beyond the version string in `/health`.
