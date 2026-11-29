# Gate review: `release-closure` (PR #4), round 2

Reviewer model: **Sonnet 5.5** (`claude-sonnet-5-5`). The builder was Claude Opus, so the
builder-differs-from-reviewer rule is met. Fable was not used (unavailable, needs paid credits).
Review only: nothing except this file was changed.

Round 2 reviewed `origin/release-closure` at 13a9e22 (checked out detached) against the builder's fix log
`docs/reviews/release-closure-remediation.md`. Range since round 1: `git diff 818f3d4 HEAD`.

## Round 1 summary

Round 1 (head 818f3d4, committed as `ab585b0` on `release-closure-gate`, carried into the branch as
077c157): Verdict FAIL, 0 Critical, 1 Important, 7 Minor. Everything else (Host check, validation,
palette, dark and light axe, score recompute, governance honesty, version and pins, frozen-set
integrity) was found sound. Round-1 file is preserved in git history.

## Status of each round-1 finding

| ID | Status | Evidence (my own commands) |
|---|---|---|
| I-1 labels leaked through contract names | **FIXED** | `python research/annotation/package.py build /tmp/claude-0/pk2/pkg` then `grep -rhE "^\s*(abstract )?(contract\|library\|interface) "` gives only `Unit1` (31 contracts, 2 interfaces) and `Unit2` (3 contracts). I compared every contract, library and interface name declared in the 33 corpus files against all 33 package files with a whole-word search: no original name remains (the one hit, `address`, is an artefact of my regex reading the words "contract address" in corpus comments, not a declared name). No `//`, `/*`, "safe", "vulnerable", "clean", "lock", "stuck" or `FL-` text in the package or `labels.csv`. The key `coordinator-key.json` sits beside `pkg/`, not inside. All 33 package files compile: FLARE's own `load_source`, `resolve_solc_version` and `ensure_solc` choose the compiler for each and `solc --bin` returns 0 for all 33 (zero failures). Residual: function and variable names (`withdraw`, `unpause`, `rescue`, ...) are kept; `ANNOTATION_PROTOCOL.md` and `INSTRUCTIONS.md` now say so openly. I accept that as a stated limit, as a reader of real code sees the same names. |
| M-1 port part of Host unchecked | **FIXED** | `flare/api.py` now uses `fullmatch(r"(\[[0-9a-f:.]+\]\|[a-z0-9.-]+)(?::\d{1,5})?")` plus the allow-list. Live server on 8795, `curl -H "Host: ..."`: 200 for `127.0.0.1:8795`, `localhost`, `[::1]:8795`, `[::1]`, `LOCALHOST:8795`. 400 for `127.0.0.1:8795, evil.com`, `localhost, evil.com`, `127.0.0.1:8795,127.0.0.1`, `localhost:` (trailing colon), `[::1]:`, `localhost:8795:8795` (double port), `localhost:abc`, `[::1` , `::1`, `localhost.`, `localhost@evil.com`, `localhost%00`, `localhost/x`, empty, `attacker.example`, `127.0.0.1.attacker.example`. Not refused: `localhost:99999` (port above 65535 is accepted; harmless, see N-2). Leading and trailing spaces are removed by the HTTP parser before the check. New test `test_malformed_host_headers_are_refused` passes. |
| M-2 free-function file gives NO_CONTRACT | Closed (intended, no change) | Unchanged behaviour; I agree with the builder's reasoning. |
| M-3 Mythril timeouts unstated | **FIXED** | `ANALYSER_COMPARISON.md` now names `ld_s1_vault_with_exit` (122.9 s) and `wf_v3_refunds` (124.0 s); `run.json` line 163-166 confirms 124.0 and the earlier 122.9. |
| M-4 MAIAN figure scope | **FIXED** | Row now says "one of three properties ... across all three properties it flagged 34,200 (2,365 distinct)", which matches the arXiv 1802.06038 abstract. |
| M-5 COMPLETE before evidence | **FIXED** | Completion report row and readiness items 3 and 5 are now conditional ("COMPLETE once PR #4 merges with a PASS gate"; "COMPLETE when the post-merge main run below is green"). Hard-coded test counts removed from item 3. |
| M-6 R-11 stale backend text | **FIXED, but introduced N-1** | The text now says `setuptools==84.2.1`; see N-1. |
| M-7 design token table | **FIXED** | `docs/design/phase-5-ui.md` table is well-formed (4 columns, official palette, light and dark values matching `styles.css` and `palette.test.ts`); old hex values gone. Two stray blank lines remain (cosmetic). |

## Regression checks (13a9e22)

| Check | Result |
|---|---|
| `/home/claude/flare/.venv/bin/python -m pytest -q` | 305 passed, 2 skipped (was 304 passed; +1 Host test) |
| `cd frontend && npm ci && npm test` | 4 files, 43 tests passed |
| `npm run build` | built; `npm audit` found 0 vulnerabilities |
| `PYTHON=... npx playwright test` | 13 passed |
| Frontend diff since round 1 | none (`git diff --stat 818f3d4 HEAD -- frontend` empty), so my round-1 dark and light axe run (6 of 6, zero violations) still applies; I did not re-run it |
| Detector, rules, benchmark files | not changed since round 1 |
| CI | the pushes and PR #4 run for 13a9e22 (46302425902, 46302429636) were still in progress when I checked, so CI for this head is UNVERIFIED |

## New findings

### Critical
None.

### Important
None.

### Minor

**N-1.** `docs/security/RISK_ACCEPTANCE.md` R-11 (the line the M-6 fix touched) now reads
"`pyproject` build backend is `setuptools==84.2.1` (not pinned with `==`, build-time only)". The
parenthesis contradicts the pin it follows. Drop "not pinned with `==`," (and keep "build-time only").

**N-2.** `flare/api.py` `_HOST`: the port is checked only as 1 to 5 digits, so `localhost:99999` is served.
No security effect (the hostname is exact); noted for completeness.

**N-3.** `docs/design/phase-5-ui.md`: two stray blank lines after the token table (cosmetic).

## Declined to judge

- Whether the owner's quoted authorisations in the governance documents were given (not in any file).
- Incident facts other than Parity, the two UNVERIFIED proposal citations, and the academic framing.
- Whether the corpus was frozen before detectors were written (history claim, not re-derived).
- Whether the remaining function and variable names let a human labeller guess labels in practice; only the documented limit was checked.
- CI for 13a9e22, macOS sandbox behaviour (2 tests skipped on Linux), Fable review.

## Rating

**9 / 10.** The Important finding is fixed at the root with a regression test and a verified blinded
package that compiles; Host parsing is now strict against every malformed form I could construct;
the documentation minors are corrected, with one new self-contradiction introduced in the R-11 line
(N-1). All suites pass with no regressions and nothing is fabricated. A point is withheld for N-1 and
because the latest CI run was not yet green when reviewed.

Reviewer: qa-security-validation (Sonnet 5.5, claude-sonnet-5-5)
Verdict: PASS
