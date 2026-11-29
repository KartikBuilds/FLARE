"""Versioned classification rules (README §8 Phase 2, §9.4).

Every classified finding names one rule here: its category, severity, evidence and
recommendation. Rule wording is FLARE-owned, so no source text can enter a finding.

Severity scale (documented, not a score):
- High: funds can become permanently unreachable through normal use of the contract.
- Medium: funds can become unreachable, but only if a further condition also occurs
  (for example the recipient is a contract, or the token returns false).
Precedence between categories follows the approved spec §4.2.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    rule_id: str
    version: str
    detector: str          # Slither detector ARGUMENT
    origin: str            # "slither" (stock detector) or "flare" (custom detector)
    category: str
    severity: str
    title: str
    pattern: str           # pattern id in research/patterns.md
    recommendation: str
    evidence: tuple[str, ...]
    secondary: str | None = None


RULES: tuple[Rule, ...] = (
    Rule("FL-MR-001", "1", "locked-ether", "slither", "Missing Recovery", "High",
         "The contract can receive ETH but has no function that sends it out.", "P6",
         "Add a withdrawal or rescue function that sends the held ETH out, or remove the payable entry point.",
         ("research/patterns.md#P6",)),
    Rule("FL-TL-002", "1", "unchecked-transfer", "slither", "Transfer Logic", "Medium",
         "An ERC20 transfer result is ignored while the contract updates its own accounting.", "P4",
         "Check the returned value with require, or use a safe-transfer wrapper that reverts on failure.",
         ("research/patterns.md#P4",)),
    Rule("FL-TL-001", "1", "flare-fixed-stipend-payout", "flare", "Transfer Logic", "Medium",
         "Every ETH payout uses transfer or send (2300 gas) and no other payout route exists.", "P4",
         "Pay out with call{value:} and check the result, or add a way to change the recipient or to withdraw by another route.",
         ("research/patterns.md#P4",)),
    Rule("FL-WF-001", "1", "flare-withdraw-loop-dos", "flare", "Withdrawal Failures", "High",
         "A payout loops over a list that grows with user actions and reverts if one recipient fails.", "P5",
         "Use pull payments, record failed payouts and continue, or cap the length of the list.",
         ("research/patterns.md#P5",)),
    Rule("FL-LD-001", "1", "flare-delegatecall-only-exit", "flare", "Library Dependencies", "High",
         "The contract holds value but its only logic is delegatecall to code it cannot replace.", "P1",
         "Add a direct withdrawal path, or make the delegatecall target replaceable through an audited admin path.",
         ("research/patterns.md#P1", "research/incidents/parity-multisig-library.md")),
    Rule("FL-ST-001", "1", "flare-absorbing-state", "flare", "State Transitions", "High",
         "A state exists in which no function allows withdrawal and no function can leave it.", "P3",
         "Allow a withdrawal or refund in that state, or add a transition out of it.",
         ("research/patterns.md#P3",)),
)

RULE_BY_DETECTOR: dict[str, Rule] = {r.detector: r for r in RULES}
