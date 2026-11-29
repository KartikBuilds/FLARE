# User acceptance test (FLARE 1.0.0)

**For the owner to run personally.** Automated tests cover the same steps (see the last column and
`docs/project-closure/UAT_COMPLETION_REPORT.md`), but they are not user acceptance: only you can judge
whether the wording is clear and the results are useful.

**Before you start:** follow `docs/RUNNING.md` on the machine you will use (install, compilers,
`npm ci && npm run build` in `frontend/`), then start the server:

```bash
uvicorn --factory flare.api:create_app --host 127.0.0.1 --port 8000
```

Fixtures are in `tests/fixtures/`. Record each result as PASS, FAIL or BLOCKED. Evidence can be a
screenshot file name or a short note.

| ID | Objective | Preconditions | Steps | Expected result | Actual result | PASS / FAIL / BLOCKED | Evidence | Owner comments | Automated by |
|---|---|---|---|---|---|---|---|---|---|
| UAT-01 | Application starts | Server command above | Open `http://127.0.0.1:8000/ui/` | Page loads; header badge says "Sandbox strict: all required controls on". If it says scans are refused, it names the missing control | | | | | every e2e test |
| UAT-02 | Navigation | UAT-01 | Click Scan, Recommendations, Benchmark, About and privacy | Each page opens; the current page is underlined; browser Back works | | | | | unit "navigates between pages" |
| UAT-03 | Analysis workspace | UAT-01 | Look at the Scan page | File name box, upload control, source editor with line and byte counter, Run scan button, privacy note | | | | | unit scan-page tests |
| UAT-04 | Valid submission | UAT-03 | Upload `locked_ether.sol`, press Run scan | "Scanning…" with elapsed seconds, then the result page | | | | | e2e "a vulnerable contract shows the finding…" |
| UAT-05 | Invalid input | UAT-03 | (a) paste a file with `import "./X.sol";` (b) paste 3,001 lines (c) name it `a.txt` (d) paste only `pragma solidity ^0.8.0;` | (a) UNRESOLVED_IMPORT with advice to flatten (b) blocked before sending, limit stated (c) "must end in .sol" (d) NO_CONTRACT | | | | | e2e input tests; unit limit tests; `tests/test_review_round_r3.py` |
| UAT-06 | Real scan completes | UAT-04 | Note the result header | "Scan complete · solc 0.8.x · time"; overall level High | | | | | e2e |
| UAT-07 | Findings presentation | UAT-06 | Look at the five compartments and the findings list | Missing Recovery shows 1 (High), others "nothing found"; FL-MR-001 listed with lines and "What to change" | | | | | e2e |
| UAT-08 | Finding details | UAT-07 | Open "Evidence and detector" | Detector, confidence, rule version and research evidence shown; link to all rules works | | | | | unit result tests |
| UAT-09 | Retrieving a past result | UAT-06 | Copy the page address, close the tab, reopen the address; also restart the server and reopen it | The same result loads from the server both times. There is no list of past scans in 1.0.0 | | | | | e2e reload; `tests/test_api_scan.py::test_results_survive_a_restart` |
| UAT-10 | Reports | UAT-06 | Press Download PDF, Download Markdown, Download JSON and open each | Each names FL-MR-001, carries the "not an audit" disclaimer and contains no source code | | | | | e2e downloads; `frontend/e2e/privacy.spec.ts` |
| UAT-11 | Sandbox status | UAT-06 | Read "Sandbox on this machine" | Each control shows enforced / required; the text says it is checked now, not stored | | | | | unit sandbox tests |
| UAT-12 | Error handling | UAT-03 | (a) scan `does_not_compile.sol` (b) stop the server and press Run scan | (a) "Failed: no result", compile explanation, no level (b) "The server could not be reached" with how to start it | | | | | e2e failed scan; unit network failure |
| UAT-13 | Clean contract wording | UAT-03 | Scan `safe_vault.sol` | "None found" and "not a guarantee it is safe"; never "safe" as a verdict | | | | | e2e clean contract |
| UAT-14 | Phone width | UAT-01 | Narrow the window to phone width (or open on a phone on the same machine's browser) and repeat UAT-04 | Nothing scrolls sideways; categories stack; buttons usable | | | | | e2e `responsive.spec.ts` (Pixel 7) |
| UAT-15 | Keyboard and accessibility | UAT-01 | Use only Tab, Shift+Tab and Enter to run UAT-04 and UAT-10 | Skip link first; every control reachable; focus outline always visible | | | | | e2e keyboard test; axe WCAG 2.1 AA on all pages |
| UAT-16 | Reduced motion | OS setting "reduce motion" on | Run UAT-04 | Result appears without the compartment fill animation; spinner does not spin | | | | | e2e "reduced motion…" |
| UAT-17 | Usefulness (judgement) | UAT-04 to UAT-13 | Read the result as a developer would | You understand where funds could get stuck and what to change | | | | | not automatable |

## Owner acceptance record

- Date:
- Machine and OS:
- Browser:
- Tests passed / failed / blocked:
- Problems found:
- Accepted for local use (yes / no):
- Name:
