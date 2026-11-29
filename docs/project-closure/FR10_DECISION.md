# FR-10 decision: fetch verified source by contract address

**Status: DEFERRED (owner confirmed D-18 on 2026-11-30).** Not part of release 1.0.0.

## The requirement

README §3, FR-10: "Fetch verified source by contract address, if retained in the approved scope",
with acceptance evidence "clear handling for unsupported chains, unverified contracts, and provider
failure". The PRD lists it as a scan input alongside paste and upload.

## Why it is excluded from 1.0.0 (D-18)

| Concern | Detail |
|---|---|
| Architecture | Approved baseline is local-first (D-01). Fetching needs outbound requests from the user's machine to a third-party explorer; the analysis worker deliberately has no network (FR-03, R-06). |
| External dependency | Etherscan-family APIs need an API key and impose rate limits; free tiers and terms change. Blockscout instances differ per chain. A key in a local tool must be stored somewhere, which is new secret handling. |
| Source authenticity | "Verified" means the explorer compiled the submitted source to the deployed bytecode. FLARE would trust the provider's claim unless it re-compiles and compares bytecode itself, which needs the exact compiler settings, libraries and metadata. |
| Multi-file sources | Most verified contracts are multi-file (standard-JSON input with imports). FLARE 1.0.0 accepts one self-contained file, so most fetched sources could not be scanned without new multi-file support. |
| Multi-chain | Each chain needs a provider, chain-ID mapping, and a policy for unsupported chains. |
| Proxies | Many addresses are proxies; the relevant logic is at the implementation address, which needs EIP-1967 slot reads (an RPC dependency). |
| Testing | Needs recorded provider responses for success, unverified, not-found, rate-limited, timeout, malformed, proxy and multi-file cases, plus a live smoke test that cannot run in CI without a key. |
| Maintenance | Provider API changes break the feature without any change in FLARE. |
| Cost | ₹0 constraint: free tiers only, which are rate-limited. |

## What 1.0.0 does instead

Users paste or upload one `.sol` file (FR-01 paste/upload: met). The About page, KNOWN_LIMITATIONS.md,
RELEASE_NOTES.md and docs/TRACEABILITY.md state that fetch-by-address is not supported.

## If it is reintroduced later (Option B, needs new owner approval)

Minimum design that keeps the security posture:
1. A separate `flare fetch` step that runs outside the analysis sandbox, is opt-in per request, and
   only produces source text for the existing scan path (the worker stays offline).
2. Provider adapter per chain; API key from an environment variable, never stored in results or logs.
3. Refuse unverified contracts and unsupported chains with explicit error codes; never fall back to
   decompilation.
4. Resolve EIP-1967 proxies only with the user's consent and show both addresses.
5. Multi-file support first (imports resolved from the standard-JSON input), or refuse multi-file
   sources with a clear message.
6. Tests with recorded responses for every failure mode above; rate-limit handling with retry-after.

Estimated scope: a new phase, not a patch.
