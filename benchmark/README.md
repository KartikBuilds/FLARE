# FLARE benchmark

Pre-registered before any FLARE detector or rule was written (the stock Slither detectors were already mapped) (frozen hash in `FROZEN.json`; `tests/test_benchmark_frozen.py` fails if anything changes).

**Unit of analysis:** the contract (one `.sol` file). A contract counts as *flagged for category C* if at least one classified finding has primary category C.

**Labels:** `vulnerable` (one category), `safe` (a look-alike matched to one category that must not be flagged for it), `clean` (no fund-access issue).

**Metrics, per category C**
- Recall = vulnerable-C contracts flagged for C / vulnerable-C contracts.
- False-alarm rate = control contracts flagged for C / controls, where controls are the three safe-for-C contracts plus the three clean contracts.
- Precision = TP / (TP + false positives on controls). Vulnerable contracts of *other* categories flagged for C are listed separately and counted as neither TP nor FP, because several patterns legitimately overlap.
- Contracts whose scan is not `complete` are listed as tool failures and excluded from the rates.

**Process:** `python scripts/run_benchmark.py LABEL` verifies the freeze, runs the real engine, saves raw output unedited to `results/LABEL/raw/`, and computes `metrics.json` from those files. A label is never overwritten. The first run, `blind-1`, is the blind result; any run after a detector change is labelled `post-fix-N (not blind)` and must not be presented as an independent measurement.

**Limits:** synthetic corpus, 3 vulnerable contracts per category: confidence intervals are very wide and no result generalises beyond this set.

## Result: `blind-1` (first run, blind)

Run once on the frozen corpus with FLARE's real engine (Slither 0.11.6, real solc through emulation on ARM64). Raw output: `results/blind-1/raw/`; metrics: `results/blind-1/metrics.json`.

- Recall 3/3 in every category; no control was flagged for its *own* category; no tool failures.
- **Not a clean sheet.** `wf_s3_bounded_array` (labelled safe for Withdrawal Failures) is flagged **Transfer Logic / FL-TL-001**, because it pays out only with `transfer`. On inspection the finding is legitimate under pattern P4, but the pre-registered labels did not cover it, so it is reported here rather than hidden. `wf_v1_lottery` and `wf_v2_dividends` carry the same extra Transfer Logic finding.
- The corpus and the detectors were written by the same author, and the detectors were developed on separate dev fixtures (`tests/fixtures/detectors/`) rather than on this corpus. Even so, a perfect recall on 3 contracts per category says little: the 95% Wilson lower bound is 0.44. This is evidence that the detectors do what their patterns describe, not evidence of real-world recall.
- `metrics.json` was recomputed once after the run to add the list of safe/clean contracts flagged in any category. Raw files were not touched.
