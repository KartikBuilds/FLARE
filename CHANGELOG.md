# Changelog

## 1.0.0 (2026-11-30)

- Release closure: official palette; R-12 loopback-only Host check; `NO_CONTRACT`; file-name and
  carriage-return fixes from the different-model review of PR #1; research deliverables and project
  closure package (`docs/project-closure/`).

- **Upgrade note:** the pinned compilers are now always looked up inside the virtual environment FLARE
  runs from. If you installed them before without activating the venv, run `python -m flare.compiler install` again.
- Phase 6: end-to-end, privacy, load and reproducibility tests; clean-setup release check in CI;
  performance baseline; UAT script; requirement traceability; release notes. Version 1.0.0.
- Phase 5: web interface at `/ui/`; `GET /recommendations`, `GET /benchmark`, PDF reports; security
  headers (CSP and others) on every response; frontend and end-to-end CI jobs.
- Phases 1–4: backend, analysis engine, sandbox and strict mode, persistence and the HTTP API
  (see `PHASE_COMPLETION_REPORT.md`).
