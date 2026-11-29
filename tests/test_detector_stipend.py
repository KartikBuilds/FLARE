import pytest

from tests.helpers import findings_for

pytestmark = pytest.mark.slither
DETECTOR = "flare-fixed-stipend-payout"


@pytest.mark.parametrize("fixture", ["tl_pos_vault.sol"])
def test_positive_fixture_is_flagged(fixture):
    found = [f for f in findings_for(fixture) if f.detector == DETECTOR]
    assert found, f"{DETECTOR} did not flag {fixture}"
    f = found[0]
    assert f.rule_id == "FL-TL-001" and f.line_start and f.recommendation and f.evidence


@pytest.mark.parametrize("fixture", ["tl_neg_call.sol","tl_neg_setter.sol","tl_neg_no_eth_held.sol"])
def test_negative_fixture_is_not_flagged(fixture):
    assert DETECTOR not in {f.detector for f in findings_for(fixture)}
