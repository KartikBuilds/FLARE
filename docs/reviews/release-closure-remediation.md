# Release-closure gate round 1: fixes (builder log)

Round 1 (`release-closure-gate.md`, Sonnet): FAIL, 1 Important, 7 Minor. Committed unedited.

| Finding | Fix | Evidence |
|---|---|---|
| I-1 contract names leaked labels into the blinded package | Contracts, libraries and interfaces renamed `Unit1…`; protocol and instructions state that function and variable names are kept | `tests/test_annotation_package.py` (fails with the old `package.py`, passes now); all 33 package files compile and analyse |
| M-1 `Host: 127.0.0.1:8795, evil.com` accepted | Host must be one host with an optional numeric port | `tests/test_host_check.py::test_malformed_host_headers_are_refused` (RED then GREEN) |
| M-2 free-function-only file rejected | Intended (nothing for the detectors to analyse); no change | — |
| M-3 two Mythril runs hit the timeout | Stated in ANALYSER_COMPARISON.md with times from `run.json` | — |
| M-4 MAIAN figure covered three properties | Wording corrected | — |
| M-5 COMPLETE before evidence existed | Statuses now conditional on the PR #4 gate and post-merge CI | — |
| M-6 R-11 build-backend text stale | Now `setuptools==84.2.1` | — |
| M-7 design token table broken/stale | Rebuilt for the official palette, light and dark | — |
- N-1 fixed (R-11 text), N-3 fixed (blank lines). N-2 (`localhost:99999` accepted) left: the port is not used for any decision and an out-of-range port cannot reach a socket.
