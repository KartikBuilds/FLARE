# Research objectives RO1–RO5: justification, evidence and status

**Status: READY FOR OWNER REVIEW.** The MRP is assessed as the owner's work. This document arranges the
evidence that exists in the repository against each objective, so the owner can write and defend the
argument in their own words. Nothing here is an experimental result that the repository does not
contain.

**Authoritative wording:** the accepted Minor Research Project proposal ("A Survey of Smart Contract
Fund-Lock Vulnerabilities…", Kartik Shinde, 09.07.26). README §2.1 summarises it and says the proposal
wording wins where they differ. Both are quoted below.

Legend: **Verified** = backed by a primary source, on-chain state or a test in this repository.
**Interpretation** = the builder's reading of that evidence, for the owner to accept or reject.
**Gap** = not done.

---

## RO1 — Incidents and root causes

**Proposal:** "Identify recurring causes and structural patterns across five heterogeneous fund-lock
incidents to establish relationships between smart contract design decisions and immobilization
outcomes."
**README §2.1:** "Study real fund-lock incidents and their root causes."

**Why it matters.** Fund-locks differ from thefts: the money stays at its address but no code path can
move it. Root causes are design decisions (an external dependency, a missing exit, an absorbing state),
so studying them tells developers which decisions to avoid. Static-analysis tools are mostly organised
around exploits (SWC registry, Mythril modules), which is the gap the proposal names.

**Evidence in the repository (`research/incidents/`).**

| Incident | Proposal says | Repository finding | Status |
|---|---|---|---|
| Parity multisig library (Ethereum, Nov 2017) | ~$150M, library self-destruct | 587 wallets, 513,774.16 ETH, library killed; EIP-999 withdrawn; still locked | Verified permanent fund-lock |
| Percent Finance (Ethereum, **Nov 2020**) | "Perfect Finance (Ethereum, 2023)", ~$1M, cToken interest-rate-model upgrade | Interest-rate-model return signature mismatch (`returns (uint, uint)` vs `returns (uint)`) makes every old-market call revert; verified on Blockscout; ETH market Permanent Lock, USDC/WBTC Conditional Lock | Verified fund-lock |
| Gemholic (zkSync Era, 2023–24) | ~$3.5M, ERC-20 `.transfer()` flaws | 921 ETH stuck because `transfer()`'s fixed gas did not fit zkSync; **released** after the zkSync v24 upgrade (June 2024) | Partly verified; temporary freeze, not a permanent lock |
| Lido stSOL (Solana, 2024) | ~$24M after service discontinuation | Withdrawals restored (CLI by April 2024, web UI Jan 2025) | Partly verified; temporary; not EVM |
| Renzo ezETH (Ethereum, Apr 2024) | ~$27.96M via transfer to a non-upgradable logic contract | Market depeg and liquidations before withdrawals existed; no contract logic immobilised funds | Verified event; **not a fund-lock** |

**Interpretation for the owner.** Of the five motivating incidents, two are verified permanent EVM
fund-locks (Parity, Percent Finance). Both share one structural cause: every exit path depends on
external code the contract cannot replace (pattern P1 for Parity; P2 for Percent Finance). Two are
temporary freezes and one is not a fund-lock. The proposal's framing of "five fund-lock incidents"
should be revised in the MRP: the survey's finding is partly that popular "fund-lock" examples do not
all survive verification.

**Corrections the owner should make in the MRP.** "Perfect Finance (2023)" is Percent Finance,
November 2020 (contemporaneous CoinDesk report: about $1M — 446K USDC, 28 WBTC and 313 ETH; The Block's
headline used "Perfect"). Gemholic's mechanism is ETH `transfer()` gas on zkSync, not ERC-20. The ezETH
description does not match the verified event.

**Gaps.** Lido program-level root cause and Gemholic contract address are unverified. No systematic
literature review output (annotated bibliography) is in the repository; the proposal's Phase 1 SLR is
owner work.

**Status: PARTLY MET (verified case studies for 5 incidents; 2 confirmed fund-locks; SLR outstanding).**

---

## RO2 — Taxonomy

**Proposal:** "Build a comprehensive fund-lock taxonomy categorizing vulnerabilities into structural
categories — Library Dependencies, Withdrawal Failures, Missing Recovery, State Transitions, and
Transfer Logic."

**Evidence.** `research/patterns.md` defines six patterns P1–P6 mapped to the five categories, each with
inclusion rules, explicit must-NOT-match exclusions and evidence origin (incident-derived or
published-pattern). `docs/CLASSIFICATIONS.md` adds four owner-approved recoverability classes
(Permanent, Practical, Conditional, Temporary) with ordered decision rules. Five categories are
implemented as versioned rules in `flare/rules.py` (six rules, every category covered;
`tests/test_rules.py`).

**Interpretation.** The taxonomy has two axes: *where* the lock comes from (five categories, decided by
code) and *how recoverable* it is (four classes, decided by evidence about the chain and governance).
Keeping them separate is a contribution in its own right: a static tool can answer the first, not the
second (D-17).

**Gaps.** Only two patterns are incident-derived; four rest on published patterns. Pattern P2 has no
detector. Validation of the category boundaries by an independent labeller is outstanding
(`research/annotation/`, status AWAITING INDEPENDENT HUMAN INPUT). The open tie-break for P2 (Library
Dependencies vs State Transitions) is the owner's call.

**Status: MET AS DEFINED; independent validation outstanding.**

---

## RO3 — Tool comparison

**Proposal:** "Evaluate current security tooling (Slither, Mythril, Securify) against fund-lock case
studies to identify detection limitations."
**README §2.1:** "Reproducibly compare established security-analysis tools" with pinned versions,
commands, raw outputs, labels and repeatable metrics.

**Evidence.** `docs/project-closure/ANALYSER_COMPARISON.md`: documented capabilities of Slither,
Mythril, Securify 2.0, SmartCheck, MAIAN and Aderyn from primary sources, and a **measured** comparison on
the frozen 33-contract corpus where a tool could be run here (see that file for exactly which).
FLARE's own measured result is `benchmark/results/blind-1` (reproducible:
`tests/test_release_reproducibility.py`).

**Gaps.** Securify 2.0 targets Solidity ≥0.5.8 with a Datalog engine and was not run. The corpus is
synthetic (n=3 vulnerable per category). Running the tools on the verified on-chain Parity and Percent
Finance sources is not recorded as a reproducible experiment.

**Status: PARTLY MET (documented comparison; measured where tools ran; see ANALYSER_COMPARISON.md).**

---

## RO4 — Framework design

**Proposal:** "Design FLARE (Fund-Lock Assessment & Risk Evaluation), a conceptual AI-assisted risk
assessment framework using transformer-based models and graph neural networks." Proposal Phase 4 says
FLARE is "a theoretical blueprint rather than a code implementation".
**README §2.1:** "Design a detection and risk-assessment pipeline."

**What was built instead.** A working, tested, rule-based static pipeline: validation → sandboxed
solc + Slither with four custom detectors → versioned rules → findings with evidence and
recommendations → severity level. No machine-learning component exists. The numeric risk score and
"fund-lock probability" stages of the proposal's pipeline are not implemented (SD-01 defers the score;
no probability model exists).

**Interpretation.** The implementation exceeds the proposal in one way (it runs, and it is evaluated)
and departs from it in another (no transformer or GNN). The owner must decide how the MRP presents
this: either as the rule-based baseline the proposed AI framework would be measured against (RQ4's
hypothesis is then still open), or as a change of approach with reasons (verifiability, reproducible
evaluation, ₹0 budget, small labelled data). This document does not claim the AI hypothesis was
tested.

**Status: MET for a rule-based pipeline; the AI-assisted design in the proposal is NOT implemented
and NOT evaluated.** Owner decision required on framing.

---

## RO5 — Recommendations

**Proposal:** "Derive actionable recommendations for smart contract auditing, DeFi governance,
blockchain security standards, and Web3 insurance underwriting."
**README §2.1:** "Produce traceable recommendations and prevention guidance."

**Evidence.** Each of the six rules carries a developer recommendation linked to its pattern and
evidence (`GET /recommendations`, the Recommendations page; FR-06/FR-09 tests). Per-pattern
"must NOT match" rules in `research/patterns.md` double as an audit checklist.

**Gaps.** Governance, standards (ERC extensions) and insurance-underwriting recommendations from the
proposal's "Relevance for policy making" section are not written. Insurance scoring would depend on a
risk score that is deferred.

**Status: PARTLY MET (developer-level recommendations, traceable; policy-level recommendations are
owner work).**

---

## Citations in the proposal that the owner should check before submission

Checked on 2026-11-30 with web search; not exhaustive.
- [12] "PSCVFinder … ACM SAC, doi 10.1145/3551349.3560428": an article titled "PSCVFinder: A
  Prompt-Tuning Based Framework for Smart Contract Vulnerability Detection" exists, but the DOI could
  not be resolved here and the prefix 3551349 belongs to a different proceedings series. UNVERIFIED.
- [13] "SolGPT … arXiv:2203.00001": a search for that arXiv identifier did not find a SolGPT paper.
  UNVERIFIED.
- [2] Nikolić et al. (MAIAN): verified (arXiv 1802.06038; ACSAC 2018).
- [1] Feist et al. (Slither, WETSEB 2019): consistent with the Slither project; not re-resolved here.
