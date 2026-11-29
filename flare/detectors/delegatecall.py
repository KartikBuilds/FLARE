"""P1: value held behind delegatecall to code the holder cannot replace (research/patterns.md#P1)."""

from slither.core.declarations import Contract
from slither.detectors.abstract_detector import AbstractDetector, DetectorClassification
from slither.slithir.variables import Constant
from slither.core.variables.state_variable import StateVariable

from flare.detectors.common import (
    NON_DELEGATE_KINDS, can_hold_eth, contract_exits, is_analyzable,
)


def _target_is_fixed(contract: Contract, target) -> bool:
    if isinstance(target, Constant):
        return True
    if not isinstance(target, StateVariable):
        return False  # a parameter or computed address: the caller chooses it
    if target.is_constant or target.is_immutable:
        return True
    for fn in contract.functions:
        if fn.is_implemented and not fn.is_constructor and not fn.is_constructor_variables:
            if target in fn.state_variables_written:
                return False  # contract code can replace the target
    return True


class DelegatecallOnlyExit(AbstractDetector):
    ARGUMENT = "flare-delegatecall-only-exit"
    HELP = "Contract holds ETH but its only logic is delegatecall to a fixed address"
    IMPACT = DetectorClassification.HIGH
    CONFIDENCE = DetectorClassification.MEDIUM
    WIKI = "https://github.com/KartikBuilds/FLARE/blob/main/research/patterns.md"
    WIKI_TITLE = "Funds behind a fixed delegatecall target"
    WIKI_DESCRIPTION = (
        "The contract can receive ETH and has no direct way to send it. Every route goes through "
        "delegatecall to an address that cannot be replaced, so the funds depend entirely on code elsewhere."
    )
    WIKI_EXPLOIT_SCENARIO = "The 2017 Parity wallets held ETH behind a shared library; when the library was destroyed the funds were stuck."
    WIKI_RECOMMENDATION = "Add a direct withdrawal path or a replaceable, access-controlled target."

    def _detect(self):
        results = []
        for contract in self.compilation_unit.contracts_derived:
            if not is_analyzable(contract) or not can_hold_eth(contract):
                continue
            exits = contract_exits(contract)
            if any(e.kind in NON_DELEGATE_KINDS for e in exits):
                continue
            delegates = [e for e in exits if e.kind == "delegatecall"]
            if not delegates:
                continue
            if not all(_target_is_fixed(contract, e.ir.destination) for e in delegates):
                continue
            results.append(self.generate_result(
                ["ETH in ", contract, " is only reachable through delegatecall to a fixed target at ", delegates[0].node, "\n"]))
        return results
