import json

from flare.engine import parse_worker_output, _finding


def test_normal_output_is_parsed():
    out = "noise line\n" + json.dumps({"ok": True, "slither_version": "0.11.6", "detectors": []})
    assert parse_worker_output(out)["ok"] is True


def test_empty_output_is_a_failure_not_a_success():
    p = parse_worker_output("")
    assert p["ok"] is False and p["code"] == "ANALYZER_FAILED"


def test_malformed_output_is_a_failure():
    assert parse_worker_output("{not json")["ok"] is False


def test_truncated_output_is_a_failure():
    full = json.dumps({"ok": True, "slither_version": "0.11.6", "detectors": [{"check": "locked-ether"}]})
    assert parse_worker_output(full[:-7])["ok"] is False


def test_output_without_required_keys_is_a_failure():
    assert parse_worker_output(json.dumps({"ok": True}))["ok"] is False
    assert parse_worker_output(json.dumps([1, 2]))["ok"] is False


def test_detector_entry_without_check_is_dropped_not_crashing():
    p = parse_worker_output(json.dumps({"ok": True, "slither_version": "1", "detectors": [{"impact": "High"}, {"check": "locked-ether"}]}))
    assert [d["check"] for d in p["detectors"]] == ["locked-ether"]
