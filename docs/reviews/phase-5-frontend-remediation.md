# Phase 5 gate minors and the release-check defect: fixes (builder log)

Fixed on `phase-6-release`, so the Phase 6 gate reviews them. Each fix has a test that failed first.

| Item | Fix | Test |
|---|---|---|
| Release-check: every scan failed `UNSUPPORTED_COMPILER` when compilers were installed with the venv activated and FLARE ran without activation (solc-select keys its directory on `VIRTUAL_ENV`) | `flare/compiler.py` uses the venv's own directory whenever it runs inside a venv | `tests/test_compiler_location.py` |
| M-1 corrupt `metrics.json` reported as absent | `BENCHMARK_INVALID` (500) naming the run | `tests/test_phase5_api.py::test_benchmark_with_damaged_metrics_says_so` (4 cases) |
| M-2 wrong-shaped `metrics.json` served and could blank the page | Shape validated before serving; same error | same test |
| M-3 `/ui/%00` gave 500 | 404 | `test_ui_null_byte_is_not_found_not_a_server_error` |
| M-4 complete scan without a level rendered "None found" | Renders "Level not reported" | `frontend/tests/pages.test.tsx` "a complete scan without a level never shows 'None found'" |
| M-5 axe ran on desktop only | axe also runs at phone width; it found a real issue (scrollable benchmark table not keyboard-focusable), fixed with a focusable labelled region | `frontend/e2e/responsive.spec.ts` |
| M-6 no CORP or Permissions-Policy | Both sent on every response | `test_security_headers_on_every_response` |
