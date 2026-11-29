# Gate review round 3: phase-2-4-closure (different-model confirmation)

Branch `phase-2-4-closure`, head `4aa910f`, target `main` at `9ae9bc8`. Reviewer model: Claude Sonnet 5.5.
Date: 2026-11-30. Review only; no code was edited.

## Purpose

Phases 1-4 were built on Claude Opus. Both rounds of the earlier gate review
(`docs/reviews/phase-2-4-closure-gate.md`) also ran on Opus, so the project rule "builder and
reviewer run on different models" (CLAUDE.md, docs/process/departments.md) was not met. This is an
independent confirmation on a different model. It was done from the code and from live probes, not
from the earlier review's conclusions. This file is named `-gate-r3-sonnet.md`, so the CI merge-gate
(`scripts/check_gate.py`, which reads only `docs/reviews/<branch>-gate.md`) does not read it; see M-5.

## Method and evidence

All commands ran from a detached worktree at `origin/phase-2-4-closure` (`4aa910f`), with the shared
venv. `flare` was confirmed to import from the worktree.

- Full suite: `python -m pytest -q` -> `273 passed, 2 skipped, 1 warning in 44.67s`. The skips are the
  two macOS-only tests (`tests/test_sandbox.py:113,118`), as the completion report says.
- Real server: `uvicorn --factory flare.api:create_app --host 127.0.0.1 --port 8796`, `FLARE_DB_PATH=/tmp/r3/flare.db`.
  `/health` reported all six Linux-required controls enforced (network, memory, CPU, file size, env allow-list, group kill).
- Two further servers on 8797 and 8798 with `sandbox.network_isolation_available` replaced by a function
  returning False (one strict, one `FLARE_SANDBOX_MODE=permissive`), to simulate a missing control.
- Probe scripts were written under `/tmp/r3/` (not in the repository).

## Results by focus area

### 1. Failed, incomplete or refused scan never yields a level or a clean result: HELD
Real HTTP, real compiler and Slither:

| Input | HTTP | status | overall_level | error.code |
|---|---|---|---|---|
| clean contract | 200 | complete | None found | none |
| lock contract (deposit, no withdraw) | 200 | complete | High | FL-MR-001 found |
| type error / undeclared identifier / syntax error, solc 0.8, 0.5, 0.4 | 200 | failed | null | COMPILE_FAILED |
| pragma `^0.3.0` | 200 | failed | null | UNSUPPORTED_COMPILER |
| 1 s timeout, 1,203-line contract (`run_scan_source`) | n/a | incomplete | None (null) | TIMEOUT, 0 findings |
| 64 MB memory limit, same contract | n/a | failed | None (null) | ANALYZER_FAILED ("does not mean the source is invalid"), not COMPILE_FAILED |
| strict mode, network isolation missing | 503 | none stored | n/a | SANDBOX_UNAVAILABLE; DB row count 0 |
| 8 simultaneous scans, limit 2 | 6 x 429 BUSY, 2 x 200 | 429s not stored | | |

`ScanResult.overall_level()` (`flare/models.py:67`) returns None unless status is `complete`;
`parse_worker_output` (`flare/engine.py:51`) treats missing, unparseable or incomplete worker output as
failure; the worker refuses to report success if a mapped detector is missing (`flare/worker.py:128`).
The report for a failed scan says "does not mean the contract is safe" (`flare/report.py:38`).
I found no path from a failed, incomplete or refused scan to a level.

A pragma-only file (`pragma solidity ^0.8.20;` and nothing else) returns `complete / None found`.
The analysis did run, and the disclaimer is attached, so this is not a defect; I note it for the owner (M-6).

### 2. Submitted source in DB, logs, responses, reports, errors: HELD
Markers placed in a comment (`ZQMARKERCOMMENT9137`), a string literal (`ZQMARKERSTRING5528`) and an
identifier (`ZQMARKERIDENT7741`) in ten cases: clean, type error, undeclared identifier, syntax error,
old solc 0.4 and 0.5 errors, unsupported pragma, a literal containing `TypeError:`, import, no pragma.
- Responses to `POST /scan`, `GET /results/{id}`, `/report` (md and json): no marker anywhere.
- Compile errors come out as fixed labels plus a line number (`Type mismatch (line 3)`, `Undeclared identifier (line 3)`).
- Server log (`/tmp/r3/server.log`, all three server logs) and SQLite file (`grep -l ZQMARKER /tmp/r3/*.log /tmp/r3/*.db`): no match.
- CLI text and JSON, with stdout and stderr captured separately for the compile-error file: 0 matches.
- The 500 path logs only the exception type (`unhandled error type=OSError`).
- DB file mode 600, as documented. Stored `where` holds contract and function identifiers only, as documented.
- `source_name` (caller-supplied file name) is stored and echoed. This is documented and not source text.

