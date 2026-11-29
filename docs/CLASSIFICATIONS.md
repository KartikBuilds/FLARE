# Fund-access classifications

FLARE uses four fund-access classifications. They are the approved definitions; no alternative definitions are used anywhere in the project.

| Classification | Definition (approved) |
|---|---|
| **Permanent Lock** | No viable recovery route under stated assumptions. |
| **Practical Lock** | Recovery is theoretically possible but infeasible in realistic conditions. |
| **Conditional Lock** | Recovery depends on governance, upgrades or privileged intervention. |
| **Temporary Restriction** | A valid withdrawal or recovery path remains after the temporary restriction ends. |

## Decision rules

Apply the rules in this order and stop at the first that holds. The order matters: a restriction that will end is never a lock, and a route that needs privileged action is never called permanent.

1. **Temporary Restriction.** Is there a withdrawal or recovery path that becomes valid again when the restriction ends (a pause, a freeze, a scheduled release, a window)? Name the event that ends the restriction and the path that then works. If both are named and verifiable, classify as Temporary Restriction.
2. **Conditional Lock.** Otherwise, does recovery require a party to act through a privileged channel: a governance vote, an upgrade, an admin or owner call, an issuer or validator action? If yes, name the party and the action. Classify as Conditional Lock.
3. **Practical Lock.** Otherwise, is a recovery route technically possible but infeasible in realistic conditions (for example, it needs every holder to act, needs a hard fork no one will ship, or costs more than the funds)? State the cost or coordination requirement and the assumption behind it. Classify as Practical Lock.
4. **Permanent Lock.** Otherwise, no viable route exists under the stated assumptions. Classify as Permanent Lock.

Rules for every classification:
- The **assumptions** must be written down. "Under stated assumptions" means the classification is only valid under them. State the assumptions (no upgrade, no admin key, the contract is non-upgradeable, and so on).
- Classify **per asset**. A contract can hold several assets with different routes. Record each separately.
- A classification is a claim about the **code and chain state** at the time of verification. Record the verification date.
- If the root cause is unverified, the classification is **provisional** and must say so.
- An incident that is not a fund-lock at all (no funds were immobilized) is not given one of these four classes. That is a statement about the event, not a fifth class.

## Relation to FLARE's findings

FLARE's rule categories (Library Dependencies, State Transitions, Transfer Logic, Withdrawal Failures, Missing Recovery) describe *where* a lock comes from. The four classifications describe *how* recoverable it is. Static analysis produces the first; the classification is a research judgment made from evidence. FLARE does not compute a classification automatically.

## Examples from the verified research notes

| Incident | Classification | Assets and reasoning |
|---|---|---|
| Parity multisig library (2017) | **Permanent Lock** | The shared library was self-destructed; the wallets' ETH is immobile. Recovery would need a hard fork, which was not shipped (EIP-999 withdrawn). No route exists under the stated assumption that the wallets are not upgradeable. |
| Percent Finance, ETH market (2020) | **Permanent Lock** | The old cToken is non-upgradeable. Every exit path calls `accrueInterest()`, which reverts, and the only setter that could change the model also calls it first. No route exists in the contract. |
| Percent Finance, USDC and WBTC markets (2020) | **Conditional Lock** | The same contract reverts on every path, so the contract cannot release these tokens. Recovery depends on the token issuers (Circle, BitGo) acting through their own privileged channels. |
| Gemholic (zkSync Era, 2024) | **Temporary Restriction** | Funds were frozen until the protocol upgrade of 7 June 2024, after which withdrawals were valid again. The restriction ended and the path remained. |
| Lido stSOL (Solana, 2024) | **Temporary Restriction** | Withdrawals were halted and later resumed by CLI and then a web UI. Solana, so outside FLARE's Solidity scope. Recorded for the classification only. |
| Renzo ezETH (2024) | *(no lock)* | A market depeg, not an immobilized fund. Not classified. |

Percent Finance assets are classified separately, as shown. The ETH and token routes are different, so one label for the whole contract would be wrong.
