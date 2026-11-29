"""Helpers shared by FLARE's custom Slither detectors.

All of them read Slither's IR; none execute or simulate code. Where a pattern cannot
be decided from the IR, the helpers answer conservatively (do not flag), so uncertainty
shows up as a missed finding listed under "not checked", never as an invented one.
"""

from dataclasses import dataclass

from slither.core.cfg.node import Node, NodeType
from slither.core.declarations import Contract, Function
from slither.slithir.operations import (
    HighLevelCall,
    InternalCall,
    LowLevelCall,
    NewContract,
    Send,
    SolidityCall,
    Transfer,
)

NON_DELEGATE_KINDS = {"stipend", "call", "selfdestruct", "other"}


@dataclass(frozen=True)
class Exit:
    kind: str          # stipend | call | delegatecall | selfdestruct | other
    ir: object
    node: Node
    function: Function


def entry_functions(contract: Contract) -> list[Function]:
    """Externally callable, implemented functions (not constructors)."""
    return [f for f in contract.functions_entry_points
            if f.is_implemented and not f.is_constructor and not f.is_constructor_variables]


def reachable(function: Function) -> list[Function]:
    """The function, the internal functions it calls (transitively) and its modifiers."""
    seen: list[Function] = []
    stack = [function]
    while stack:
        f = stack.pop()
        if f in seen or not f.is_implemented:
            continue
        seen.append(f)
        stack.extend(f.modifiers)
        for node in f.nodes:
            for ir in node.irs:
                if isinstance(ir, InternalCall) and isinstance(ir.function, Function):
                    stack.append(ir.function)
    return seen


def _sends_value(ir) -> bool:
    return bool(ir.call_value) and ir.call_value != 0


def exits_in(function: Function) -> list[Exit]:
    found: list[Exit] = []
    for node in function.nodes:
        for ir in node.irs:
            kind = None
            if isinstance(ir, (Transfer, Send)):
                kind = "stipend"
            elif isinstance(ir, LowLevelCall):
                name = str(ir.function_name)
                if name in ("delegatecall", "callcode"):
                    kind = "delegatecall"
                elif name == "call" and _sends_value(ir):
                    kind = "call"
            elif isinstance(ir, (HighLevelCall, NewContract)) and _sends_value(ir):
                kind = "other"
            elif isinstance(ir, SolidityCall) and ir.function.name in ("selfdestruct(address)", "suicide(address)"):
                kind = "selfdestruct"
            if kind:
                found.append(Exit(kind, ir, node, function))
    return found


def contract_exits(contract: Contract) -> list[Exit]:
    """Every value-moving operation reachable from an external entry point."""
    exits: list[Exit] = []
    seen: set[tuple[int, str]] = set()
    for entry in entry_functions(contract):
        for fn in reachable(entry):
            for e in exits_in(fn):
                key = (id(e.node), e.kind)
                if key not in seen:
                    seen.add(key)
                    exits.append(e)
    return exits


def can_hold_eth(contract: Contract) -> bool:
    return any(f.payable for f in contract.functions)


def is_analyzable(contract: Contract) -> bool:
    return not contract.is_signature_only()


def requires_in(node: Node) -> list[SolidityCall]:
    return [ir for ir in node.irs if isinstance(ir, SolidityCall)
            and ir.function.name.startswith(("require(", "assert("))]
