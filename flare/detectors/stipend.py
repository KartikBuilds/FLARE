"""P4: every ETH payout is a 2300-gas transfer or send, with no other route (research/patterns.md#P4)."""

from slither.core.declarations import Contract
from slither.core.solidity_types import ElementaryType
from slither.detectors.abstract_detector import AbstractDetector, DetectorClassification

from flare.detectors.common import (
    can_hold_eth, contract_exits, entry_functions, is_analyzable, reachable,
)


def _recipient_can_change(contract: Contract) -> bool:
    """True if any non-constructor code can reassign a plain `address` state variable."""
    for entry in entry_functions(contract):
        for fn in reachable(entry):
            for var in fn.state_variables_written:
                if isinstance(var.type, ElementaryType) and var.type.name == "address":
                    return True
    return False


class FixedStipendPayout(AbstractDetector):
    ARGUMENT = "flare-fixed-stipend-payout"
    HELP = "All ETH payouts use transfer/send with a fixed 2300 gas stipend"
    IMPACT = DetectorClassification.MEDIUM
    CONFIDENCE = DetectorClassification.MEDIUM
    WIKI = "https://github.com/KartikBuilds/FLARE/blob/main/research/patterns.md"
    WIKI_TITLE = "Only fixed-stipend ETH payouts"
    WIKI_DESCRIPTION = (
        "The contract holds ETH and every way of sending it out uses transfer or send, "
        "which forward 2300 gas. A recipient contract that needs more gas can never be paid."
    )
    WIKI_EXPLOIT_SCENARIO = "A depositor is a smart wallet whose receive() needs more than 2300 gas; release() always reverts."
    WIKI_RECOMMENDATION = "Pay with call{value:} and check the result, or add a way to change the recipient."

    def _detect(self):
        results = []
        for contract in self.compilation_unit.contracts_derived:
            if not is_analyzable(contract) or not can_hold_eth(contract):
                continue
            exits = contract_exits(contract)
            if not exits or {e.kind for e in exits} != {"stipend"}:
                continue
            if _recipient_can_change(contract):
                continue
            first = exits[0]
            results.append(self.generate_result(
                ["ETH can only be paid out with transfer/send in ", contract, " at ", first.node, "\n"]))
        return results
