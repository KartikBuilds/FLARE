# Remediation log: Phase 1-4 gate review round 1 (builder-authored)

Review: `docs/reviews/phase-2-4-closure-gate.md` (qa-security-validation, Opus), round 1 verdict **FAIL** (0 Critical, 3 Important, 12 Minor), committed unedited in `bc8ac42`-series history. This log is written by the builder; it does not change the reviewer's verdict. A fresh independent review decides.

Each fix: test written first and seen failing (RED), then the code change (GREEN), then the full suite. Tests are in `tests/test_review_round_2_4.py` unless stated.

| Finding | Fix | Test (RED observed) |
|---|---|---|
| **I-1** memory exhaustion reported as COMPILE_FAILED (`flare/worker.py`) | `COMPILE_FAILED` only when the compiler reported an error. `MemoryError` anywhere in the exception chain, or a failure with no compiler error text, is `ANALYZER_FAILED` with "a resource limit was reached ... does not mean the source is invalid" | `test_i1_memory_exhaustion_is_not_reported_as_a_compile_error`: real scan of a valid 700-function contract at 96 MB; RED gave `COMPILE_FAILED` |
| **I-2** CLI permissive mode silent (`flare/cli.py`) | Every policy warning printed to stderr (`WARNING sandbox: ...`); `--format json` includes the `sandbox` object, as the API does | `test_i2_cli_permissive_mode_discloses_missing_required_controls[text,json]`; RED: empty stderr |
| **I-3** privacy statements understated stored data | Docs corrected (RUNNING.md, KNOWN_LIMITATIONS, CONTRACT.md, RISK_ACCEPTANCE R-10): findings store up to five contract/function identifiers from the source; comments, literals and statements are not stored. Behaviour unchanged (by design). **R-10 owner re-confirmation requested.** | `test_i3_stored_result_keeps_identifiers_but_not_comments_literals_or_statements` pins the actual behaviour (passed on creation: code was right, docs were wrong) |
| M-1 four controls hard-coded true | Each now has a host probe (`environment_allow_list_enforced`, `process_group_kill_enforced`, `cpu_limit_enforced`, `file_size_limit_enforced`) that runs a hostile child | `test_m1_basic_controls_are_reported_from_probes`; RED: missing functions |
| M-2 macOS flags ignored the wrapper canary | On macOS, network isolation and write restriction are reported only if the worker is actually wrapped (canary passed) | `test_m2_macos_flags_require_the_worker_wrapper_canary` (logic test, platform injected; macOS behaviour verified in CI) |
| M-3 NUL in file name gave 500 | Control characters rejected: 422 `INVALID_FILE_NAME` | `test_m3_control_characters_in_name_are_rejected_with_422`; RED: 500 |
| M-4 CLI exit-code collisions | `--timeout` must be finite and > 0 (usage error, exit 2); config error exits 2; unexpected internal error exits 2 with exception type only | `test_m4_*` (3 tests); RED observed |
| M-5 stale RUNNING.md commands | Clone URL, branch, `flare scan`, exit codes | doc |
| M-6 config table and OpenAPI | `FLARE_SANDBOX_MODE`, `FLARE_ALLOW_COMPILER_DOWNLOAD` documented; impossible 404 removed from POST /scan | `test_openapi_matches_documented_responses` pin updated |
| M-7 build backend not pinned | `setuptools==84.2.1` | CI install |
| M-8 AppArmor CI step could fail silently | `continue-on-error` removed from step 4c | `test_r06_ci_still_verifies_the_apparmor_profile` now checks the step |
| M-9 AppArmor profile breadth | R-06 residual corrected: any local user can create user namespaces through `unshare` | doc |
| M-10 no DB-failure test | Added | `test_m10_database_failure_after_analysis_is_a_clean_error` (passed on creation: behaviour was correct) |
| M-11 stale D-07 and report counts | D-07 updated; completion report counts updated | doc |
| M-12 weak "no sample findings" test | Not changed. The reviewer's 33/33 benchmark reproduction and input-dependent probes are the stronger evidence; recorded here | n/a |

Suite after remediation (Linux container, Python 3.11 and 3.13): see the completion report for the exact counts and CI run.
