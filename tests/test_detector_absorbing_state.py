import pytest

from tests.helpers import findings_for

pytestmark = pytest.mark.slither
DETECTOR = "flare-absorbing-state"


@pytest.mark.parametrize("fixture", ["st_pos_enum.sol","st_pos_bool.sol"])
def test_positive_fixture_is_flagged(fixture):
    found = [f for f in findings_for(fixture) if f.detector == DETECTOR]
    assert found, f"{DETECTOR} did not flag {fixture}"
    f = found[0]
    assert f.rule_id == "FL-ST-001" and f.line_start and f.recommendation and f.evidence


@pytest.mark.parametrize("fixture", ["st_neg_exit_allowed.sol","st_neg_can_leave.sol","st_neg_ungated.sol","st_neg_payout_closes.sol"])
def test_negative_fixture_is_not_flagged(fixture):
    assert DETECTOR not in {f.detector for f in findings_for(fixture)}
