# Phase 6 release: research and documentation review, round 2

Branch reviewed: `phase-6-release` at `aaf04b2` (checked out detached; CI run 46294912635 reported green by the coordinator, not re-read by me).
Department: Technical Documentation and Academic Research (second Phase 6 gate). Model: Sonnet 5.5 (Fable unavailable, HTTP 429). Read-only on code.
Round 1 (this file's previous version, commit `bafeb7f`, FAIL) is superseded by this text; its full text remains in git history. The builder log is `docs/reviews/phase-6-release-remediation.md`.

## Round 1 summary

No Critical findings. Three Important findings: I-1 the Benchmark page read as a clean sheet (only two generic caveats, no same-author caveat, no `wf_s3_bounded_array` or cross-category flags, bare precision and false-alarm percentages); I-2 `KNOWN_LIMITATIONS.md` conflated "P2 has no detector" with token locks and users were not told the Percent Finance pattern is undetected; I-3 FR-10 was shown as settled although D-18 is a builder ruling. Nine Minor findings and a list of owner-only gaps.

## Round 2 checks I ran

- Python: `tests/test_release_reproducibility.py`, `tests/test_benchmark_frozen.py`, `tests/test_benchmark_results.py`: 8 passed (12.97 s), engine re-run over all 33 contracts.
- `git diff 03f20b6 aaf04b2 -- benchmark`: no change. The frozen corpus, `FROZEN.json` and `blind-1` are byte-identical to round 1, so the remediation did not touch research data.
- Frontend: `npm ci` then `npx vitest run`: 3 files, 38 tests passed. I read `frontend/src/pages/BenchmarkPage.tsx`, `AboutPage.tsx` and the benchmark test at `frontend/tests/pages.test.tsx:182-200`.
- I did not start a server or view the page in a browser. Page content is verified from the source and the Vitest render only. This is a limit of this review, not a defect.

## Status of round 1 findings

**I-1 (Benchmark page caveats): FIXED.**
Evidence: `BenchmarkPage.tsx` now has (a) a "How to read these numbers" panel stating the same person wrote corpus and detectors, that the three clean contracts are shared controls so false-alarm rates are not independent, and that precision and false alarms have no interval; (b) precision shown with counts ("3 of 3 flagged"); (c) an extra column "Also flagged here (other categories' vulnerable contracts)", read from the generated `flagged_on_other_categories_vulnerable (...)` field, which will show `wf_v1_lottery` and `wf_v2_dividends` under Transfer Logic; (d) a section "Safe or clean contracts flagged in any category", read from `safe_or_clean_flagged_in_any_category`, which will list `wf_s3_bounded_array` (labelled safe) flagged for Transfer Logic. The Vitest test at `pages.test.tsx:182-200` feeds that field and asserts the `wf_s3_bounded_array` row and the same-author sentence. Data is still generated; the explanatory text is typed prose, not numbers. The "same author" and "shared controls" sentences are static text rather than generated caveats; acceptable because they describe the experimental design, which is fixed. See N-2 for a small residual.

**I-2 (P2 / Percent Finance): FIXED.**
Evidence: `KNOWN_LIMITATIONS.md:21` now says P2 is the Percent Finance pattern, one of the two verified incidents, and that FLARE does not detect it; the token-lock limitation is a separate entry. `AboutPage.tsx:23-24` names it under "What it does not check". `RELEASE_NOTES.md:43` lists it among the key limitations. Consistent with `research/patterns.md` and `flare/rules.py` (no P2 rule).

**I-3 (D-18 attribution): FIXED.**
Evidence: `docs/TRACEABILITY.md:8` and `:17` say "builder ruling D-18, awaiting owner confirmation" (FR-10 row adds "the owner may override"); `PHASE_COMPLETION_REPORT.md:145` and `RELEASE_NOTES.md:44` carry the same wording. Matches `DECISIONS.md:89`.

**Minors from round 1**
- M-1 "frozen before any detector existed": FIXED on the Benchmark page (`BenchmarkPage.tsx:15-17`: "before any FLARE detector or rule was written (the stock Slither detectors were already mapped)"). NOT fixed in `benchmark/README.md:3` and `benchmark/manifest.json:2`, which still say "before any detector existed". The manifest sits inside the frozen hash, so it cannot change without breaking the freeze; the README line can. See N-1.
- M-2 freeze order evidenced only by timestamps: OPEN, not claimed fixed. Add a limit sentence to `benchmark/README.md`. Does not block.
- M-3 no per-contract written label justification, all 33 synthetic: OPEN, not addressed. The manifest is frozen, so a separate `benchmark/LABELS.md` outside the hash would be the way. Does not block; documented as a limit in `KNOWN_LIMITATIONS.md` ("synthetic").
- M-4 `git_commit` has no dirty flag: OPEN, not addressed. Does not block.
- M-5 `test_metrics_are_reproducible_from_raw_files` rewrites a committed file in place: OPEN, not addressed. Does not block.
- M-6 reproducibility test compares categories, rules and metrics only: unchanged, and the claim matches the test; passes locally.
- M-7 result texts differ (completion report omits the `wf_v1`/`wf_v2` extras): not addressed (the report line at `PHASE_COMPLETION_REPORT.md:51` was not in the remediation list); minor, now covered on the page.
- M-8 PDF contradiction: FIXED (`PHASE_COMPLETION_REPORT.md:85` says PDF was added in Phase 5).
- M-9 gate file cited before it existed: `docs/reviews/phase-6-release-gate.md` now exists (round 1 QA, FAIL). Its final verdict is the coordinator's matter; the citation must not count as evidence until it says PASS.
- Performance minors: FIXED. `docs/release/PERFORMANCE.md:7-9` states 10 runs and that "95th percentile" is in practice the slowest of ten; the container header now says "2 CPUs reported by `nproc`" (source stated). The CI numbers still live only in the CI log (not an artifact); OPEN, minor.

## New findings

**N-1 (Minor). Benchmark README still says "before any detector existed".** `benchmark/README.md:3`. Update to the same wording as the page. The manifest sentence cannot be edited without re-freezing; leave it and note the difference in the README.

**N-2 (Minor). Stale count in PERFORMANCE.md.** `docs/release/PERFORMANCE.md:4-6` says `tests/test_release_load.py` uses "six simultaneous scans with a limit of two". The remediation changed that test to 12 simultaneous scans with at least one refused (`tests/test_release_load.py:25,32`). Documentation no longer matches the test. Fix the text.

**N-3 (Minor, observation). Page prose is static.** The new "How to read these numbers" panel is typed text and will still appear for any future run, including a non-blind one where "the detectors were developed on separate fixtures" may no longer hold. Acceptable now (only `blind-1` exists); revisit when `post-fix-N` runs are added.

## Owner-only gaps (honestly listed as open; they do not fail the gate)

Unchanged from round 1: the MRP/Capstone text; an RO1-RO5 argument in the owner's words (`docs/TRACEABILITY.md` maps FR rows only); RO3 only partly met (no Aderyn, Mythril, Securify comparison); taxonomy validation beyond two verified incidents and the recorded P2 tie-break; no second labeller; the UAT owner-acceptance record; the signature in `docs/security/RISK_ACCEPTANCE.md` section 6; owner confirmation of D-18; any user study. The remediation log lists them as the owner's work and does not claim them closed.

## Declined to judge

- Whether the 33 labels are semantically correct, and whether detectors generalise (no real-contract evidence exists).
- Incident facts in `research/incidents/*.md` (sources not re-fetched).
- Visual rendering and accessibility of the Benchmark page (no browser or server run; Vitest and source reading only).
- CI run 46294912635 contents (taken from the coordinator's message).
- Security, sandbox and QA matters (other departments); correctness of the other changes in `aaf04b2` (UAT e2e, compiler venv precedence, ci.yml).
- Whether Option C for SD-01 is the right academic choice (owner decision).

## Verdict reasoning

All three Important findings are fixed with evidence; the research data is untouched; the reproducibility test passes. Remaining items are Minor documentation inconsistencies (N-1, N-2) and owner-only gaps that are honestly listed. N-1 and N-2 should be corrected before tagging but do not mislead users on the Benchmark page, About page or release notes.

Reviewer: academic-research-docs (Sonnet 5.5)
Verdict: PASS
