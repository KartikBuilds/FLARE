# Decisions log

Each entry: decision, rationale, cost if wrong. Owner decisions are marked.

## D-01 Architecture: local-first (owner decision, approved)
- Decision: run FLARE locally. The API binds to 127.0.0.1. No public scanning, no hosted worker, no source lookup.
- Rationale: ₹0 budget; README §4.1 requires one baseline and not a combination; this keeps the privacy surface smallest.
- Cost if wrong: a hosted demo later needs a new worker, abuse controls and a privacy review (README §11.5).

## D-02 No database in Phase 1
- Decision: Phase 1 has no database. Configuration and API contract only. No results are stored, and no source is stored.
- Rationale: README §8 Phase 1 says "if the approved architecture uses a database". Phase 4 needs result retrieval, so persistence is decided there (proposed: local SQLite from the standard library, storing metadata and findings only, never source).
- Cost if wrong: Phase 4 persistence design changes; no Phase 1 code depends on it.

## D-03 No required configuration in Phase 1
- Decision: every setting has a default. Startup fails for invalid values, not for missing ones.
- Rationale: local-first needs no secrets or service URLs. README §8 asks that the backend "fails clearly when required configuration is missing": nothing is required, so the check is for invalid values.
- Cost if wrong: an optional setting that becomes required later will need a new check.

## D-04 Phase 1 does not run analysis through the API
- Decision: `POST /scan` returns 501 `ANALYSIS_NOT_CONNECTED` for valid input.
- Rationale: CLAUDE.md forbids mock or sample results. Phase 4 connects the real engine.
- Cost if wrong: none for Phase 1. Clients get no result until Phase 4.

## D-05 Logging records only allow-listed fields and never the exception message
- Decision: access logs carry request ID, method, path, status and duration. Unexpected errors log the exception type only.
- Rationale: an exception message can contain input text (README §11.4, Phase 1 exit criterion).
- Cost if wrong: the traceback is not in the logs, so debugging an unexpected error needs a reproduction.

## D-06 Shared source validation
- Decision: `flare.source.validate_text` is the single validator for both the CLI file path and the API. The CLI behaviour is unchanged.
- Rationale: one set of limits and error codes (README §10.3).
- Cost if wrong: a change to the limits changes both entry points, which is intended.

## D-07 Dependencies added in Phase 1 (all free and open source)
- fastapi 0.115.6 (MIT), pydantic 2.14.4 (MIT), uvicorn 0.32.1 (BSD-3), httpx 0.28.1 (BSD-3, tests only). **Update:** fastapi is now pinned at 0.165.0 (see pyproject.toml, the authoritative pin list).
- Rationale: the API layer needs a web framework; these are pinned as CLAUDE.md requires.
- Cost if wrong: a pinned version with a known issue needs an update; pins can be moved with a test run.

## D-08 Test environment for the analyzer
- Decision: analyzer-dependent tests run on x86-64 Linux (CI and the earlier cloud workspace). The arm64 VM cannot run the official solc binaries.
- Rationale: recorded in the earlier build ledger (Task 4 ruling). Verified again this session: the installed solc 0.8.24 is an x86-64 ELF and fails with "Exec format error" here.
- Cost if wrong: the 11 solc-dependent tests cannot be confirmed on this machine. They are not marked as passing.
- **Update (Phase 2):** the arm64 limitation is resolved without a mock. `~/install-solc-emulation.sh` installs qemu-user-static and an amd64 libc sysroot, and wraps each real x86-64 solc binary so it runs emulated. Results are real compiler output, slower than native. Native arm64 solc exists only from 0.8.31, so older pragmas need emulation. CI on x86-64 is still unverified until the branch is pushed.

## D-09 Unclassified findings
- Decision: Slither output that matches no rule is returned in `unclassified` with detector, tool impact, confidence, lines and the detector's fixed help text. It never affects the overall level.
- Rationale: README Phase 2 requires unknown findings to stay visible; severity must come from a rule with evidence.
- Cost if wrong: users may see noisy informational items; they are separated from classified findings.

## D-10 Benchmark rules
- Decision: unit of analysis is the contract; recall, false-alarm rate and precision are defined in `benchmark/README.md` before the run; vulnerable contracts of other categories flagged for a category count as neither TP nor FP and are listed. The first run (`blind-1`) is the blind result; later runs are labelled not blind.
- Cost if wrong: precision may look better than a definition that counted cross-category flags as false positives; the cross-category list is published alongside.

## D-11 Severity without a score
- Decision: each rule carries a severity (High = permanent unreachability by normal use; Medium = needs a further condition). The overall level is the highest severity among classified findings. No numeric score until the formula is approved.
- Cost if wrong: coarse; cannot rank within a level.

## D-12 Persistence (approved)
- Decision: SQLite for scan metadata and findings only; Solidity source is never stored.

