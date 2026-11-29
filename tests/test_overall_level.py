"""Boundary tests for the overall level as it is implemented today (DECISIONS D-11, SD-01).

These pin the existing severity-only rule. They are NOT tests of the README §9.5 numeric score, which
has no approved formula (docs/SPEC_DECISION_SD-01_RISK_SCORING.md).
"""
import pytest

from flare.models import Finding, ScanResult


def _result(status: str, severities: list[str]) -> ScanResult:
    findings = [Finding(detector="d", analyzer="a", category="State Transitions", severity=sev,
                        confidence="high", line_start=1, line_end=1, description="t")
                for sev in severities]
    return ScanResult(status=status, source_name="C.sol", source_sha256="0" * 64, size_bytes=1, line_count=1,
                      compiler="0.8.24", analyzers=[], findings=findings, error=None, not_checked=[])


@pytest.mark.parametrize("status", ["failed", "incomplete"])
def test_a_failed_or_incomplete_scan_never_gets_a_level(status):
    assert _result(status, ["High"]).overall_level() is None


def test_complete_scan_without_findings_is_none_found():
    assert _result("complete", []).overall_level() == "None found"


@pytest.mark.parametrize("severities, expected", [
    (["Medium"], "Medium"),
    (["High"], "High"),
    (["Medium", "High"], "High"),
    (["High", "Medium", "Medium"], "High"),
])
def test_level_is_the_highest_severity_present(severities, expected):
    assert _result("complete", severities).overall_level() == expected