### 3. Sandbox: HELD
- Strict mode refuses when a control is missing: 503 `SANDBOX_UNAVAILABLE` naming `network_isolation`, nothing stored.
  Permissive mode runs the scan and lists the gap in `warnings` (`/health` and the scan response).
- Applied to a real worker through `run_worker` (the call `engine.py:110` makes): interfaces `['lo']` only,
  `create_connection(('1.1.1.1',53))` fails, environment contains only `HOME LC_CTYPE PATH PYTHONDONTWRITEBYTECODE PYTHONPATH TMPDIR`,
  `RLIMIT_AS` 2 GiB, `RLIMIT_CPU` 35/36, `RLIMIT_FSIZE` 50 MiB, own session, `HOME` is the work directory.
- Timeout kills the process group; no `flare.worker` process remained afterwards.
- `tests/test_strict_mode.py::test_strict_refuses_when_a_required_control_is_missing` is parametrised over platforms and controls and passes.
  I simulated only the network control myself against a live server.

### 4. Input boundaries: HELD, with Minor findings below
- 3,000 lines accepted, 3,001 -> 413 `TOO_MANY_LINES`; CRLF-only and CR-only 3,001-line files also 413.
- 500,000 bytes accepted, 500,001 -> 413 `FILE_TOO_LARGE`; 250,043 characters (500,043 bytes, multibyte) -> 413.
- Body over 2x+4 KB -> 413; a 3 MB chunked body without Content-Length -> 413 (`The file exceeds 500,000 bytes`).
- Lone surrogate -> 422 `INVALID_SOURCE`; NUL -> 422; BOM accepted; blank -> 422 `EMPTY_SOURCE`.
- Names: `../A.sol`, `a/b.sol`, `a\b.sol`, empty, newline, 256 and 257 ASCII characters rejected; `A.txt` -> `UNSUPPORTED_FILE_TYPE`;
  `$(id).sol`, `-rf.sol`, `a;b.sol`, `*.sol`, quotes accepted and scanned normally (no shell involved: the worker is started with an argument list).
- Null name, integer source, non-JSON -> 422 `VALIDATION_ERROR`, input not echoed.
- Pathological pragmas (24 KB, 36 KB, 5 KB of `^`, huge version number): handled in at most 0.5 s.
- Import detection: comments, strings, `{`, `*`, CRLF, unterminated string all rejected as `UNRESOLVED_IMPORT`; one bypass, see M-1.

### 5. Concurrency and 429: HELD
Evidence in the table above. `/health` stayed 200 during the flood. The limiter rejects instead of queueing (`flare/limits.py`).

### 6. Dependency pins: HELD
`pyproject.toml`: slither-analyzer, crytic-compile, solc-select, semantic_version, fastapi, uvicorn, pydantic, pytest, httpx,
and the build backend (`setuptools==84.2.1`) are all `==`.

### 7. Diff versus main: HELD
`git diff --stat origin/main origin/phase-2-4-closure`: 204 files, +11,844 / -5. `git diff --diff-filter=D` lists no deleted file.
The five removed lines are all in `README.md` and are rewrites of the risk-score lines for SD-01 (each re-added with a deferral
marker); `--numstat` shows README as the only file with deletions. Everything else is an addition (main holds only `README.md`, verified with `git ls-tree`). `.claude/hooks/guard.py` and the merge-gate CI job read as described in CLAUDE.md.

## Findings

### Critical
None.

### Important
None.

### Minor

