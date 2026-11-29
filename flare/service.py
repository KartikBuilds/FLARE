"""Scan orchestration: validate, limit concurrency, analyze, store, return the stored result."""

import json

from flare import sandbox
from flare.config import Settings
from flare.engine import run_scan_source
from flare.limits import ScanLimiter
from flare.source import validate_text
from flare.store import Store


class ScanService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.store = Store(settings.db_path)
        self.limiter = ScanLimiter(settings.max_concurrent_scans)

    def scan(self, name: str, raw: bytes) -> dict:
        """Raises FlareError for input problems (nothing stored) or BUSY. Otherwise stores and returns the result."""
        source = validate_text(name, raw, max_bytes=self.settings.max_bytes, max_lines=self.settings.max_lines)
        sandbox.enforce(self.settings.sandbox_mode)        # strict mode: refuse before anything is analysed or stored
        with self.limiter.slot():
            result = run_scan_source(source, timeout_s=self.settings.scan_timeout_s,
                                     memory_mb=self.settings.max_memory_mb)
        scan_id = self.store.save(json.loads(json.dumps(result.to_dict())))
        return self.store.get(scan_id)

    def get(self, scan_id: str) -> dict | None:
        return self.store.get(scan_id)
