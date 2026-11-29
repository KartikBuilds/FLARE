"""Cap on concurrent scans. Rejects instead of queueing so a flood cannot pile up work."""

import threading
from contextlib import contextmanager

from flare.errors import FlareError


class ScanLimiter:
    def __init__(self, max_concurrent: int) -> None:
        self._slots = threading.BoundedSemaphore(max_concurrent)

    @contextmanager
    def slot(self):
        if not self._slots.acquire(blocking=False):
            raise FlareError("BUSY", "Too many scans are running. Try again shortly.")
        try:
            yield
        finally:
            self._slots.release()
