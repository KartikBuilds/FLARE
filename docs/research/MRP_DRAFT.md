# MRP draft: Smart Contract Fund-Lock Vulnerabilities and FLARE

**Status: DRAFT FOR OWNER REVIEW. Not for submission as is.** The Minor Research Project is assessed as
the owner's own work (Mulund College of Commerce, academic year 2026–27, validity to 31 March 2027).
This draft assembles what the repository can evidence, in the order of the accepted proposal. Every
`[OWNER]` marker is a judgement, argument or piece of writing that must come from the owner. Numbers
come from files named next to them; nothing here is estimated.

**Title (from the proposal):** A Survey of Smart Contract Fund-Lock Vulnerabilities: Comparative
Analysis of Major Blockchain Incidents and the Design of an AI-Assisted Risk Assessment Framework.
`[OWNER]` Decide whether the title still fits, given that the built framework is rule-based (see §4.4).

---

## Abstract `[OWNER: rewrite in your words once results are final]`

Fund-lock vulnerabilities leave assets at their contract address with no working path to move them,
without any attacker. This project (1) re-examined five incidents commonly cited as fund-locks against
primary sources and on-chain state, finding two verified permanent EVM fund-locks (Parity 2017,
Percent Finance 2020), two temporary freezes and one event that was not a fund-lock; (2) built a
five-category taxonomy with six detectable patterns and a separate four-class recoverability scale;
(3) implemented FLARE, a local static-analysis tool that compiles a Solidity file, runs Slither with
four custom detectors in a sandbox and reports where funds can become stuck, with recommendations; and
(4) evaluated it on a pre-registered synthetic corpus of 33 contracts, where it flagged all 15
vulnerable contracts in their labelled category and raised no false alarm on its controls, with wide
uncertainty (Wilson 95% lower bound 0.44 per category).

## 1. Introduction

Draw on the proposal's introduction. Corrections needed (see `docs/project-closure/RO1_RO5_JUSTIFICATION.md`):
"Perfect Finance (2023)" is Percent Finance (November 2020); Gemholic was a temporary ETH freeze on
zkSync caused by `transfer()` gas, not an ERC-20 flaw; the Renzo ezETH event was a depeg, not a lock.
`[OWNER]` Decide how the ~$206M total in the proposal is restated once the non-locks are removed.

## 2. Objectives and research questions

RO1–RO5 and RQ1–RQ4 as in the proposal. Evidence and status for each: `RO1_RO5_JUSTIFICATION.md`.

## 3. Methodology (as carried out)

### 3.1 Incident verification (RO1)
Each incident record in `research/incidents/` states its status (VERIFIED / PARTLY VERIFIED), primary
sources, on-chain addresses where found, amount, root cause and whether it is a true fund-lock.
`[OWNER]` The systematic literature review in the proposal (IEEE Xplore, ACM DL, Scopus…) is not in the
repository; add the annotated bibliography and search log.

### 3.2 Taxonomy (RO2)
Patterns P1–P6 (`research/patterns.md`) map to five categories with inclusion and exclusion rules.
Recoverability uses four owner-approved classes (`docs/CLASSIFICATIONS.md`) applied by evidence, not by
the tool (D-17).

### 3.3 Tool (RO4)
Pipeline: input validation (one file, ≤500,000 bytes, ≤3,000 lines, no imports, a pragma and a
declaration) → pinned solc (0.4.26–0.8.39) → Slither 0.11.6 with two stock detectors
(`locked-ether`, `unchecked-transfer`) and four FLARE detectors (delegatecall-only exit, withdrawal
loop DoS, fixed-stipend payout, absorbing state) inside a restricted worker → six versioned rules →
findings with location, evidence and recommendation → overall level = highest severity (High, Medium
or None found). Failed or timed-out scans never receive a level. Source is never stored.
Design decisions: `DECISIONS.md` D-01…D-19.

