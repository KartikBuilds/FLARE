# Phase 6 release: research and documentation review

Branch reviewed: `phase-6-release` at head `03f20b6` (checked out detached in this worktree, because the branch is already checked out in the main worktree).
Department: Technical Documentation and Academic Research (second Phase 6 gate).
Model note: planned Fable was unavailable (HTTP 429); this review ran on Sonnet 5.5. Builder ran on Opus.
Read-only on code. Tests re-run from this worktree with `/home/claude/flare/.venv/bin/python`: `tests/test_release_reproducibility.py`, `tests/test_benchmark_frozen.py`, `tests/test_benchmark_results.py` gave **8 passed in 11.5 s**. That is the engine re-run over all 33 contracts, not the stored file only.

## Summary

The numbers are real and reproduce. The data pipeline is honest: raw output is saved unedited, a label is never overwritten, the extra `wf_s3` finding is disclosed in `benchmark/README.md`, and nothing on the Benchmark page is typed by hand. The weakness is in what users are shown. The Benchmark page, About page and release notes carry only two generic caveats. They do not carry the same-author caveat, the `wf_s3` extra Transfer Logic finding, or the fact that the second verified incident (Percent Finance, P2) has no detector. One framing phrase ("before any detector existed") is not accurate. Three Important findings need fixing before this passes.

## Findings

### Critical
None. No fabricated, hard-coded or mock result was found. Every figure on the Benchmark page and in `docs/release/PERFORMANCE.md` traces to a generated file or a CI log.

### Important

**I-1. The Benchmark page omits the caveats that the repository itself says matter.**
Evidence: `scripts/run_benchmark.py:95-96` hard-codes exactly two caveats ("Synthetic contracts written by the project; n=3 vulnerable per category", "Intervals are Wilson 95% and are wide"). `frontend/src/pages/BenchmarkPage.tsx:41-49` renders only `m.caveats`. `metrics.json` has the field `safe_or_clean_flagged_in_any_category` (it lists `wf_s3_bounded_array` -> Transfer Logic / FL-TL-001), but no page element reads it. Missing from what a user sees:
- The corpus and detectors were written by the same author (stated in `benchmark/README.md`, not on the page).
- A contract labelled safe was flagged under another category (`wf_s3_bounded_array`), and two vulnerable contracts (`wf_v1_lottery`, `wf_v2_dividends`) carry the same extra finding. The page shows "none" under Missed and 0/6 false alarms for Transfer Logic. It does not show the 2 contracts listed as flagged-on-other-category in `metrics.json`.
- Precision 100% and false alarms 0% are displayed as bare percentages (`BenchmarkPage.tsx:90-92`) with no interval. Only recall has one. With 0/6 controls the 95% Wilson upper bound for the false-alarm rate is about 39%. Moreover the 3 clean contracts are counted in all five categories' control sets, so the controls are not independent between rows.
Impact: the page reads as a clean sheet, which the benchmark README explicitly says it is not ("Not a clean sheet"). This is the overclaiming risk the review brief asked about. UAT step 10 and `RELEASE_NOTES.md` say "with caveats" but the caveat set is the two-line one.
Fix (builder): generate the extra caveats in `compute()` (same author; list of safe/clean contracts flagged elsewhere; controls shared), and render `safe_or_clean_flagged_in_any_category` and the "flagged on other categories" lists on the page. Keep it generated, not typed. Add an e2e assertion.

**I-2. `KNOWN_LIMITATIONS.md` misstates which pattern has no detector, and the missing Percent Finance detector is not visible to users.**
Evidence: `KNOWN_LIMITATIONS.md:20`: "Pattern P2 has no detector. Only ETH is considered. Token-only locks are not checked." In `research/patterns.md` (lines 35 and 133) P2 is the Percent Finance pattern (mandatory external dependency on every exit path, including its own replacement), not the token-lock variant (that is a P6 sub-case, `patterns.md:125`). `flare/rules.py:32-55` has six rules for P1, P3, P4, P5, P6 and none for P2. So one of the only two incident-derived, verified permanent-lock patterns is not detected. The sentence mixes two different limitations. The About page lists "Library Dependencies" as a covered category without saying that it covers the Parity pattern only. The benchmark corpus also has no P2 contract, so the result says nothing about it.
Impact: a reader (or the assessor) could think both verified incidents are covered. The label "P2" is also wrong for the token statement.
Fix (builder): split into two limitation lines; state that Percent Finance (P2) has no detector and is not in the corpus; mention it in About under "What it does not check".

