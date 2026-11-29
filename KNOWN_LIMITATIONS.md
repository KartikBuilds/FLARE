# Known limitations (as of Phase 4 review)

## Sandbox and platform controls (verified by probe on each host)
Every control below is reported by `flare.sandbox.status()` only when a probe on that host confirms it.
- **Memory limit.** Enforced only on Linux, and only where the probe shows a 64 MB address-space limit stops a 300 MB allocation. Not enforced on macOS (the POSIX address-space limit is not honoured there). **On the GitHub Actions runner the 64 MB scan completed**, so the limit was not confirmed there; the cause is not determined (the runner log does not say), and the probe now reports it instead of assuming it. The memory test skips where the probe fails.
- **Network isolation.** Linux: the worker runs in an empty network namespace (`unshare`), confirmed by the namespace's interface list containing only `lo`. macOS: a `sandbox-exec` profile denies network access; the probe confirms that a connect from inside is denied and outside is not. The macOS profile is used only if a canary run shows Python still starts. **The macOS profile has not been run on macOS hardware** in this project; it is unverified until a Mac run confirms the status flags.
- **Write restriction (macOS only).** Writes outside the private work directory are denied by the same profile. Unverified on macOS hardware, as above.
- **Not a security boundary.** The worker is a restricted process running as the same user. A bug in the compiler or Slither runs with the user's file access. A container or VM is the upgrade path.

## Compilers
- Scans **do not download compilers** by default. The pinned set (0.4.26, 0.5.17, 0.6.12, 0.7.6, 0.8.24, 0.8.39) is installed with `python -m flare.compiler install`. A contract that needs another version fails with `UNSUPPORTED_COMPILER`.
- Setting `FLARE_ALLOW_COMPILER_DOWNLOAD=1` restores on-demand downloads. Downloads then happen inside the API process, not the worker.
- On Linux arm64, the official solc binaries before 0.8.31 are x86-64 only. Tests here run them under qemu emulation (D-08). Native arm64 needs another route.

## Analysis coverage
- **No numeric risk score.** Deferred on the owner's instruction. Results carry the highest classified severity only. The README's Phase 2 risk-scoring criterion is **formally pending an approved specification change**.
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
