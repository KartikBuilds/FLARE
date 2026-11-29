# Analyser comparison (RO3)

**Status: COMPLETE for what could be run here; READY FOR OWNER REVIEW.** Two parts: (A) documented
capabilities from primary sources, and (B) a measured run on FLARE's frozen 33-contract corpus for the
tools that could be executed. Every number in part B is produced by
`research/tool-comparison/score.py` from raw output stored in the repository.

## A. Documented capabilities (sources checked 2026-11-30)

| Tool | Approach | Input | What it says about locked funds | Status |
|---|---|---|---|---|
| **Slither** 0.11.6 (Trail of Bits) | Static analysis on SlithIR | Solidity source (compiles with solc) | `locked-ether`: "Contract with a `payable` function, but without a withdrawal capacity" (Medium, High confidence). Related: `unchecked-transfer`, `suicidal`, `controlled-delegatecall`, `calls-loop` [1] | Maintained; FLARE is built on it |
| **Mythril** 0.24.8 (Consensys) | Symbolic execution of EVM bytecode | Solidity or bytecode | No module for locked ether; closest are Ether Thief (SWC-105, *unprotected* withdrawal) and Suicide (SWC-106) [2] | Installed from PyPI here |
| **Securify 2.0** (ETH Zurich / ChainSecurity) | Context-sensitive static analysis written in Datalog (Soufflé) | Solidity ≥ 0.5.8 | `LockedEther` pattern (Medium), mapped to Slither `locked-ether` in its own table [3] | Not run (needs Soufflé, old solc; repository shows no releases) |
| **SmartCheck** (Tikhomirov et al., WETSEB 2018) | XPath patterns over an XML intermediate representation of Solidity | Solidity source | "Locked money": "contracts that contain a payable function but contain neither of the withdraw-enabling functions" [4] | Research tool; not run |
| **MAIAN** (Nikolić et al., ACSAC 2018) | Symbolic analysis of trace properties on bytecode | Bytecode | Finds "greedy" contracts that "lock funds indefinitely" (one of three properties, with prodigal and suicidal); across all three properties it flagged 34,200 (2,365 distinct) of ~1M contracts [5] | Research tool; not run |
| **Aderyn** (Cyfrin) | Rust static analyser on the Solidity AST | Solidity project | `contract-locks-ether` (High): "Contract locks Ether without a withdraw function" [6] | **Retired**: on 2026-11-29 the official installer printed "Aderyn has been retired and is no longer maintained. Official CLI installation and update downloads have been withdrawn" (CI run 46299450423) |

**Finding from part A (verified from the sources above):** every tool that addresses locked funds does so
with the same syntactic rule: a contract that can receive ETH and has no way to send it out (FLARE's
pattern P6, category Missing Recovery). None of the documentation describes detecting a dependency on
external code for every exit (P1/P2), an absorbing state (P3), or fixed-stipend payouts (P4) as a
fund-lock.

## B. Measured on the frozen corpus

**Corpus:** `benchmark/` (33 synthetic contracts; 3 vulnerable + 3 safe look-alikes per category, plus 3
clean; frozen, hash-checked). **Commands:** FLARE and stock Slither from `benchmark/results/blind-1/raw/`
(Slither 0.11.6). Mythril: `research/tool-comparison/run_mythril.py` with Mythril v0.24.8,
`--execution-timeout 120`, each contract compiled with the same pinned solc FLARE used. Raw output:
`research/tool-comparison/results/mythril-1/raw/`. All 33 Mythril runs returned `success: true`. Two (`ld_s1_vault_with_exit`, 122.9 s, and `wf_v3_refunds`, 124.0 s, in `run.json`) reached the 120 s execution timeout, so their exploration may be partial.

**How other tools were scored.** Mythril and plain Slither have no fund-lock categories. A contract
counts as detected for a category if the tool reported something that maps to that category's pattern:
- Slither: `locked-ether`→Missing Recovery, `unchecked-transfer`→Transfer Logic, `calls-loop`→Withdrawal
  Failures, `controlled-delegatecall`/`delegatecall-loop`→Library Dependencies.