**I-3. TRACEABILITY states FR-10 as "out of release scope" without saying that this is a builder ruling, not an owner decision.**
Evidence: `docs/TRACEABILITY.md:17` ("Out of release scope (D-18)") and `:8` (FR-01 "Fetch by address: out of scope (D-18)"). `DECISIONS.md:89` title: "D-18 ... (builder ruling, owner may override)". FR-05, by contrast, is correctly marked "owner decision". `PHASE_COMPLETION_REPORT.md:145` lists FR-10 as "Deferred requirements" with the same omission. README FR-10 says "if retained in the approved scope", which makes the ruling defensible, but the owner has not confirmed it.
Fix (builder): add "builder ruling pending owner confirmation" to both rows and to the report. The owner then confirms or overrides.

### Minor

- **M-1. "Frozen before any detector existed" is imprecise.** `frontend/src/pages/BenchmarkPage.tsx:15`, `benchmark/README.md:3`, `benchmark/manifest.json:2`. Commit `0917110` (2026-11-16, "detector mapping") put the stock Slither detector mapping in the repository before the freeze `b9c6551` (2026-11-29 08:03). The four custom detectors came after the freeze (`1f636a6`, 08:10, after rules `8758419`, 08:06). Accurate wording: "frozen before any FLARE detector or rule was written; stock Slither detectors were already mapped." Note too that FL-MR-001 and FL-TL-002 are stock Slither detectors that were not tuned by FLARE, so the "same author" caveat applies mainly to the four custom ones.
- **M-2. Freeze order is evidenced only by commit timestamps.** `FROZEN.json` (`frozen_on` 2026-11-29) and git history (freeze 08:03, rules 08:06, detectors 08:10, blind run 08:13) support "never tuned on the test set": `flare/detectors/` has a single commit, and nothing under `flare/rules.py`, `flare/mapping.py`, `flare/detectors/` changed between the blind run (`a062cb1`) and `03f20b6` except the OOM-label change in `09d1835`, which does not alter the output (the reproducibility test passes at head). But timestamps are author-controlled, the interval is 10 minutes, and the builder had the corpus in context. I cannot rule out informal tuning, only that git shows none. State this in `benchmark/README.md` as a limit.
- **M-3. Labels have no per-contract written justification.** `benchmark/manifest.json` has only `label`, `category`/`safe_for`, `pattern`, `origin` per entry, plus one note ("Labels follow the pattern definitions in research/patterns.md"). The methodology rule (README §9.7 step 3, "ground-truth labels with supporting evidence") wants a reason per label. The pattern id gives a coarse one. All 33 entries are `origin: synthetic`; none is an incident source, so "ld_v1_parity_wallet" is an imitation, not the Parity contract. State that plainly in the benchmark README.
- **M-4. `metrics.json` `git_commit` is `1f636a6`, the parent of the commit that stored the run (`a062cb1`).** Plausible (run before commit), and the `--recompute` note in `benchmark/README.md` explains one later recompute, but `git_commit` does not show a dirty-tree flag. Record dirty state in `run_benchmark.py`.
- **M-5. `test_metrics_are_reproducible_from_raw_files` rewrites a committed file in place and restores it** (`tests/test_benchmark_results.py`, try/finally). It is safe single-threaded, but a crash between write and restore, or a parallel test run, would leave a modified committed file. Use a temp output directory instead.
- **M-6. Reproducibility test compares categories, rules and metric lists, not raw findings.** `tests/test_release_reproducibility.py` is appropriate for its claim. The claim in `docs/TRACEABILITY.md:30` ("same categories and rules for all 33 contracts and identical per-category metrics") matches the test exactly. Fine, but the test is marked `slither` and I could not verify from the CI log that it was not among the 3 skipped tests in the `test` job (289 passed, 3 skipped). UNVERIFIED for CI; verified locally.
- **M-7. README has no results section**; results appear only in `benchmark/README.md`, `PHASE_COMPLETION_REPORT.md:51`, `RELEASE_NOTES.md` and the page. The brief assumed one. Not a defect, but those four texts differ: `PHASE_COMPLETION_REPORT.md` says "one safe contract flagged under a different category" and omits that two vulnerable contracts carry the same extra finding. Make them agree.
- **M-8. `PHASE_COMPLETION_REPORT.md:85`** says "PDF is out of scope and documented", while `docs/TRACEABILITY.md:13` says FR-07 PDF is Met. The Phase 4 line is historical; add "(later added in Phase 5)" so a reader does not see a contradiction.
- **M-9. The Phase 6 gate file `docs/reviews/phase-6-release-gate.md` is cited as evidence** in `docs/TRACEABILITY.md:25` and `PHASE_COMPLETION_REPORT.md:126` but does not exist yet. Expected, as it is produced by the gate; the references must not be treated as evidence until it exists and says PASS.

