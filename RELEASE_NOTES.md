# FLARE 1.0.0 release notes

FLARE answers one question about a Solidity contract: can funds get permanently stuck in it, and
where? It is a local triage aid, not a security audit.

## Approved use

Local use on a trusted machine (owner risk decisions R-01..R-11, `docs/security/RISK_ACCEPTANCE.md`).
Not approved for shared, untrusted or public deployment: there is no authentication or per-client
rate limiting.

## What is in this release

- **Analysis engine:** real solc (pinned 0.4.26 to 0.8.39) and Slither 0.11.6 with four FLARE
  detectors and two stock detectors, mapped by six versioned rules to five fund-lock categories.
  Overall level is the highest severity found (High, Medium or None found); failed and incomplete
  scans never get a level. No numeric risk score (SD-01).
- **Sandbox:** analysis in a restricted worker (environment allow-list, process-group kill, CPU,
  file-size and memory limits on Linux, network isolation, macOS `sandbox-exec`). Strict mode, the
  default, refuses to scan when a required control is missing.
- **Interfaces:** command line (`flare scan`), local HTTP API (`docs/api/CONTRACT.md`), and a web
  interface at `/ui/` with scan, result, rules, benchmark and privacy pages.
- **Reports:** Markdown, JSON and PDF, all built from the stored result and never containing source.
- **Benchmark:** pre-registered synthetic corpus of 33 contracts; blind run `blind-1` published with
  Wilson intervals and caveats, reproducible from the repository.
- **Privacy:** source is analysed in a temporary folder and never stored, logged or returned.

## Verification

Python suite (pytest), frontend unit tests (Vitest), end-to-end tests against a real server
(Playwright, including WCAG 2.1 AA checks with axe), clean-setup release check, dependency audits
(pip-audit, npm audit) — all in CI (`.github/workflows/ci.yml`). Requirement traceability:
`docs/TRACEABILITY.md`. Performance: `docs/release/PERFORMANCE.md`.

## Upgrading

Run `python -m flare.compiler install` once: compilers are now kept inside the virtual environment
FLARE runs from, whether or not it is activated.

## Known limitations

See `KNOWN_LIMITATIONS.md`. The most important: synthetic benchmark with n=3 per category (results do
not generalise); pattern P2 (the Percent Finance incident) has no detector; only ETH is checked for being locked; single-file contracts only; no fetch by address
(builder ruling D-18, awaiting owner confirmation); macOS has no memory limit; Ubuntu 24.04+ needs the AppArmor profile for network isolation.

## Release status

Phases 1–6 were merged into `main` on 2026-11-30 by the owner-authorised release agent, after green CI
and independent review of each pull request (`docs/project-closure/PR_MERGE_TRACKER.md`). Open owner
items (personal signature, hands-on user acceptance, research authorship, second labeller) are listed in
`docs/project-closure/OWNER_ACTION_REGISTER.md`.

Changes since the Phase 6 gate: the official palette (#000000, #7D39EB, #C6FF33, #FFFFFF); loopback-only
`Host` check against DNS rebinding (R-12); `NO_CONTRACT` for files that declare nothing; stricter file
names (lower-case `.sol`, 255 UTF-8 bytes); a bare carriage return can no longer hide an `import`;
research deliverables (analyser comparison with a measured Mythril run, RO1–RO5 evidence, MRP draft,
second-labeller package).
