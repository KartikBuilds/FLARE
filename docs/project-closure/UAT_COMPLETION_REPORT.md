# UAT completion report

**Status: technical acceptance COMPLETE (automated, agent-executed). Owner hands-on acceptance NOT
RECORDED (READY FOR OWNER APPROVAL).**

The owner authorised the release agent on 2026-11-30 to "perform a comprehensive technical acceptance
review … and make the final engineering acceptance decision", and said not to describe automated
testing as personal user acceptance. This report keeps the two apart.

## What was executed by the agent (2026-11-30, on `release-closure` after PRs #1–#3 were merged)

Environment: Linux x86_64 cloud container, Python 3.11.15, Node 22, Chromium (Playwright 1.63), real
solc and Slither 0.11.6, strict sandbox with all required Linux controls enforced.

| `docs/UAT.md` step | How it was executed | Result |
|---|---|---|
| UAT-01 start | Every e2e test starts a real server and waits for the strict-mode badge | PASS |
| UAT-02 navigation | Unit test "navigates between pages and marks the current one" | PASS |
| UAT-03 workspace | Unit scan-page tests | PASS |
| UAT-04, 06, 07 valid scan, completion, findings | e2e "a vulnerable contract shows the finding…" (level High, Missing Recovery 1, FL-MR-001, "What to change") | PASS |
| UAT-05 invalid input | e2e import rejection, e2e 3,001 lines blocked before sending; unit wrong extension; `tests/test_review_round_r3.py` (NO_CONTRACT, `.SOL`) | PASS |
| UAT-08 details | Unit result-page tests (evidence, detector, rule version) | PASS |
| UAT-09 retrieval | e2e reload; `test_results_survive_a_restart` | PASS (no history list exists in 1.0.0) |
| UAT-10 reports | e2e PDF, Markdown, JSON downloads match the result; `privacy.spec.ts` marker absent from all | PASS |
| UAT-11 sandbox status | Unit sandbox panel tests | PASS |
| UAT-12 errors | e2e compile failure (no level); unit network failure with start advice | PASS |
| UAT-13 clean wording | e2e "a clean contract is 'None found', never 'safe'" | PASS |
| UAT-14 phone width | e2e `responsive.spec.ts` (Pixel 7): no sideways scroll, axe clean | PASS |
| UAT-15 keyboard and accessibility | e2e full keyboard scan and PDF download with focus-outline checks; axe WCAG 2.1 A/AA on every page, desktop and phone | PASS |
| UAT-16 reduced motion | e2e "reduced motion turns off the result animation…" | PASS |
| UAT-17 usefulness | Not automatable | NOT TESTED (owner judgement) |

Run totals: Python 304 passed, 2 skipped (macOS-only `sandbox-exec` tests); frontend unit 43 passed;
end-to-end 13 passed; production build succeeded; `npm audit` 0 vulnerabilities; `pip-audit` no known
vulnerabilities after updating the venv's installer tooling. CI evidence for the merged release is in
`RELEASE_READINESS_REPORT.md`.

## Technical acceptance decision

**Accepted for local use on a trusted machine**, by the release agent under the owner's delegation.
Basis: every automatable UAT step passed against a real server; all gates passed; no open Critical or
Important finding. This is an engineering decision, not the owner's experience of the product.

## Owner acceptance

Not recorded. Run `docs/UAT.md` (about 30 minutes) and fill in the acceptance record. Until then the
release notes and completion report state that hands-on user acceptance has not been done.