## 1. Reproducibility and tuning (checked)

- `tests/test_release_reproducibility.py` runs `run_scan` on every manifest entry with the real engine into `tmp_path`, never into `benchmark/results`; calls `verify_frozen`; recomputes metrics with the same `compute()` as the runner; and compares per-contract categories, rules, and per-category TP/FN/FP/recall/precision against `blind-1`. It asserts no tool failures. It does what it says.
- `verify_frozen` hash check passes (`FROZEN.json` combined `c621a249...`, equal to `metrics.json` `corpus_sha256`); a tamper test exists (`tests/test_benchmark_frozen.py`).
- Unit of analysis is fixed as the contract, defined in `benchmark/README.md` before the run (also `DECISIONS.md:52`). Note it is (contract, category) in effect: a contract is flagged per category.
- Frozen test set not used to tune: supported by git order (M-2). Detectors were developed on `tests/fixtures/detectors/`. Not provable beyond that.

## 2. User-facing claims versus data

| Claim | Where | Matches data | Caveat stated |
|---|---|---|---|
| Recall 3/3 each category, interval 44% to 100% | Page, benchmark README | Yes (`metrics.json`) | n=3 and synthetic: yes. Wilson: yes |
| Precision 100%, false alarms 0/6 | Page | Yes | No interval, controls shared (I-1) |
| No tool failures | Page (hidden if none) | Yes | Fine |
| Same author for corpus and detectors | benchmark README only | n/a | Not on page (I-1) |
| `wf_s3` extra Transfer Logic finding | benchmark README, report | Yes (`per_contract`) | Not on page (I-1) |
| "frozen before any detector existed" | Page | Partly | See M-1 |
| "not a security audit; empty report does not mean safe" | About | n/a | Good |
| Release notes: "reproducible from the repository" | RELEASE_NOTES | Yes, test passes | Fine |

Wilson interval arithmetic checked: for 3/3, lower bound 0.438 matches the stored value. No claim says real-world accuracy; `KNOWN_LIMITATIONS.md:22` is appropriately cautious.

## 3. Traceability (checked)

I checked every file and test name in `docs/TRACEABILITY.md`:
- Present: `tests/test_source.py`, `test_api_scan.py`, `test_validate_text.py`, `test_sandbox.py`, `test_strict_mode.py`, `test_reliability.py`, `test_classification.py`, `test_rules.py`, `test_overall_level.py`, `test_phase5_api.py`, `test_release_load.py`, `test_privacy_logging.py`, `test_acceptance_conditions.py`, `test_benchmark_frozen.py`, `test_benchmark_results.py`, `test_release_reproducibility.py`; frontend `pages.test.tsx`, `lib.test.ts`, `e2e/scan.spec.ts`, `e2e/privacy.spec.ts`.
- Named tests exist: `test_input_errors_are_rejected_before_analysis_and_not_stored` (`test_api_scan.py:81`), `test_busy_server_rejects_instead_of_queueing` (`:111`), `test_source_never_reaches_database_logs_or_responses` (`:142`), `test_recommendations_are_the_versioned_rule_catalogue` (`test_phase5_api.py:25`), `test_pdf_report_matches_the_stored_result` (`:128`).
- Named e2e tests exist (`scan.spec.ts:58, 68, 78`). CI jobs `release-check`, `network-isolation-diagnosis`, `macos`, `frontend`, `e2e` exist in `ci.yml`.
- Decision ids D-01, D-05, D-11, D-14, D-16, D-18, D-19 exist in `DECISIONS.md`.
- Status honesty: FR-05 (numeric score deferred, owner decision SD-01) and FR-10 (not implemented) are shown. FR-10 attribution gap is I-3. I did not evaluate the pass/fail of each cited test other than the three benchmark files; I rely on the CI `test` job (289 passed, 3 skipped, run 46293665104) for the rest, without confirming which 3 were skipped.
- Gap: the file maps FR rows only. The README RO1-RO5 matrix (README lines 1726-1740: RO1 incidents, RO2 taxonomy, RO3 tool comparison, RO4 engine, RO5 prevention) has no row in `docs/TRACEABILITY.md`; see section 5.

## 4. Performance (checked)

