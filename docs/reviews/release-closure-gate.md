# Gate review: `release-closure` (head 818f3d4) before merge into `main` as 1.0.0

Reviewer model note: the orchestrator's rule prefers a reviewer on a different model from the builder.
The builder was Claude Opus. This review ran on **Sonnet 5.5** (`claude-sonnet-5-5`) because Fable is
unavailable (needs paid credits). Sonnet differs from the builder, so the builder-differs-from-reviewer
rule is met; Fable was not used. Review only: no code or document other than this file was changed.

Range: `git diff origin/main...origin/release-closure` (main = f71c5f5; 74 files, 2418 insertions).
Checked out detached at `origin/release-closure` (818f3d4). Scratch probes lived under the session
scratchpad, not in the repository.

## Commands run and results

| Check | Command | Result |
|---|---|---|
| Python suite | `/home/claude/flare/.venv/bin/python -m pytest -q` | 304 passed, 2 skipped, 1 warning (57 s) |
| Frontend unit | `cd frontend && npm ci && npm test` | 4 files, 43 tests passed |
| Build | `npm run build` | built, no errors |
| Audit | `npm audit` | found 0 vulnerabilities |
| End to end | `PYTHON=... npx playwright test` | 13 passed (desktop 12, mobile 1), incl. reduced-motion test |
| Dark and light axe (own spec, not in repo) | Playwright `colorScheme` dark and light, AxeBuilder tags wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa, on result (High), result (None found), failed scan, and the Scan, Recommendations, Benchmark, About pages | 6 of 6 passed, zero violations; body background measured `rgb(0,0,0)` in dark and `rgb(255,255,255)` in light |
| Score recompute | `research/tool-comparison/score.py > sum.json; diff` against `results/summary.json` | IDENTICAL |
| CI on branch | `gh run list --branch release-closure` | pushes 46301534583, 46301423398, 46301111447 success; PR run 46301578578 still in progress at review time |
| Aderyn claim | `gh run view 46299450423 --log` | log contains "Aderyn has been retired and is no longer maintained" and "...downloads have been withdrawn" (claim verified) |
| PR merges | `gh api repos/KartikBuilds/FLARE/pulls?state=all` | #1 0f4a5f9, #2 877bd0a, #3 f71c5f5 closed and merged; #4 open (matches tracker and `git log --first-parent origin/main`) |

## 1. Host check (R-12): `flare/api.py:35-38, 205-216`

Probes against my own server on 127.0.0.1:8795 (`curl -H "Host: ..." /health`):

| Host header | Status |
|---|---|
| `127.0.0.1:8795`, `localhost`, `[::1]:8795`, `[::1]`, `LOCALHOST:8795`, `localhost:` | 200 |
| `attacker.example`, `127.0.0.1.attacker.example`, empty, `::1` (no brackets), `localhost.`, `localhost:8795:x`, `localhost@evil.com` | 400 INVALID_HOST |
| HTTP/1.0 request with no Host | 400 |
| `127.0.0.1:8795, evil.com` | 200 (see M-1) |

Rebound pages and `/` and `/api/history` also answer 400 for a foreign Host; the 400 body carries no
scan data. Cross-site POST checks: `text/plain`, form-urlencoded and multipart bodies to `/scan` give
422 (JSON required); an `OPTIONS` preflight with `Origin: http://evil.example` gives 405 and no
`access-control-*` header is ever emitted. This supports the R-12 statement. No bypass found for
the rebinding threat: a browser cannot send a Host whose name part is a loopback name for an attacker
domain.

`tests/conftest.py` adds `testserver` to the module-level `ALLOWED_HOSTS` by monkeypatch for tests only
and skips that module for `test_host_check.py`; `create_app` reads the tuple at call time, and the
shipped default is the three loopback names (my live probes ran the unpatched default). Production
behaviour is not weakened.

## 2. Validation: `flare/source.py`, `flare/api.py:192-196`

Probed `validate_text` directly. `// c\rimport "a.sol";` and a string containing `\r` followed by an
import are now UNRESOLVED_IMPORT. Pragma-only file gives NO_CONTRACT. `abstract contract`,
`contract/*c*/A{}`, `contract\nA{}`, `^0.4.18` source and CR-only line endings are accepted. `struct S {uint contractor;}` gives NO_CONTRACT (word boundary works). U+2028 and form feed in a comment do not end it, which matches solc (only `\n` and `\r`). `.SOL` is rejected on both the API and `load_source` (CLI), so the two paths agree. Multibyte name of 260 bytes gives 422 INVALID_FILE_NAME (test passes). No legitimate single contract was rejected; see M-2 for a corner case.

## 3. UI palette

