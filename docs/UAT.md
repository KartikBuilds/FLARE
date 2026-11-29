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

| Step | Automated by |
|---|---|
| 1 | `frontend/tests/pages.test.tsx` "app shell" (badge states); every e2e test waits for the strict badge |
| 2–4 | e2e "a vulnerable contract shows the finding, and every report download matches it" (level, compartment, rule, "What to change", three downloads, reload) |
| 5 | e2e "a clean contract is 'None found', never 'safe'" |
| 6 | e2e "source that does not compile is a failed scan with no level" |
| 7 | e2e "server-side input rejection is explained" |
| 8 | e2e "oversized source is blocked before upload" |
| 9 | unit "explains that the server cannot be reached" (message and how to start the server) |
| 10 | e2e "benchmark page shows exactly the generated metrics" (recall, counts, 95% interval, caveats) |
| 11 | e2e "recommendations list every rule the server knows" |
| 12 | e2e "the About page states what is checked, not checked, stored, and the approved use" |
| 13 | e2e "keyboard users can run a scan and download the report with visible focus" (skip link, form, scan, PDF download; focus outline checked). The source is filled in one step rather than typed key by key |
| 14 | e2e `responsive.spec.ts` on a Pixel 7 profile (no sideways scroll, axe checks) |

Automated tests show the software does what this script says. They are not user acceptance: they
cannot judge whether the wording is clear or the results useful to you.

## Owner acceptance record

User acceptance is the owner's judgement and has not been recorded. To record it, run the script,
then fill in:

- Date:
- Machine and OS:
- Steps passed:
- Problems found:
- Accepted for release (yes/no):
- Name:
