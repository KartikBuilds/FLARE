"""The Phase 4 end-to-end workflow script must run for real and prove its own claims."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.slither


def test_phase4_smoke_runs_the_whole_workflow_against_a_live_server(tmp_path):
    p = subprocess.run([sys.executable, "-m", "scripts.phase4_smoke", "--db", str(tmp_path / "smoke.db")],
                       cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert p.returncode == 0, p.stdout + p.stderr
    summary = json.loads(p.stdout.strip().splitlines()[-1])
    assert summary["passed"] is True
    names = [c["name"] for c in summary["checks"]]
    assert names == ["health", "scan_known_positive", "stored_result_matches_response", "report_markdown",
                     "scan_clean_not_reported_safe", "source_not_stored", "malformed_input_rejected_not_stored",
                     "sandbox_status_recorded"]
    assert all(c["ok"] for c in summary["checks"])
    assert summary["platform"] == sys.platform
