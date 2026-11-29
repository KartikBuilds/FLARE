# FLARE API contract (Phase 1)

Local-first. Bind to 127.0.0.1 only. Start: `uvicorn --factory flare.api:create_app --host 127.0.0.1 --port 8000`.

## Endpoints

| Method | Path | Phase 1 behaviour |
|---|---|---|
| GET | `/` | Name, version, endpoint list |
| GET | `/health` | `{"status":"ok","version":...}` |
| POST | `/scan` | Validates `{"name": "Contract.sol", "source": "..."}`. Invalid input gets an error code. Valid input gets `501 ANALYSIS_NOT_CONNECTED`. No result is returned until Phase 4. |
| GET | `/results/{scan_id}` | `400`-class `INVALID_SCAN_ID` for a malformed ID; otherwise `404 SCAN_NOT_FOUND` until Phase 4 stores results |

Not registered in Phase 1: `/benchmark`, `/recommendations`, report endpoints. Each returns 404 rather than sample data.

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
| INVALID_SOURCE, EMPTY_SOURCE, NO_PRAGMA, UNRESOLVED_IMPORT | 422 | Source checks (shared with the CLI) |
| VALIDATION_ERROR | 422 | Body does not match the contract; the input is not echoed |
| INVALID_SCAN_ID | 422 | Scan ID is not a UUID |
| SCAN_NOT_FOUND, NOT_FOUND | 404 | Unknown result or path |
| ANALYSIS_NOT_CONNECTED | 501 | Valid source; analysis not wired yet (Phase 4) |
| INTERNAL_ERROR | 500 | Unexpected failure; message is generic |

Messages never contain submitted source.

## Configuration

Environment variables, validated at startup: `FLARE_MAX_BYTES` (1 to 500000), `FLARE_MAX_LINES` (1 to 3000), `FLARE_SCAN_TIMEOUT_S` (1 to 300, default 30), `FLARE_LOG_LEVEL` (DEBUG, INFO, WARNING, ERROR). Invalid values stop startup and name the variable.
