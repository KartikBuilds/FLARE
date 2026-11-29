import pytest

from tests.helpers import findings_for

pytestmark = pytest.mark.slither
DETECTOR = "flare-delegatecall-only-exit"


@pytest.mark.parametrize("fixture", ["ld_pos_constant.sol","ld_pos_ctor_only.sol"])
def test_positive_fixture_is_flagged(fixture):
    found = [f for f in findings_for(fixture) if f.detector == DETECTOR]
    assert found, f"{DETECTOR} did not flag {fixture}"
    f = found[0]
    assert f.rule_id == "FL-LD-001" and f.line_start and f.recommendation and f.evidence


@pytest.mark.parametrize("fixture", ["ld_neg_replaceable.sol","ld_neg_nonpayable.sol","ld_neg_direct_exit.sol","ld_neg_param_target.sol"])
def test_negative_fixture_is_not_flagged(fixture):
    assert DETECTOR not in {f.detector for f in findings_for(fixture)}