- Two tables, each labelled with its machine: "Linux x86_64 container, 2 vCPU, Python 3.11" and "GitHub-hosted ubuntu-22.04 runner (CI run 46293665104, job `release-check`)". The text says the numbers are not a promise for other hardware.
- I re-read the CI log of run 46293665104: median 0.275/0.274/0.275/0.274 s, p95 0.319/0.275/0.388/0.278 s and health 0.9 ms. They match the table exactly.
- `perf-linux-x86_64-container.json` matches the container table. `runs_per_case` is 10, so "95th percentile" is effectively the maximum, and the 4.47 s figure is a single first-scan outlier. The md does not state "10 runs"; add it. The container's "2 vCPU" is not recorded in the JSON (`machine` is only platform and Python), so that detail is UNVERIFIED from repository evidence.
- The CI numbers exist only in the CI log (the job does not write or upload a JSON). Logs expire; save the CI output as an artifact or file if the assessor needs it later. No result is generalised beyond the two machines.
- Note the median is measured against a tiny contract; "0.3 s per scan" must not be read as typical scan time for real contracts. The md says "small" in the case names, which is sufficient.

## 5. Academic deliverables: traceable evidence and owner gaps

Evidence an assessor can follow today:
- Incident research with status and source access dates (`research/incidents/*.md`, "accessed 2026-11-16"; UNVERIFIED items labelled, e.g. Gemholic address, Lido root cause).
- Pattern catalogue with origin (incident-derived or published) and "must NOT match" (`research/patterns.md`), the Rule catalogue linking rules to patterns (`flare/rules.py`), classification definitions with decision rules (`docs/CLASSIFICATIONS.md`, owner-approved), a pre-registered benchmark with a frozen hash and a reproducibility test, spec decision SD-01 with the owner's choice, gate reviews per phase.

Gaps that are the owner's work (not to be written by the builder or by this reviewer):
1. **The MRP/Capstone document itself**: literature review, problem statement, research questions, methodology chapter, discussion, conclusions, references. None is in the repository and none should be written for the owner.
2. **RO1-RO5 mapping in the owner's words.** README lines 1726-1740 give the matrix, but no document shows, per RO, the evidence file and the owner's argument that it was met. The `patterns.md` "Claims the owner must be able to explain" lists (six claims) are the right pattern; the owner must be able to defend them in the viva.
3. **RO3 (reproducible tool comparison) is only partly met**: Aderyn, Mythril and Securify were not evaluated (`KNOWN_LIMITATIONS.md:24`); the benchmark compares FLARE with its own labels only, not with other tools. The owner must decide how to word this in the MRP (a limitation or future work).
4. **Taxonomy validation (RO2)**: README §9.2 asks for categories to be validated with incident evidence. Only two verified permanent EVM incidents exist (Parity P1, Percent Finance P2); the other four categories rest on published patterns. The open tie-break (P2: Library Dependencies or State Transitions, `patterns.md:143`) was resolved by owner rule (`PHASE_COMPLETION_REPORT.md:55`), but the owner should record it in their own text.
5. **Owner acceptance record** in `docs/UAT.md`, the personal signature in `docs/security/RISK_ACCEPTANCE.md` section 6, and confirmation of D-18 (I-3). Owner actions.
6. **Limits to discuss honestly in the MRP**: synthetic n=3 corpus, same-author circularity, no real-contract evaluation, no inter-rater label check (a second person labelling the corpus would address this; owner or supervisor action).
7. Any user study or feedback (README Phase 6 scope: "user acceptance testing and feedback") is outside what automated e2e shows; the owner must run it.

## Declined to judge

- Whether the benchmark corpus labels are semantically correct (requires a Solidity security expert reading 33 contracts; I did not re-derive labels).
- Whether the detectors would generalise to real contracts (no evidence exists in the repository).
- Whether each cited incident fact (Parity 2017, Percent Finance 2020, Code4rena Renzo) is correct; I did not re-fetch the sources and take `research/incidents/*.md` as written. Sources were not re-accessed in this review.
- Correctness of all other tests cited in TRACEABILITY beyond file/name existence and the CI summary.
- Security-review matters (sandbox, privacy), which belong to the security department.
- The quality of the macOS verification (virtual machines only; owner-accepted).
- Whether the "Latin-1 PDF" and WCAG claims hold (accessibility and frontend are outside this department).
- Whether Option C for SD-01 is the right academic choice; that is the owner's decision.

Reviewer: academic-research-docs (Sonnet 5.5)
Verdict: FAIL
