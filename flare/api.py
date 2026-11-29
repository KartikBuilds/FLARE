"""HTTP API for FLARE (README §10.2–10.4). Phase 1: contract, validation, errors, logs.

Phase 1 does not run analysis. A valid source is accepted and answered with
ANALYSIS_NOT_CONNECTED, and an unknown scan returns SCAN_NOT_FOUND. No endpoint
returns sample or invented findings.
"""

import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from flare import __version__
from flare.config import Settings, load_settings
from flare.errors import FlareError
from flare.source import validate_text

log = logging.getLogger("flare.api")

_STATUS = {
    "FILE_TOO_LARGE": 413,
    "TOO_MANY_LINES": 413,
    "ANALYSIS_NOT_CONNECTED": 501,
    "SCAN_NOT_FOUND": 404,
}
_MAX_NAME_LENGTH = 255


class ScanRequest(BaseModel):
    name: str = "Contract.sol"
    source: str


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
    if not name or len(name) > _MAX_NAME_LENGTH or "/" in name or "\\" in name:
        raise FlareError("INVALID_FILE_NAME", "The file name must be a plain name without folders.")
    if not name.lower().endswith(".sol"):
        raise FlareError("UNSUPPORTED_FILE_TYPE", "Only Solidity (.sol) files are supported.")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    logging.getLogger("flare").setLevel(settings.log_level)
    body_limit = settings.max_bytes * 2 + 4096
    app = FastAPI(title="FLARE API", version=__version__, redoc_url=None)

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

    @app.get("/")
    async def root():
        return {"name": "FLARE", "version": __version__, "docs": "/docs", "endpoints": ["/health", "/scan", "/results/{scan_id}"]}

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": __version__}

    @app.post("/scan")
    async def scan(payload: ScanRequest):
        _check_name(payload.name)
        try:
            raw = payload.source.encode("utf-8")
        except UnicodeEncodeError:
            raise FlareError("INVALID_SOURCE", "The source is not valid UTF-8 text.") from None
        validate_text(payload.name, raw, max_bytes=settings.max_bytes, max_lines=settings.max_lines)
        raise FlareError(
            "ANALYSIS_NOT_CONNECTED",
            "The source is valid, but analysis is not connected to the API yet (Phase 4).",
        )

    @app.get("/results/{scan_id}")
    async def results(scan_id: str):
        try:
            uuid.UUID(scan_id)
        except ValueError:
            raise FlareError("INVALID_SCAN_ID", "The scan ID is not valid.") from None
        raise FlareError("SCAN_NOT_FOUND", "No stored result exists for this scan ID.")

    return app