## D-13 Worker isolation level
- Decision: a restricted subprocess (allow-listed environment, own process group, rlimits, empty network namespace where available) rather than a container or VM.
- Rationale: local-first, ₹0, no extra runtime; each control is tested and `sandbox.status()` reports what is active.
- Cost if wrong: not a boundary against code-execution bugs in the compiler or analyzer. A container is the upgrade path.

## D-14 Concurrency over rate limiting
- Decision: cap concurrent scans (default 2, configurable) and reject extras with `BUSY`; no per-client rate limit.
- Cost if wrong: a single local user could still submit scans back to back; a public deployment would need real rate limiting (README §11.5).

## D-15 Risk scoring: numeric score deferred (owner decision, Option C)
- Decision: the numeric risk score (README §9.5, FR-05, Phase 2 criterion) is deferred to the first subsequent release. README amended with inline markers and a §9.5 paragraph. See docs/SPEC_DECISION_SD-01_RISK_SCORING.md section 7.
- Not done: no formula, weights or thresholds were invented; the original requirement is not implemented and not claimed as met.
- Current behaviour (unchanged): overall level = highest classified severity; no numeric score; failed/incomplete scans have no level.
- Rationale: README §9.5 leaves formula, weights, aggregation, thresholds and Critical treatment pending formal approval; the repository has no calibration evidence that could justify values, so none are invented.
- Cost if wrong: none to code; the Phase 2 scoring criterion remains open until the owner decides.

## D-16 Sandbox status surfaced; strict mode fails closed (owner decision)
- Decision: `GET /health`, `POST /scan` and `GET /results/{id}` carry the live sandbox status (`sandbox.controls`, `unavailable`, `warnings`, `mode`, `scan_permitted`). The status is computed from host probes and is not stored, so a retrieved result describes the host serving the request.
- Strict mode (default, `FLARE_SANDBOX_MODE=strict`): a scan is refused with 503 `SANDBOX_UNAVAILABLE` (CLI exit 3) when a required control is not enforced. Nothing is analysed or stored. `permissive` runs the scan and discloses every missing control.
- Required controls: Linux = environment allow-list, process-group kill, CPU limit, file-size limit, network isolation, memory limit. macOS = the same without memory limit, plus write restriction. Optional controls that are missing produce disclosed warnings.
- Rationale: R-01 (silent downgrade). Rationale for macOS memory being optional: no host-enforced address-space limit exists on macOS (probe false on both macOS VMs).
- Cost if wrong: hosts without isolation (default Ubuntu 24.04+) refuse scans until the AppArmor profile in `docs/security/apparmor/flare-unshare` is installed or the owner sets `permissive`.

## D-17 Fund-access classifications stay research judgments (interpretation)
- Decision: FLARE reports rule category and severity. The four fund-access classifications are applied by research judgment under written assumptions (`docs/CLASSIFICATIONS.md`, owner-approved) and are not computed per finding. No README exit criterion requires per-finding computation (FR-04 requires mapping to the five categories).
- Cost if wrong: if the owner wants a per-rule assumed classification in results, that is a new feature needing an approved rule-to-classification mapping with stated assumptions.

## D-18 FR-10 (fetch source by contract address) is outside release 1.0.0 (builder ruling, confirmed by the owner 2026-11-30)
- Decision: not implemented. FR-10 applies "if retained in the approved scope". Fetching verified source needs outbound requests to a third-party explorer and an API key, which the approved local-first architecture (D-01) and the no-network analysis posture exclude, and which would add a paid or rate-limited dependency against the ₹0 constraint.
- Users paste or upload the source instead. Shown in KNOWN_LIMITATIONS.md and on the About page.
- Cost if wrong: a later feature (an opt-in fetch that runs outside the sandbox and only passes text to the existing scan path).
- Owner confirmation: given in writing in the project conversation on 2026-11-30 ("Confirm D-18 and keep FR-10 excluded from version 1.0.0"). FR-10 is deferred, not dropped; see docs/project-closure/FR10_DECISION.md.

## D-19 Web interface: static app served by the API on the same origin (builder ruling)
- Decision: Vite + React + TypeScript, built into `flare/web/dist/` and served by FastAPI under `/ui/`. One local process, no CORS, no second server, no cloud. The prototype's Next.js/Tailwind stack (README §6, not approved) was not used: a static build needs no Node at run time.
- Security: every response carries a CSP (`script-src 'self'`, no inline script, `frame-ancestors 'none'`), `nosniff`, `no-referrer` and `X-Frame-Options: DENY`; `/docs` is exempt from the CSP only. The interface renders all tool output as text and keeps nothing in browser storage (static tests enforce both).
- New read-only endpoints: `GET /recommendations` (the rule catalogue, FR-06/FR-09), `GET /benchmark` (generated `metrics.json` files served verbatim, FR-08) and `format=pdf` (FR-07, built from the stored record).
- Cost if wrong: a hosted deployment would need authentication, rate limiting and a separate static host; none of the UI code depends on same-origin beyond relative URLs.
