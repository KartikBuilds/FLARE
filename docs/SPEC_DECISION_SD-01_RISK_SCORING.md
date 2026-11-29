# SD-01: Risk scoring (README §9.5, FR-05, Phase 2 exit criterion)

**Status: DECIDED by owner: Option C. Numeric score deferred to the first subsequent release. README amended (§9.5 and inline markers). The original requirement is not implemented and not claimed as met.**
Decision log entry: DECISIONS.md D-15. Raised: 2026-11-29. Decision owner: project owner.

## 1. What the README requires (quoted)

- §9.5: "The PRD calls for a score from 0 to 100 and levels such as Low, Medium, High, and Critical. The formula, category weights, aggregation method, thresholds, and treatment of a Critical finding are **pending until formally approved and tested**."
- §9.5: "A risk score must be described as a rule-based summary unless research establishes a statistically calibrated interpretation. It must not be presented as the probability of losing funds."
- FR-05: "Formula, weights, edge cases, and limitations are documented and tested."
- Phase 2 scope: "Define and document the risk formula, weights, thresholds, and critical-case behavior."
- Phase 2 exit criterion: "Risk scoring has boundary tests and a documented rationale."

## 2. What exists today

- Each rule carries a severity (High or Medium). The overall level is the highest severity among classified findings (`ScanResult.overall_level`). A complete scan with no classified findings reports "None found". Failed and incomplete scans report no level at all.
- There is no numeric score, no category weight and no threshold table.
- The level rule is pinned by `tests/test_overall_level.py` (7 tests). These are characterization tests of the existing severity rule. They are not tests of a README §9.5 score.
- Only High and Medium can be produced today. Low and Critical exist in the README's level vocabulary but no rule emits them.

## 3. Why FLARE cannot choose the formula itself

The five unspecified items (formula, category weights, aggregation, thresholds, Critical treatment) are numbers or rules that change what a user is told about a contract. The repository holds no calibration data that could justify any particular values: the frozen benchmark has 33 contracts and measures detector recall, not the relationship between a score and fund loss. Any weights written now would be invented, and README §9.5 forbids presenting such a score as more than a rule-based summary. The project rule "never invent risk weights" applies.

## 4. Options for the owner

**Option A. Owner supplies the numeric specification.**
The owner states the five items. FLARE then implements them with boundary tests at every threshold (and at each edge case: no findings, one finding, Critical present, unclassified-only, failed, incomplete), documents the rationale and limitations, and the criterion can close. Cost: the owner must make or approve the weights. Residual risk: the score is a rule-based summary with no calibration, and must be labelled as such.

**Option B. Owner amends the README to a severity-only level (recommended by the engineering side because it needs no invented numbers).**
FR-05, §9.5 and the Phase 2 criterion are reworded so the level rule that already exists becomes the specified behaviour. Draft amendment text is in section 5. The criterion then closes against boundary tests that already exist, plus any the owner adds. Cost: no 0-100 score; users cannot rank contracts inside a level. Residual risk: coarse output; a High finding and five High findings read the same.

**Option C. Owner defers the numeric score to a later release and scopes Phase 2 to the level rule.**
Same as B for Phases 1-4, with the numeric score recorded as a future requirement and the README criterion rescheduled rather than removed. Cost: the requirement stays visible but open, so a later phase must schedule it.

The engineering side does not claim any option is correct for the product. B and C change the contract with users; A adds numbers FLARE cannot justify from its own evidence.

## 5. Draft README amendment text for Options B/C (not applied; the README is the owner's document)

> **§9.5 Risk level.** FLARE reports an overall level for a complete scan: the highest severity among its classified findings (High, Medium), or "None found" when there are none. Unclassified findings never affect the level. A failed or incomplete scan has no level. FLARE does not compute a numeric score. The level is a rule-based summary, not a probability of losing funds, and missing detections or incomplete analysis can make it misleading.
>
> **FR-05.** Overall level rule, edge cases and limitations are documented and tested.
>
> **Phase 2 exit criterion.** The overall-level rule has boundary tests and a documented rationale.

## 6. Effect on exit criteria

| Criterion | State now | What closes it |
|---|---|---|
| Phase 2: risk scoring has boundary tests and a documented rationale | **Deferred by owner decision (Option C)** | Owner picks A, B or C and, for A, supplies the five items; for B/C, amends the README. Until the README text changes or a formula is approved, this stays open. |

This document records the decision needed. It does not close the criterion.

## 7. Owner decision

- Chosen option: **C. Defer the numeric risk score to a later release and formally reschedule the criterion.**
- Scope change:
  - Deferred to the **first subsequent release**: the 0-100 score, category weights, aggregation, thresholds and Critical treatment (README §9.5, FR-05, Phase 2 scope item and exit criterion). No formula was invented.
  - Current release: severity-based findings and categories. The overall level (highest classified severity: High, Medium, or "None found") is current behaviour, not the §9.5 score, and must not be described as one. The four fund-access classifications are defined in `docs/CLASSIFICATIONS.md`; they are research judgments and FLARE does not compute them.
  - README amended consistently (2026-11-29, owner-authorised): §9.5 amendment paragraph, FR-05 row, Phase 2 scope and exit-criterion markers, §6 decision list, "Documented risk score" bullet.
  - Not claimed: that the original numeric-scoring requirement is met, or that FLARE produces a probability of losing funds.
- Approved by: owner (autonomous completion directive, 2026-11-29 16:11 IST: "SD-01 — Option C is approved")
