"""Phase 6: behaviour under a burst sized to local use (README §8 Phase 6, performance and load).

Twelve real scans arrive at once at a server that allows two at a time. Every request must end as a
complete result (200) or BUSY (429), the limit must actually refuse some of them, nothing crashes or
hangs, and only completed scans are stored.
"""

import sqlite3
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from flare.api import create_app
from flare.config import load_settings

pytestmark = pytest.mark.slither
SOURCE = (Path(__file__).parent / "fixtures" / "locked_ether.sol").read_text()


def test_burst_of_scans_is_served_or_refused_cleanly(tmp_path):
    db = tmp_path / "flare.db"
    client = TestClient(create_app(load_settings({"FLARE_DB_PATH": str(db), "FLARE_MAX_CONCURRENT_SCANS": "2"})))
    start = threading.Barrier(12)
    replies = []

    def one():
        start.wait()
        replies.append(client.post("/scan", json={"name": "Locked.sol", "source": SOURCE}))

    threads = [threading.Thread(target=one) for _ in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=300)
    assert all(not t.is_alive() for t in threads), "a request hung"

    codes = sorted(r.status_code for r in replies)
    assert set(codes) <= {200, 429}, codes
    assert codes.count(200) >= 2
    assert codes.count(429) >= 1, "the concurrency limit never refused a request"  # Phase 6 gate M-5
    for r in replies:
        if r.status_code == 200:
            assert r.json()["status"] == "complete" and r.json()["overall_level"] == "High"
        else:
            assert r.json()["error"]["code"] == "BUSY"
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM scans").fetchone()[0] == codes.count(200)

    # After the burst the server still answers normally.
    assert client.post("/scan", json={"name": "Locked.sol", "source": SOURCE}).status_code == 200