**M-1. A bare carriage return hides an `import` from FLARE's import check.**
`flare/source.py:18-25`: the line-comment pattern is `//[^\n]*`, so `\r` does not end a comment, but solc treats `\r` as a line terminator.
Input: `pragma solidity ^0.8.20;\n// x\rimport "/tmp/r3imp-pbx78nwd/Lib.sol";\ncontract C is Lib {}\n`.
FLARE accepted it (`validate_text` passes) and solc parsed the import: running solc 0.8.39 directly gives
`Error: Source "/tmp/r3imp-.../Lib.sol" not found: File outside of allowed directories`. Through the API the result was
`failed / COMPILE_FAILED / "Compiler error (line 2)"`. The README rule "imports rejected" is therefore not airtight.
Impact is contained: solc only reads inside the private work directory, so a library file outside it was not loaded
(verified with a real `Lib.sol` in `/tmp`). Failure is closed. Not verified: whether an import of a file inside the work directory
could change a result (the directory holds only the submitted file and `.worker-stdout`). Suggested fix: treat `\r` as a line end in `_STRIP`.

**M-2. A file name within 255 characters but over 255 bytes returns 500.**
`flare/api.py:114` counts characters; the filesystem limit is bytes. Input: name `"é"*126 + ".sol"` (130 characters, 256 bytes).
Result: 500 `INTERNAL_ERROR`, log line `unhandled error type=OSError`, nothing stored, no source leaked.
Fails closed, but a legitimate-looking name causes a server error. Suggested fix: limit the UTF-8 byte length.

**M-3. `.SOL` is accepted by name validation but the scan fails.**
`flare/api.py:117` lowercases the extension; the name `a.SOL` returned `failed / ANALYZER_FAILED` ("failed before the compiler reported
any error, possibly because a resource limit was reached"). Fails closed. The message is misleading and `docs/api/CONTRACT.md` says
names must end in `.sol`. Suggested fix: reject or normalise upper-case extensions.

**M-4. Stale statement in `PHASE_COMPLETION_REPORT.md` ("Deferred requirements").**
It lists "Dependency pinning of the build backend (`setuptools>=68`, build-time only)" as deferred, but `pyproject.toml:2` pins
`setuptools==84.2.1`. The code meets CLAUDE.md rule 4; the report understates it.

**M-5. The merge gate cannot enforce the different-model rule.**
`scripts/check_gate.py` checks only for a `Reviewer:` line and `Verdict: PASS` in `docs/reviews/<branch>-gate.md`, and does not compare
models. The existing gate file for this branch is the Opus review. This file records the confirmation, but CI does not read it.
The owner should decide whether to point the branch gate at this review or accept both. I did not edit the existing gate file.

**M-6. Contract-less input gets a "None found" level.**
A file containing only a `pragma` line completes with `overall_level: "None found"` and no findings. The analysis ran and the disclaimer
is included, so I do not count it as a defect; a "no contracts found" note would reduce the chance of it reading as reassurance.

## Declined to judge
- macOS behaviour (sandbox-exec, write restriction): no macOS host here. I rely on the CI logs, which I did not re-run.
- AppArmor profile semantics (`docs/security/apparmor/flare-unshare`): this container has no userns restriction.
- Detector accuracy, benchmark freeze integrity and `research/` content: outside the closure review's focus; I ran no benchmark and did not audit tuning history.
- The owner's written risk acceptances (`docs/security/RISK_ACCEPTANCE.md`) and SD-01 decision: quoted in the repository but not independently verifiable. I did not judge whether deferring the risk score is acceptable.
- Whether Slither silently skips unparseable constructs while reporting `complete`: no reproducer in my probes.
- Behaviour on shared, public or untrusted-source deployment: the documents state it is not approved, and I probed only the local scope.
- CI runs `46267887933` and `46267892606`: reported green by the requester; I did not open them.
- Code paths for GET-only routes beyond the three result endpoints, and long-running soak or memory growth of the server.

## Release quality rating
7.5/10. The principal safety properties held under live adversarial probing: no failed, incomplete or refused scan produced a level;
source markers in comments, literals and identifiers appeared in no response, report, log, database byte or CLI output, including compile-error
paths; strict mode refused and stored nothing; the worker really ran without network, with the allow-listed environment and limits; boundaries
behave exactly as documented; the diff is additive. Points are lost for one import-check bypass (contained by solc), two name-validation edge cases,
a stale report statement, and a merge gate that cannot verify the model rule.

Reviewer: qa-security-validation (claude-sonnet-5-5)
Verdict: PASS