- Mythril: SWC-113→Withdrawal Failures, SWC-112→Library Dependencies, SWC-104→Transfer Logic.

**This mapping was written by the builder after seeing Mythril's output for the first 10 contracts. It
was not pre-registered.** The raw detector and SWC lists for every contract are in
`results/summary.json`, so the owner can apply a different mapping.

| Category | FLARE detected / 3 | FLARE false alarms / 6 | Slither stock detected / 3 | Slither stock false alarms / 6 | Mythril detected / 3 | Mythril false alarms / 6 |
|---|---|---|---|---|---|---|
| Library Dependencies | 3 | 0 | 2 | 3 | 2 | 3 |
| Withdrawal Failures | 3 | 0 | 3 | 2 | 0 | 0 |
| Missing Recovery | 3 | 0 | 3 | 0 | 0 | 0 |
| State Transitions | 3 | 0 | 0 | 0 | 0 | 0 |
| Transfer Logic | 3 | 0 | 1 | 0 | 0 | 0 |

Observations (raw evidence in `summary.json`):
- **State Transitions:** neither plain Slither nor Mythril reported anything related to the absorbing
  states in `st_v1`–`st_v3`.
- **Transfer Logic:** plain Slither caught only the token case (`unchecked-transfer` on `tl_v3`); the two
  ETH fixed-stipend contracts produced no stipend-related finding.
- **Library Dependencies:** both tools flag `delegatecall` to a user-supplied address. That fires on the
  safe look-alikes too (3 of 6 controls), because a replaceable or user-chosen target is exactly what
  makes those contracts safe. On the Parity-style contract, both tools reported unprotected
  self-destruct and withdrawal instead (Slither `suicidal`, Mythril SWC-105/106), which the fixed
  mapping does not count.
- **Missing Recovery:** plain Slither's `locked-ether` finds all three; Mythril has no such module.
- **Mythril** reported exploit-oriented issues (SWC-105, 107, 114) on most contracts, vulnerable and
  safe alike; none corresponds to a fund-lock pattern.

## How to read this

- **Not a fair contest, and not evidence that FLARE is better in general.** FLARE's corpus and its four
  custom detectors were written by the same author for these five categories; the other tools were not
  designed for fund-locks. The table shows that the generic tools' documented scope (part A) matches
  what they do on this corpus, and that FLARE's added detectors cover the patterns they do not.
- n = 3 per category; synthetic contracts; one run per tool; Mythril's symbolic execution is bounded
  by the 120 s timeout.
- FLARE uses Slither, so "Slither stock" is FLARE minus its four detectors, not an independent tool.
- Not run: Securify 2.0, SmartCheck, MAIAN (research tools with old toolchains), Aderyn (retired).

## Reproduce

```bash
python -m venv /tmp/myth && /tmp/myth/bin/pip install mythril==0.24.8
MYTH=/tmp/myth/bin/myth python research/tool-comparison/run_mythril.py /tmp/mythril-2
python research/tool-comparison/score.py   # reads stored raw output
```

## Sources

1. Slither detector documentation: https://github.com/crytic/slither/wiki/Detector-Documentation
2. Mythril module list: https://mythril-classic.readthedocs.io/en/latest/module-list.html
3. Securify 2.0 repository: https://github.com/eth-sri/securify2
4. Tikhomirov et al., "SmartCheck: Static Analysis of Ethereum Smart Contracts", WETSEB 2018:
   https://orbilu.uni.lu/handle/10993/35862 (paper: https://core.ac.uk/download/158569331.pdf)
5. Nikolić et al., "Finding The Greedy, Prodigal, and Suicidal Contracts at Scale", arXiv 1802.06038
   (ACSAC 2018): https://arxiv.org/abs/1802.06038
6. Aderyn supported detectors: https://aderyn.cyfrin.io/configuration/supported-detectors; installer
   output in CI run 46299450423.
