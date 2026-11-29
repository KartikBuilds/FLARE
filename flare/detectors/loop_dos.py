"""P5: a payout loop over a growing list that reverts if one recipient fails (research/patterns.md#P5)."""

from slither.core.cfg.node import NodeType
from slither.core.declarations import Contract, Function
from slither.core.variables.state_variable import StateVariable
from slither.detectors.abstract_detector import AbstractDetector, DetectorClassification
from slither.slithir.operations import (
    InternalCall, Length, LowLevelCall, Send, Transfer, Unpack,
)

from flare.detectors.common import (
    NON_DELEGATE_KINDS, entry_functions, exits_in, is_analyzable, reachable, requires_in,
)


def _reverts_on_failure(ir, function: Function) -> bool:
    if isinstance(ir, Transfer):
        return True
    if isinstance(ir, (Send, LowLevelCall)):
        ok_vars = {ir.lvalue}
        for node in function.nodes:
            for other in node.irs:
                if isinstance(other, Unpack) and other.tuple == ir.lvalue and other.index == 0:
                    ok_vars.add(other.lvalue)
        for node in function.nodes:
            for call in requires_in(node):
                if any(arg in ok_vars for arg in call.arguments):
                    return True
    return False


def _walk(function: Function):
    """Return (arrays_in_loop_conditions, value_sends_in_loops, value_exits_outside_loops)."""
    arrays: set = set()
    in_loop: list = []
    outside: list = []
    visited: set = set()

    def walk(node, depth: int, owner: Function) -> None:
        if node is None or (node, depth > 0) in visited:
            return
        visited.add((node, depth > 0))
        if node.type == NodeType.STARTLOOP:
            depth += 1
        elif node.type == NodeType.ENDLOOP:
            depth -= 1
        if node.type == NodeType.IFLOOP:
            for ir in node.irs:
                if isinstance(ir, Length) and isinstance(ir.value, StateVariable):
                    arrays.add(ir.value)
        for ir in node.irs:
            if isinstance(ir, (Transfer, Send, LowLevelCall)):
                is_value = isinstance(ir, (Transfer, Send)) or (str(ir.function_name) == "call" and ir.call_value and ir.call_value != 0)
                if is_value and depth > 0 and _reverts_on_failure(ir, node.function):
                    in_loop.append(ir)
                elif is_value and depth == 0:
                    outside.append(ir)
            if isinstance(ir, InternalCall) and isinstance(ir.function, Function) and ir.function.is_implemented:
                walk(ir.function.entry_point, depth, ir.function)
        for son in node.sons:
            walk(son, depth, owner)

    walk(function.entry_point, 0, function)
    return arrays, in_loop, outside


def _array_is_bounded(contract: Contract, array) -> bool:
    for entry in entry_functions(contract):
        for fn in reachable(entry):
            if array in fn.state_variables_written:
                for node in fn.nodes:
                    if requires_in(node) and any(isinstance(ir, Length) and ir.value == array for ir in node.irs):
                        return True
    return False


def _array_can_grow(contract: Contract, array) -> bool:
    return any(array in fn.state_variables_written
               for entry in entry_functions(contract) for fn in reachable(entry))


def _has_pull_alternative(contract: Contract, skip: Function) -> bool:
    for entry in entry_functions(contract):
        if entry is skip:
            continue
        _, _, outside = _walk(entry)
        if outside:
            return True
    return False


class WithdrawLoopDos(AbstractDetector):
    ARGUMENT = "flare-withdraw-loop-dos"
    HELP = "A payout loops over a growing list and reverts if one recipient fails"
    IMPACT = DetectorClassification.HIGH
    CONFIDENCE = DetectorClassification.MEDIUM
    WIKI = "https://github.com/KartikBuilds/FLARE/blob/main/research/patterns.md"
    WIKI_TITLE = "Payout loop blocked by one recipient"
    WIKI_DESCRIPTION = (
        "A function pays every entry of a list that users can extend, and reverts when any single payment fails. "
        "One recipient that rejects ETH, or a list too long for one block, blocks everyone."
    )
    WIKI_EXPLOIT_SCENARIO = "An attacker joins with a contract that reverts on receive; every later payoutAll() reverts."
    WIKI_RECOMMENDATION = "Use pull payments, record failures and continue, or cap the list length."

    def _detect(self):
        results = []
        for contract in self.compilation_unit.contracts_derived:
            if not is_analyzable(contract):
                continue
            for entry in entry_functions(contract):
                arrays, in_loop, _ = _walk(entry)
                if not in_loop:
                    continue
                growing = [a for a in arrays if _array_can_grow(contract, a) and not _array_is_bounded(contract, a)]
                if not growing or _has_pull_alternative(contract, entry):
                    continue
                results.append(self.generate_result(
                    ["Payout loop in ", entry, " reverts on one failing recipient at ", in_loop[0].node, "\n"]))
        return results