`frontend/src/styles.css` defines exactly #000000, #7D39EB, #C6FF33, #FFFFFF. Contrast tests compute the
ratios themselves (not hard-coded) and pass. My own axe run in dark and light found nothing (table
above); Playwright reduced-motion test passes. Scan-page wording no longer says tokens are checked;
`static.test.ts` guards the old phrase. Violet on white is 5.74:1 and lime on black 17.75:1; I did
not re-derive the severity chip pairs beyond the test's assertions.

## 4. Research

- `score.py` recomputes `summary.json` byte-for-byte equal as JSON (test `tests/test_tool_comparison.py` also does it). FLARE 3/3 in every category and 0 false alarms; stock Slither and Mythril figures in `ANALYSER_COMPARISON.md` match `summary.json` (checked all 15 cells).
- The after-the-fact mapping is disclosed in bold in `ANALYSER_COMPARISON.md` ("written by the builder after seeing Mythril's output for the first 10 contracts. It was not pre-registered") and in `RESEARCH_COMPLETION_REPORT.md`. Good.
- Mythril run: 33/33 `success: true`; two runs took at or above the 120 s execution timeout (`ld_s1_vault_with_exit` 122.9 s, `wf_v3_refunds`), so their results may be partial. The document says results are "bounded by the 120 s timeout" but also "All 33 Mythril runs completed"; see M-3.
- MAIAN sentence: "flagged 34,200 (2,365 distinct) of ~1M contracts" is the paper's abstract figure for all three property types (lock, leak, kill), not for locking funds alone; the table row reads as if it were for "greedy" contracts. See M-4.
- Citations in `RO1_RO5_JUSTIFICATION.md`: the two UNVERIFIED entries are labelled as such; MAIAN arXiv 1802.06038 and authors verified against arxiv.org. Parity numbers (587 wallets, 513,774.16 ETH) trace to `research/incidents/parity-multisig-library.md`. I did not re-check the other incident figures: UNVERIFIED by me (web sources not re-fetched).
- MRP draft: numbers (15 vulnerable, Wilson 0.438, 0/6) match `benchmark/results/blind-1/metrics.json`; the `wf_s3`, `wf_v1`, `wf_v2` extra Transfer Logic findings are disclosed, not hidden. RQ4 is explicitly "not tested". No invented citation found. The statement "Pre-registered before any FLARE detector or rule was written (stock Slither detectors were already mapped)" is a process claim I cannot verify from files alone: UNVERIFIED.
- Blinding of `research/annotation/package.py`: see I-1.

## 5. Governance

- No signature, UAT result, label or agreement figure is fabricated. `RISK_ACCEPTANCE.md` signature line is blank; `docs/UAT.md` result columns and acceptance record are blank; `labels.csv` is empty; owner items A, D, E, F are not marked complete.
- The owner's quoted authorisation sentence (RISK_ACCEPTANCE §6.1, PR tracker, UAT report) came from the owner's conversation. UNVERIFIED by me: the quotes are not in any repository file or CI artefact.
- Reviewer models are stated accurately: gate files show Opus for PR #1 rounds 1 and 2 (same model as builder, and the tracker says so), Sonnet for round 3 and Phases 5 and 6, fable for phase 0-1.
- No limitation was removed; `KNOWN_LIMITATIONS.md` gained the host-name entry. Merge tracker matches GitHub (see table).
- Premature "COMPLETE" marks: see M-5.

## 6. Version and pins

`pyproject.toml`, `flare/__init__.py`, `frontend/package.json` and `package-lock.json` are all 1.0.0. Python runtime dependencies are `==` pinned. `pyproject` build backend is `setuptools==84.2.1`, but `RISK_ACCEPTANCE.md` R-11 (row unchanged from main) still says the backend is `setuptools>=68` (see M-6). `blind-1/metrics.json` records `flare_version: 0.1.0`; that is the historical run's provenance, already ruled on in phase-6 gate M-7. `npm audit`: 0.

No change touches `benchmark/`, `flare/detectors` or `flare/rules.py`, so no detector was tuned on the frozen set, and `tests/test_release_reproducibility.py` passes.

## Findings

### Critical

None.

### Important

