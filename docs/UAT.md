# User acceptance test script

Run on the machine FLARE will be used on, after following docs/RUNNING.md. Each step says what to do
and what must happen. Fixtures are in `tests/fixtures/`.

| # | Do | Expect |
|---|---|---|
| 1 | Open `http://127.0.0.1:8000/ui/` | Header badge: "Sandbox strict: all required controls on". If it says scans are refused, fix the named control (RUNNING.md) before continuing |
| 2 | Upload `locked_ether.sol`, press Run scan | Within seconds: overall level High; the Missing Recovery compartment shows 1; finding FL-MR-001 with "What to change" |
| 3 | Press Download PDF, Download Markdown, Download JSON | Three files; each names FL-MR-001 and carries the "not an audit" disclaimer; none contains the source code |
| 4 | Reload the page | The same result comes back from the server |
| 5 | Paste `safe_vault.sol` and scan | "None found" and "not a guarantee it is safe"; never the word "safe" as a verdict |
| 6 | Paste `does_not_compile.sol` and scan | "Failed: no result", the compile explanation, and no level |
| 7 | Paste source with `import "./X.sol";` | Error UNRESOLVED_IMPORT with advice to flatten; nothing stored |
| 8 | Paste more than 3,000 lines | Blocked before sending, with the limit stated |
| 9 | Stop the server, press Run scan | "The server could not be reached" with how to start it |
| 10 | Open Benchmark | Run blind-1 with per-category recall, 95% interval and the caveats; figures equal `benchmark/results/blind-1/metrics.json` |
| 11 | Open Recommendations | Six rules grouped under the five categories, each with its research evidence |
| 12 | Open About and privacy | What is checked, not checked, what is stored, and the local-only approval |
| 13 | Use only the keyboard for steps 2–3 | Every control is reachable with Tab, focus is visible, the skip link works |
| 14 | Repeat step 2 on a phone-width window | Nothing scrolls sideways; categories stack |

## Automated coverage of this script

Steps 2–8 and 10–14 are automated in `frontend/e2e/*.spec.ts` against a real server (CI job `e2e`);
step 9 is covered by `frontend/tests/pages.test.tsx`. Automated tests show the software does what this
script says. They are not user acceptance.

## Owner acceptance record

User acceptance is the owner's judgement and has not been recorded. To record it, run the script,
then fill in:

- Date:
- Machine and OS:
- Steps passed:
- Problems found:
- Accepted for release (yes/no):
- Name:
