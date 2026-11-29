# FLARE API contract (Phase 5)

Local-first. Bind to 127.0.0.1 only. Start: `uvicorn --factory flare.api:create_app --host 127.0.0.1 --port 8000`.

## Endpoints

| Method | Path | Behaviour |
|---|---|---|
| GET | `/` | Name, version, endpoint list |
| GET | `/health` | `{"status":"ok","version":...,"sandbox":{...}}`. `sandbox` is the live status of this host (see "Sandbox status"). |
| POST | `/scan` | Body `{"name": "Contract.sol", "source": "..."}`. Validates, analyzes with the real compiler and Slither, stores the result (never the source) and returns it. |
| GET | `/results/{scan_id}` | The stored result, identical to what `POST /scan` returned, including the `sandbox` field. `sandbox` describes the host serving this request, not necessarily the host that ran the original scan; it is not stored. |
| GET | `/results/{scan_id}/report?format=md\|json\|pdf` | Report generated from the stored result only. `md` is the default. `pdf` is an attachment with the same content as `md`. |
| GET | `/recommendations` | `{"categories": [five], "rules": [...]}`: the versioned rule catalogue (`flare/rules.py`) with each rule's recommendation, pattern and research evidence. |
| GET | `/benchmark` | `{"runs": [{"label", "blind", "metrics"}]}`: every `benchmark/results/<label>/metrics.json` the benchmark pipeline generated, served verbatim. 404 `BENCHMARK_UNAVAILABLE` when there are none. |
| GET | `/ui/` | The web interface (built with `npm run build` in `frontend/`). 404 `UI_NOT_BUILT` when it has not been built. |

Every response carries `Content-Security-Policy` (`default-src 'self'; script-src 'self'; ... frame-ancestors 'none'`; not on `/docs`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Resource-Policy: same-origin` and a `Permissions-Policy` that disables camera, microphone, geolocation, payment and USB.

## Scan outcomes

A scan is synchronous: when `POST /scan` returns, the scan is in its final state, so there are no intermediate statuses to poll. A scan interrupted by a server crash leaves nothing stored.

| Situation | HTTP | Body |
|---|---|---|
| Input rejected before analysis (size, lines, name, encoding, empty, no pragma, imports) | 413 / 422 | Error envelope. Nothing is stored. |
| Analysis finished | 200 | `status: "complete"`; `overall_level` is the highest classified severity, or `"None found"` |
| Source did not compile | 200 | `status: "failed"`, `error.code: "COMPILE_FAILED"`, no findings, `overall_level: null` |
| Compiler or analyzer could not run or crashed | 200 | `status: "failed"`, `error.code: "ANALYZER_FAILED"`, `overall_level: null` |
| Pragma needs a compiler that is not installed or not supported | 200 | `status: "failed"`, `error.code: "UNSUPPORTED_COMPILER"` with the instruction to run `python -m flare.compiler install`. Scans never download a compiler by default. |
| Analysis exceeded the time limit | 200 | `status: "incomplete"`, `error.code: "TIMEOUT"`, no findings, `overall_level: null` |
| Too many scans running | 429 | `BUSY` error envelope. Nothing is stored. |
| A required sandbox control is not enforced (strict mode, the default) | 503 | `SANDBOX_UNAVAILABLE` error envelope naming the missing controls. Nothing is analysed or stored. `FLARE_SANDBOX_MODE=permissive` allows the scan and discloses the gaps. |

A failed or incomplete scan is stored and retrievable. It never has findings or an overall level, so it cannot look like a clean result.

## Result fields

`scan_id`, `created_at`, `status`, `source_name`, `source_sha256`, `size_bytes`, `line_count`, `compiler`, `analyzers[]` (name, version, status, exit_code, duration_ms, command with the private path redacted), `findings[]` (rule_id, rule_version, category, secondary_category, severity, confidence, detector, analyzer, line_start, line_end, where, description, recommendation, evidence), `unclassified[]` (tool output matching no rule; never affects the level), `not_checked[]`, `error`, `overall_level`, `flare_version`, `disclaimer`. There is no numeric risk score (deferred).

## Errors

Every error uses one envelope, and the same `request_id` is in the `X-Request-ID` header:

```json
{"error": {"code": "UNRESOLVED_IMPORT", "message": "...", "request_id": "..."}}
```

| Code | Status | Cause |
|---|---|---|
| FILE_TOO_LARGE, TOO_MANY_LINES | 413 | Over 500,000 bytes or 3,000 lines (or request body over 2× limit + 4 KB) |
| UNSUPPORTED_FILE_TYPE | 422 | Name not ending in `.sol` |
| INVALID_FILE_NAME | 422 | Name has folders or is over 255 characters |
| INVALID_SOURCE, EMPTY_SOURCE, NO_PRAGMA, NO_CONTRACT, UNRESOLVED_IMPORT | 422 | Source checks (shared with the CLI). NO_CONTRACT: no contract, library or interface is declared. The name must end in lower-case `.sol` and be at most 255 UTF-8 bytes |
| VALIDATION_ERROR | 422 | Body does not match the contract; the input is not echoed |
| INVALID_SCAN_ID, INVALID_FORMAT | 422 | Scan ID is not a UUID; report format not `md`, `json` or `pdf` |
| BENCHMARK_UNAVAILABLE, UI_NOT_BUILT | 404 | No generated benchmark results; web interface not built |
| BENCHMARK_INVALID | 500 | A generated `metrics.json` is unreadable or not in the expected shape (names the run) |
| SCAN_NOT_FOUND, NOT_FOUND | 404 | Unknown result or path |
| BUSY | 429 | The concurrent-scan limit is reached |
| SANDBOX_UNAVAILABLE | 503 | Strict mode: a required sandbox control is not enforced on this host |
| INVALID_HOST | 400 | The `Host` header is not `127.0.0.1`, `localhost` or `[::1]` (DNS-rebinding protection, R-12) |
| INTERNAL_ERROR | 500 | Unexpected failure; message is generic |

Messages never contain submitted source.

## Configuration

Environment variables, validated at startup; an invalid value stops startup and names the variable.

| Variable | Range | Default |
|---|---|---|
| `FLARE_MAX_BYTES` | 1 to 500000 | 500000 |
| `FLARE_MAX_LINES` | 1 to 3000 | 3000 |
| `FLARE_SCAN_TIMEOUT_S` | 1 to 300 | 30 |
| `FLARE_MAX_MEMORY_MB` | 64 to 16384 | 2048 (Linux only) |
| `FLARE_MAX_CONCURRENT_SCANS` | 1 to 8 | 2 |
| `FLARE_DB_PATH` | a path | `~/.flare/flare.db` |
| `FLARE_LOG_LEVEL` | DEBUG, INFO, WARNING, ERROR | INFO |
| `FLARE_SANDBOX_MODE` | strict, permissive | strict |
| `FLARE_ALLOW_COMPILER_DOWNLOAD` | 1 to allow scan-time compiler downloads; anything else forbids them | unset (forbidden) |

## Compilers

The supported set is pinned in `flare/compiler.py` (0.4.26, 0.5.17, 0.6.12, 0.7.6, 0.8.24, 0.8.39). Install it with `python -m flare.compiler install`. A pragma that no installed compiler satisfies fails with `UNSUPPORTED_COMPILER`.

## Storage

SQLite, schema version 1 (`PRAGMA user_version`). Tables `scans`, `findings`, `unclassified_findings`. No column holds source text. Findings keep up to five contract and function identifiers from the source in `where` (to locate the finding); comments, string literals and statements are never stored. The directory is created with mode 0700 and the file with 0600. Stored: file name, SHA-256, size, line count, compiler, findings and run metadata.


## Sandbox status (`sandbox` field)

Returned by `GET /health`, `POST /scan` and `GET /results/{scan_id}`. It is computed live from host probes and is **not stored** with the scan: a retrieved result describes the host serving the request, not necessarily the original scan host. Reports (`/report`) are built from the stored record only and do not include it.

```json
{"platform": "linux", "mode": "strict", "scan_permitted": true,
 "controls": {"network_isolation": {"enforced": true, "required": true, "reason": "..."}, "...": {}},
 "unavailable": ["write_restriction"], "warnings": []}
```

- `controls.<name>.enforced` is true only if a probe on this host confirmed the control. `reason` for a false control says it did not apply to scans.
- `required` marks controls this platform must have. Linux requires environment allow-list, process-group kill, CPU limit, file-size limit, network isolation and memory limit. macOS requires the same except memory limit (not available on macOS), and also requires write restriction.
- `mode` is `strict` (default) or `permissive` (`FLARE_SANDBOX_MODE`). In strict mode a scan is refused with 503 `SANDBOX_UNAVAILABLE` when a required control is not enforced; nothing is analysed or stored. In permissive mode the scan runs and every missing required control is listed in `warnings`.
- `warnings` also lists optional controls that are not enforced (for example the macOS memory limit).
- `unavailable` lists every control not enforced, including those that do not exist on the platform (for example `write_restriction` on Linux).
