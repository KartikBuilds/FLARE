"""HTTP API for FLARE (README §10.2–10.4).

POST /scan validates, runs the real analyzer, stores the result (never the source) and returns it.
Input problems get an error envelope and are not stored. Every analyzed scan, including failed and
incomplete ones, is stored and returned with HTTP 200 and an explicit `status`. No endpoint returns
sample or invented findings.
"""

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from flare import sandbox
from flare import __version__
from flare.config import Settings, load_settings
from flare.errors import FlareError
from flare.report import to_json, to_markdown
from flare.service import ScanService

log = logging.getLogger("flare.api")

_STATUS = {
    "FILE_TOO_LARGE": 413,
    "TOO_MANY_LINES": 413,
    "BUSY": 429,
    "SANDBOX_UNAVAILABLE": 503,
    "SCAN_NOT_FOUND": 404,
}
_MAX_NAME_LENGTH = 255


class ScanRequest(BaseModel):
    name: str = "Contract.sol"
    source: str


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str


class ScanError(BaseModel):
    """The reason a scan is failed or incomplete, stored with the result."""
    code: str
    message: str


class ErrorEnvelope(BaseModel):
    """Every error response has this shape (docs/api/CONTRACT.md)."""
    error: ErrorBody


class ScanRecord(BaseModel):
    """A stored scan result. Fields mirror docs/api/CONTRACT.md; the source text is never part of it."""
    model_config = ConfigDict(extra="allow")
    scan_id: str
    created_at: str
    status: str = Field(description="complete | failed | incomplete")
    source_name: str
    source_sha256: str | None = None
    size_bytes: int | None = None
    line_count: int | None = None
    compiler: str | None = None
    analyzers: list[dict]
    findings: list[dict]
    unclassified: list[dict]
    not_checked: list[str]
    error: ScanError | None = None
    overall_level: str | None = Field(default=None, description="Highest classified severity; null unless complete")
    flare_version: str
    disclaimer: str
    sandbox: dict | None = Field(default=None, description="Controls enforced on the host that ran or served this result")


_ERRORS = {
    404: {"model": ErrorEnvelope, "description": "Unknown scan ID or path"},
    413: {"model": ErrorEnvelope, "description": "Input too large (bytes, lines or request body)"},
    422: {"model": ErrorEnvelope, "description": "Input rejected before analysis, or invalid ID or format"},
    429: {"model": ErrorEnvelope, "description": "Concurrent-scan limit reached; nothing stored"},
    503: {"model": ErrorEnvelope, "description": "Scan refused: a required sandbox control is not enforced on this host (strict mode); nothing analysed or stored"},
    500: {"model": ErrorEnvelope, "description": "Unexpected failure; generic message"},
}


def _envelope(status: int, code: str, message: str, request_id: str) -> JSONResponse:
    return JSONResponse(
        {"error": {"code": code, "message": message, "request_id": request_id}},
        status_code=status,
        headers={"X-Request-ID": request_id},
    )


def _log_request(request: Request, request_id: str, status: int, started: float) -> None:
    log.info(
        "request",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": status,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        },
    )


def _check_name(name: str) -> None:
    if (not name or len(name) > _MAX_NAME_LENGTH or "/" in name or "\\" in name
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in name)):
        raise FlareError("INVALID_FILE_NAME", "The file name must be a plain name without folders.")
    if not name.lower().endswith(".sol"):
        raise FlareError("UNSUPPORTED_FILE_TYPE", "Only Solidity (.sol) files are supported.")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    logging.getLogger("flare").setLevel(settings.log_level)
    body_limit = settings.max_bytes * 2 + 4096
    app = FastAPI(title="FLARE API", version=__version__, redoc_url=None)
    scans = ScanService(settings)

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        if request.method == "POST":
            declared = request.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > body_limit:
                _log_request(request, request_id, 413, started)
                return _envelope(413, "FILE_TOO_LARGE", "The request body exceeds the permitted size.", request_id)
        try:
            response = await call_next(request)
        except Exception as exc:
            # Log the exception type only: its message could carry input text.
            log.error(
                "unhandled error type=%s",
                type(exc).__name__,
                extra={"request_id": request_id, "method": request.method, "path": request.url.path, "status": 500},
            )
            return _envelope(500, "INTERNAL_ERROR", "An unexpected error occurred. Quote the request ID when reporting it.", request_id)
        response.headers["X-Request-ID"] = request_id
        _log_request(request, request_id, response.status_code, started)
        return response

    def _rid(request: Request) -> str:
        return getattr(request.state, "request_id", uuid.uuid4().hex)

    @app.exception_handler(FlareError)
    async def flare_error(request: Request, exc: FlareError):
        status = _STATUS.get(exc.code, 422)
        return _envelope(status, exc.code, exc.message, _rid(request))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # The validator's input is deliberately not echoed back.
        return _envelope(422, "VALIDATION_ERROR", "The request does not match the API contract.", _rid(request))

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
        return _envelope(exc.status_code, code, "The requested resource is not available.", _rid(request))

    @app.get("/", responses={200: {"description": "Service name, version and endpoints"}})
    async def root():
        return {"name": "FLARE", "version": __version__, "docs": "/docs", "endpoints": ["/health", "/scan", "/results/{scan_id}", "/results/{scan_id}/report"]}

    @app.get("/health", responses={200: {"description": "Liveness and version"}})
    async def health():
        return {"status": "ok", "version": __version__, "sandbox": sandbox.describe(settings.sandbox_mode)}

    @app.post("/scan", response_model=ScanRecord,
              responses={k: _ERRORS[k] for k in (413, 422, 429, 500, 503)})
    def scan(payload: ScanRequest):
        # A plain `def`: FastAPI runs it in a worker thread, so a scan never blocks the event loop.
        _check_name(payload.name)
        try:
            raw = payload.source.encode("utf-8")
        except UnicodeEncodeError:
            raise FlareError("INVALID_SOURCE", "The source is not valid UTF-8 text.") from None
        return {**scans.scan(payload.name, raw), "sandbox": sandbox.describe(settings.sandbox_mode)}

    def _stored(scan_id: str) -> dict:
        # Note: sandbox status is the status of the host serving this request, not a stored snapshot.
        try:
            uuid.UUID(scan_id)
        except ValueError:
            raise FlareError("INVALID_SCAN_ID", "The scan ID is not valid.") from None
        result = scans.get(scan_id)
        if result is None:
            raise FlareError("SCAN_NOT_FOUND", "No stored result exists for this scan ID.")
        return result

    @app.get("/results/{scan_id}", response_model=ScanRecord,
             responses={k: _ERRORS[k] for k in (404, 422, 500)})
    def results(scan_id: str):
        return {**_stored(scan_id), "sandbox": sandbox.describe(settings.sandbox_mode)}

    @app.get("/results/{scan_id}/report", responses={**{k: _ERRORS[k] for k in (404, 422, 500)}, 200: {
        "description": "Report generated from the stored result",
        "content": {"text/markdown": {}, "application/json": {}}}})
    def report(scan_id: str, format: str = "md"):
        result = _stored(scan_id)
        if format == "md":
            return PlainTextResponse(to_markdown(result), media_type="text/markdown; charset=utf-8")
        if format == "json":
            return PlainTextResponse(to_json(result), media_type="application/json")
        raise FlareError("INVALID_FORMAT", "The report format must be md or json.")

    return app
