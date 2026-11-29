import copy

from flare.report import to_json, to_markdown
from tests.test_store import RESULT


def stored(**over):
    r = copy.deepcopy(RESULT); r.update(scan_id="11111111-1111-1111-1111-111111111111", created_at="2026-11-29T00:00:00Z")
    r.update(over); return r


def test_markdown_contains_every_finding_with_traceability():
    md = to_markdown(stored())
    for needle in ("FL-MR-001", "Missing Recovery", "High", "lines 5-11", "Box.donate", "research/patterns.md#P6",
                   "locked-ether", "low-level-calls", "A.sol", "0.8.24", "slither 0.11.6"):
        assert needle in md
    assert RESULT["disclaimer"] in md


def test_markdown_lists_what_was_not_checked():
    md = to_markdown(stored())
    assert "Not checked" in md and "- x" in md and "- y" in md


def test_failed_scan_report_says_failed_and_gives_no_level():
    md = to_markdown(stored(status="failed", findings=[], unclassified=[], overall_level=None,
                            error={"code": "COMPILE_FAILED", "message": "The source did not compile."}))
    assert "failed" in md.lower() and "COMPILE_FAILED" in md
    assert "None found" not in md and "Overall level" not in md


def test_incomplete_scan_report_is_not_a_result():
    md = to_markdown(stored(status="incomplete", findings=[], overall_level=None,
                            error={"code": "TIMEOUT", "message": "t"}))
    assert "incomplete" in md.lower() and "does not mean" in md.lower()


def test_user_controlled_text_cannot_inject_markdown():
    md = to_markdown(stored(source_name="# x`|[a](http://evil)<b>.sol"))
    heading_lines = [l for l in md.splitlines() if l.startswith("#")]
    assert all(l.startswith(("# FLARE", "## ")) for l in heading_lines)
    assert "[a](http://evil)" not in md and "<b>" not in md


def test_json_report_equals_stored_result():
    import json
    r = stored()
    assert json.loads(to_json(r)) == r


def test_newline_in_name_cannot_start_a_heading():
    md = to_markdown(stored(source_name="a.sol\n# injected\n- x"))
    assert not [l for l in md.splitlines() if l.startswith("# injected")]
