from pathlib import Path

from flare.engine import run_scan

DET = Path(__file__).parent / "fixtures" / "detectors"


def findings_for(name: str):
    """Run the real engine on a development fixture and return its classified findings."""
    result = run_scan(DET / name)
    assert result.status == "complete", result.error
    return result.findings