### 3.4 Evaluation design (RO3, RO4)
Pre-registered before any FLARE detector or rule was written (stock Slither detectors were already
mapped): 33 synthetic contracts, 3 vulnerable + 3 safe look-alikes per category plus 3 clean contracts;
corpus hash frozen in `benchmark/FROZEN.json` and checked by a test. One blind run (`blind-1`).
Metrics per category: recall, false-alarm rate on controls, precision; Wilson 95% intervals for recall.
Definitions: `benchmark/README.md`.

### 3.5 Tool comparison (RO3)
`docs/project-closure/ANALYSER_COMPARISON.md`: documented capabilities from primary sources and a measured
run where a tool could be executed on the same corpus.

## 4. Results

### 4.1 Incidents (RO1)
Two verified permanent fund-locks (Parity; Percent Finance, whose ETH market is a Permanent Lock and
USDC/WBTC markets Conditional Locks). Both are failures of an external dependency on every exit path.
Gemholic and Lido stSOL were temporary; Renzo ezETH was not a fund-lock.

### 4.2 Detection on the frozen corpus (`benchmark/results/blind-1/metrics.json`)

| Category | Recall | Recall 95% CI | False alarms on own controls |
|---|---|---|---|
| Library Dependencies | 3/3 | 0.438–1.0 | 0/6 |
| Missing Recovery | 3/3 | 0.438–1.0 | 0/6 |
| State Transitions | 3/3 | 0.438–1.0 | 0/6 |
| Transfer Logic | 3/3 | 0.438–1.0 | 0/6 |
| Withdrawal Failures | 3/3 | 0.438–1.0 | 0/6 |

Not a clean sheet: `wf_s3_bounded_array` (labelled safe for Withdrawal Failures) was flagged for
Transfer Logic because it pays only with `transfer`; `wf_v1_lottery` and `wf_v2_dividends` carry the same
extra finding. These were reported, not hidden. The run reproduces from the repository
(`tests/test_release_reproducibility.py`).

### 4.3 Comparison with other tools (RO3)
Summarise `ANALYSER_COMPARISON.md` once you have checked it. `[OWNER]`

### 4.4 The framework against the proposal (RO4)
The proposal described a conceptual AI-assisted framework (transformers, GNNs) and a risk score. The
project built and evaluated a rule-based pipeline instead; no ML model was trained; the numeric score
is deferred (SD-01). `[OWNER]` Argue whether this is (a) the rule-based baseline any AI approach must
beat, leaving RQ4 open, or (b) a justified change of approach. Do not claim RQ4 was tested.

### 4.5 Recommendations (RO5)
Six rule-level recommendations, each linked to a pattern and its evidence (`flare/rules.py`,
Recommendations page). `[OWNER]` Policy-level recommendations (auditing checklist, governance
checkpoints, ERC extensions, insurance) from the proposal remain to be written.

## 5. Discussion and limitations

- Synthetic corpus, n=3 per category, same author for corpus and detectors; second independent
  labelling not yet done (`ANNOTATION_PROTOCOL.md`). Results show the detectors match their written
  patterns, not real-world recall.
- Pattern P2 (the Percent Finance pattern) has no detector, so one of the two verified incident
  patterns is not detected by FLARE.
- Only ETH is checked for being locked; single-file contracts only; no fetch by address (D-18).
- No numeric risk score (SD-01); recoverability classes are research judgements.
- Approved for local use on a trusted machine; not a security audit.

## 6. Conclusion `[OWNER]`

## 7. Reproducibility appendix

- Setup and commands: `docs/RUNNING.md`. Release: `RELEASE_NOTES.md`.
- Benchmark: `python scripts/run_benchmark.py LABEL`; reproduction test as above.
- Requirement traceability: `docs/TRACEABILITY.md`.

## References `[OWNER: verify every entry]`
Use the proposal's list after the checks in `RO1_RO5_JUSTIFICATION.md` (two entries UNVERIFIED), plus
the primary sources cited in `research/incidents/` and `ANALYSER_COMPARISON.md`.
