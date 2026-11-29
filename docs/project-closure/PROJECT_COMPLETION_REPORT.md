# FLARE project completion report (release 1.0.0)

Date: 2026-11-30. Prepared by the owner-authorised release agent (builder model: Claude Opus).
Every status is backed by a file, test, CI run or the owner's written message; see the linked documents.

## Final decision

**FLARE 1.0.0 is technically ready and merged to `main` (`a8bf458`, CI green) for approved local use on a trusted machine**, under
the owner's written delegation of 2026-11-30 (technical acceptance, merges, D-18 confirmation and
release tag). The `v1.0.0` tag could not be pushed from this session (git proxy 403); the owner
pushes it with the command in `RELEASE_READINESS_REPORT.md`. It is **not** approved or ready for shared, untrusted-source, multi-user or public
deployment (R-02, R-03, R-07, no authentication).

Open owner items do not block this local release under that delegation, and they stay open, not
marked complete: personal signature (A), hands-on UAT (D), research authorship (E), second labeller
(F). See `OWNER_ACTION_REGISTER.md`.

## Status matrix

| Area | Status | Evidence |
|---|---|---|
| Phase 1 Backend foundation | COMPLETE | `PHASE_COMPLETION_REPORT.md`; PR #1 |
| Phase 2 Core analysis engine | COMPLETE WITH ACCEPTED LIMITATIONS (numeric score DEFERRED, SD-01) | PR #1 |
| Phase 3 Security and reliability | COMPLETE WITH ACCEPTED LIMITATIONS (R-01–R-11) | PR #1; `docs/security/RISK_ACCEPTANCE.md` |
| Phase 4 Backend integration | COMPLETE | PR #1 |
| Phase 5 Frontend | COMPLETE | PR #2; gate PASS (Sonnet) |
| Phase 6 Verification and release | COMPLETE WITH ACCEPTED LIMITATIONS | PR #3; QA and research gates PASS (Sonnet) |
| Release closure (palette, R-12, review minors, research deliverables) | COMPLETE (gate round 1 FAIL, round 2 PASS; merged as PR #4, `a8bf458`; main CI 46303190696 green) | PR #4; `docs/reviews/release-closure-gate.md` |
| PR merges #1–#3 | COMPLETE | `PR_MERGE_TRACKER.md` |
| Risk acceptance | Owner authorisation recorded (6.1); personal signature READY FOR OWNER APPROVAL | `RISK_ACCEPTANCE.md` §6 |
| Technical acceptance | COMPLETE | `UAT_COMPLETION_REPORT.md` |
| Owner hands-on UAT | READY FOR OWNER APPROVAL (not recorded) | `docs/UAT.md` |
| FR-10 | DEFERRED (owner confirmed D-18) | `FR10_DECISION.md` |
| Different-model review | COMPLETE for every merged PR (Sonnet); Fable NOT DONE (paid credits) | gate files |
| Research deliverables | see `RESEARCH_COMPLETION_REPORT.md` | — |
| Second labeller | AWAITING INDEPENDENT HUMAN INPUT | `ANNOTATION_PROTOCOL.md` |
| Release tag v1.0.0 | BLOCKED in this session (git proxy 403 on tag push); release commit `a8bf458` verified green; owner pushes the tag | `RELEASE_READINESS_REPORT.md` |

## Verified product facts (release audit, 2026-11-30)

- Five categories exactly: Library Dependencies, Withdrawal Failures, Missing Recovery, State
  Transitions, Transfer Logic (`flare/api.py` `CATEGORIES`, `flare/rules.py`).
- Four fund-access classifications remain research labels; no code computes them (D-17; no reference
  in `flare/`).
- No numeric risk score anywhere (SD-01; `tests/test_overall_level.py`).
- "Not an audit" disclaimer on every result, report, the footer and the About page (R-08 test).
- Official palette #000000, #7D39EB, #C6FF33, #FFFFFF (`frontend/tests/palette.test.ts`, WCAG AA).
- Limitations are visible to users: About page, the per-result "Not checked" list, `KNOWN_LIMITATIONS.md`.
  Verified against code: P2 has no detector (no rule for P2 in `flare/rules.py`); only ETH is checked
  for locks (`locked-ether` and FLARE detectors are ETH-based); single file only (`UNRESOLVED_IMPORT`);
  no login, no per-client rate limit (concurrency cap only); worker is not a security boundary; no
  macOS memory limit; no physical-Mac testing; clean results can be wrong.

## Defects found and fixed during closure

| ID | Defect | Severity | Fix | Test |
|---|---|---|---|---|
| C-1 | DNS rebinding could let a web page read local results | Medium | Loopback-only Host check (R-12) | `tests/test_host_check.py` |
| C-2 | A bare `\r` could hide an `import` from validation | Minor | Comment/string patterns end at `\r` | `tests/test_review_round_r3.py` |
| C-3 | Pragma-only file reported "None found" | Minor | `NO_CONTRACT` 422 | same |
| C-4 | Multibyte file name over 255 bytes gave 500 | Minor | Limit in UTF-8 bytes | same |
| C-5 | `a.SOL` accepted then failed in analysis | Minor | Lower-case `.sol` only | same |
| C-6 | Scan page implied locked tokens are checked | Minor (overclaim) | Wording corrected | `frontend/tests/static.test.ts` |
| C-7 | Interface did not use the official palette | Minor | Palette applied with contrast tests | `frontend/tests/palette.test.ts` |
| C-8 | Completion report overstated reviewer-model independence for Phases 1–4 | Minor (documentation) | Exact models stated | — |
| C-9 | Local venv had an outdated `pip`/`setuptools` flagged by pip-audit | Minor (tooling) | Upgraded; `RUNNING.md` now upgrades them first | pip-audit clean |