**I-1. The second-labeller package is blinded for comments only; contract names leak the labels.**
`research/annotation/package.py:53-66` (`build`), `tests/test_annotation_package.py:34-47`,
`docs/project-closure/ANNOTATION_PROTOCOL.md` ("33 contracts renamed C01–C33", "no comment or label
word reaches the package").
Trigger: `python research/annotation/package.py build OUT/package`, then
`grep -rhE "^\s*(abstract )?(contract|library|interface) " OUT/package/contracts`. Only the file names are
renamed; identifiers inside stay as the corpus author wrote them. Evidence from my build against the
coordinator key: `BoundedLottery` is `wf_s3_bounded_array` (safe), `SkipFailures` is
`wf_s2_loop_skips_failures` (safe), `RescueEscrow` is `tl_s2_transfer_with_rescue` (safe),
`UngatedVault` is `st_s1_ungated_withdraw` (safe), `CheckedVault` is `tl_s3_checked_token_vault`
(safe), `VaultWithExit` is `ld_s1_vault_with_exit` (safe), `PauseOnly` is `st_v2_pause_no_unpause`
(vulnerable). Most safe look-alikes announce their own safety in the name (some names mislead
instead, e.g. `FixedLogicWallet` is vulnerable `ld_v3_ctor_logic`, but a labeller cannot know which).
Impact: the package is presented as blind and independent (RO2/RO3 validation); an agreement
statistic computed from it would be inflated, and the tests only check comment markers and the words
SAFE/VULNERABLE/CLEAN, so they pass while the leak exists. No result has been produced yet (labels
are empty), so nothing published is wrong; the defect is in the instrument.
Fix options: rename contracts and functions mechanically in the package (C01_A style) with a
compile check, or state in `ANNOTATION_PROTOCOL.md` and `INSTRUCTIONS.md` that identifiers are not
anonymised and that the agreement figure is an upper bound on independence. Add a test that fails if
a contract name from the manifest ids' vocabulary appears.

### Minor

**M-1.** `flare/api.py:213-214`: the port part of Host is never validated, so `127.0.0.1:8795, evil.com`
and `localhost:` are served. Not a rebinding bypass (a browser sends one authority) and the hostname
comparison is exact; mention only because the check is name-only. No action needed for local scope.

**M-2.** `flare/source.py` `_DECLARATION`: a file that has only free functions, constants or structs
(valid Solidity, e.g. `function f() pure {}`) is rejected with NO_CONTRACT. Intended (cannot hold
funds) and the message names what is needed, but the message says "declares no contract, library or
interface", which is accurate. UI advice (`ErrorPanel`) says "paste the whole contract". Acceptable.

**M-3.** `docs/project-closure/ANALYSER_COMPARISON.md` section B: "All 33 Mythril runs completed
(`success: true`)" does not say that two runs (`ld_s1_vault_with_exit`, `wf_v3_refunds`) reached the
120 s timeout and may be partial. Evidence: `results/mythril-1/run.json` seconds 122.9 and >= 120.
Add the names to the limitation line.

**M-4.** `ANALYSER_COMPARISON.md` section A (MAIAN row): 34,200 (2,365 distinct) is MAIAN's total for
lock, leak and kill properties on ~1M contracts (arXiv abstract), but the row attributes it next to the
"lock funds indefinitely" capability. Reword to "flagged ... across its three properties".

**M-5.** Status marks ahead of evidence: `PROJECT_COMPLETION_REPORT.md` status matrix marks "Release
closure ... COMPLETE" citing `docs/reviews/release-closure-gate.md` (this file); `RELEASE_READINESS_REPORT.md`
items 3 and 5 are "COMPLETE" while their evidence line says "CI on PR #4 and on main after merge"
and the PR #4 CI run was still in progress at review time (46301578578). Item 2 is correctly
conditional. Branch pushes were green, so risk is low; reword to PENDING until the PR #4 and
post-merge runs are recorded.

**M-6.** `docs/security/RISK_ACCEPTANCE.md` R-11 text says the build backend is `setuptools>=68`
(not pinned); `pyproject.toml` now has `setuptools==84.2.1`. Stale statement (unchanged line, but it sits in
the register the owner is about to sign).

**M-7.** `docs/design/phase-5-ui.md` palette table: the first new row has only two cells (broken
table), and the following paragraph still gives the old dark-mode hexes (`#121820`, `#E4E9EF`) and the old
seal-red and ochre values. Documentation drift only.

## Declined to judge

- Whether the owner's quoted authorisation (RISK_ACCEPTANCE §6.1, PR tracker, UAT report) was given: not in any file or CI log.
- Validity of the MRP's academic framing, the incident facts other than Parity (not re-fetched), and the two proposal citations marked UNVERIFIED.
- Whether the benchmark corpus was frozen before detector writing (history claim in the MRP draft and README); not re-derived.
- Brand-colour choices and visual design quality (only contrast and axe checked).
- Fable review quality; not run.
- macOS sandbox behaviour (2 tests skipped on Linux); PR #4 and post-merge CI results (pending at review time).

## Rating

**8 / 10.** Code changes are small, tested and behave as documented under adversarial probing; the
Host check, validation fixes, contrast and reduced-motion work hold up, `score.py` reproduces the
stored summary exactly, nothing is fabricated, limitations are stated and owner actions are honestly
left open. Points withdrawn for a research instrument that claims blinding but leaks labels through
identifiers (I-1), and for several status marks and small research statements that run slightly ahead of
their evidence (M-3 to M-6).

Reviewer: qa-security-validation (Sonnet 5.5, claude-sonnet-5-5)
Verdict: FAIL
