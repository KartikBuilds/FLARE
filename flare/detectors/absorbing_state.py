"""P3: a state with funds, no withdrawal allowed in it, and no way out (research/patterns.md#P3).

Only `require`/`assert` guards of the forms `S == X`, `S != X`, `S` and `!S` are understood,
for enum and bool state variables. Any other guard is treated as "allows every state", so an
unrecognised condition can only hide a finding, never create one.
"""

from slither.core.declarations import Contract, Enum, Function
from slither.core.solidity_types import ElementaryType, UserDefinedType
from slither.detectors.abstract_detector import AbstractDetector, DetectorClassification
from slither.slithir.operations import Assignment, Binary, BinaryType, Member, Unary, UnaryType
from slither.slithir.variables import Constant

from flare.detectors.common import (
    NON_DELEGATE_KINDS, can_hold_eth, entry_functions, exits_in, is_analyzable, reachable, requires_in,
)


def _domain(var) -> list[str] | None:
    if isinstance(var.type, ElementaryType) and var.type.name == "bool":
        return ["true", "false"]
    if isinstance(var.type, UserDefinedType) and isinstance(var.type.type, Enum):
        return list(var.type.type.values)
    return None


def _members(node) -> dict:
    return {ir.lvalue: str(ir.variable_right.value) for ir in node.irs
            if isinstance(ir, Member) and isinstance(ir.variable_left, Enum)}


def _constant_value(value, members: dict):
    if isinstance(value, Constant):
        return str(value.value).lower()
    return members.get(value)


def _allowed(function: Function, var, domain: list[str]) -> set[str]:
    """Values of `var` in which `function` can run, from its own and its modifiers' guards."""
    allowed = set(domain)
    for fn in [function, *function.modifiers]:
        for node in fn.nodes:
            guards = requires_in(node)
            if not guards:
                continue
            members = _members(node)
            for guard in guards:
                cond = guard.arguments[0]
                if cond == var:
                    allowed &= {"true"}
                    continue
                for ir in node.irs:
                    if getattr(ir, "lvalue", None) is not cond:
                        continue
                    if isinstance(ir, Unary) and ir.type == UnaryType.BANG and var in ir.read:
                        allowed &= {"false"}
                    elif isinstance(ir, Binary) and ir.type in (BinaryType.EQUAL, BinaryType.NOT_EQUAL):
                        sides = (ir.variable_left, ir.variable_right)
                        if var in sides:
                            other = sides[1] if sides[0] == var else sides[0]
                            value = _constant_value(other, members)
                            if value in domain:
                                allowed &= {value} if ir.type == BinaryType.EQUAL else set(domain) - {value}
    return allowed


def _assignments(function: Function, var) -> tuple[dict[str, object], bool]:
    """(value -> node for constant writes to var, whether any write is not a known constant)."""
    writes: dict[str, object] = {}
    unknown = False
    for fn in reachable(function):
        for node in fn.nodes:
            members = _members(node)
            for ir in node.irs:
                if isinstance(ir, Assignment) and ir.lvalue == var:
                    value = _constant_value(ir.rvalue, members)
                    if value is None:
                        unknown = True
                    else:
                        writes.setdefault(value, node)
    return writes, unknown


class AbsorbingState(AbstractDetector):
    ARGUMENT = "flare-absorbing-state"
    HELP = "A state exists in which no withdrawal is allowed and no function can leave it"
    IMPACT = DetectorClassification.HIGH
    CONFIDENCE = DetectorClassification.MEDIUM
    WIKI = "https://github.com/KartikBuilds/FLARE/blob/main/research/patterns.md"
    WIKI_TITLE = "State with no exit"
    WIKI_DESCRIPTION = (
        "A state variable gates every function that sends ETH out. One value of it blocks all of them, "
        "some function sets that value, and no function can set it to anything else while it holds."
    )
    WIKI_EXPLOIT_SCENARIO = "close() sets Closed; withdraw() requires Open; nothing reopens the contract."
    WIKI_RECOMMENDATION = "Allow a withdrawal or refund in that state, or add a transition out of it."

    def _detect(self):
        results = []
        for contract in self.compilation_unit.contracts_derived:
            if not is_analyzable(contract) or not can_hold_eth(contract):
                continue
            entries = entry_functions(contract)
            exit_entries = [e for e in entries
                            if any(x.kind in NON_DELEGATE_KINDS for fn in reachable(e) for x in exits_in(fn))]
            if not exit_entries:
                continue
            for var in contract.state_variables:
                domain = _domain(var)
                if domain is None or var.is_constant:
                    continue
                writes = {e: _assignments(e, var) for e in entries}
                if any(unknown for _, unknown in writes.values()):
                    continue
                allowed = {e: _allowed(e, var, domain) for e in entries}
                for target in domain:
                    writers = [e for e in entries if target in writes[e][0]]
                    if not writers or all(w in exit_entries for w in writers):
                        continue
                    if any(target in allowed[x] for x in exit_entries):
                        continue
                    leavers = [e for e in entries if set(writes[e][0]) - {target}]
                    if any(target in allowed[e] for e in leavers):
                        continue
                    results.append(self.generate_result(
                        ["No withdrawal is possible once ", var, " is set, in ", contract, " at ",
                         writes[writers[0]][0][target], "\n"]))
                    break
        return results
