# Labelling instructions (second labeller)

Thank you for labelling. Work alone. Do not look at the FLARE repository, its benchmark folder, its
results or anyone else's labels until you have returned `labels.csv`.

## What you receive

- `contracts/C01.sol` … `C33.sol`: 33 short Solidity contracts. Comments were removed and contracts
  were renamed `Unit1`, `Unit2`, … so names do not hint at an answer. Judge from the code.
- `labels.csv`: one row per contract for your answers.

## The question

For each contract, decide whether ETH or tokens sent to it **can become permanently unreachable
through normal use**, without an attacker. If so, which **one** category explains it best:

| Category | Funds get stuck because… |
|---|---|
| Library Dependencies | the contract's only way to move funds runs through external code (for example `delegatecall` to a library) that it cannot replace or that can disappear |
| Withdrawal Failures | a withdrawal or payout path exists but can be made to always fail (for example a loop over a growing list that reverts if one recipient fails) |
| Missing Recovery | the contract can receive ETH but has no function that sends it out |
| State Transitions | the contract can enter a state in which no withdrawal is allowed and no function leaves that state |
| Transfer Logic | the way value is sent can fail silently or always (for example only `transfer`/`send` with a 2300-gas stipend, or an ERC-20 transfer whose result is ignored) |

## Labels

- `vulnerable` + category: funds can get stuck, for the reason in that category.
- `safe` + category: the contract looks like that category's pattern but funds cannot get stuck for that reason.
- `clean`: no fund-lock issue and not a deliberate look-alike. Leave category empty.

If more than one category applies, choose the one that explains the lock most directly and mention
the other in `rationale`.

## Other columns

- `confidence`: `high`, `medium` or `low`.
- `rationale`: one or two sentences naming the function or line that decides it.

## Rules

- Do not run analysis tools (Slither, Mythril, FLARE or others). Read the code.
- Do not use AI assistants to label.
- Record about how long the whole task took.

Return `labels.csv` to the coordinator.
