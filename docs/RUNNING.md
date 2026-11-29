# Running FLARE locally

## Approved scope and what FLARE is not
FLARE is a triage aid, **not an audit**. An empty report does not mean a contract is safe. It is approved for **local use on a trusted machine only**: not for shared, untrusted-source or public deployment (the worker is not a security boundary, there is no per-client rate limiting, and macOS has no memory limit; see KNOWN_LIMITATIONS.md and docs/security/RISK_ACCEPTANCE.md). Where stronger resource isolation is needed, use Linux (the memory limit is enforced there) or run FLARE in a container or VM. Results store the file name, SHA-256 and size of the source, plus, for each finding, up to five contract and function identifiers taken from the source (for example `DonationBox.donate`) to locate it. Comments, string literals and statements are never stored (tested: `test_i3_stored_result_keeps_identifiers_but_not_comments_literals_or_statements`). This identifies a file and reveals its contract and function names without containing the source (database directory 0700, file 0600).

Needs Python 3.11+, Node 22 once to build the web interface, and network access once, to install the pinned Solidity compilers (`python -m flare.compiler install`). Scans never download compilers. Nothing is deployed or sent anywhere else.

```bash
git clone https://github.com/KartikBuilds/FLARE.git && cd FLARE
git checkout v1.0.0   # the release tag (or main)
python3 -m venv .venv && . .venv/bin/activate
pip install -U pip "setuptools>=84.1.0"   # current installer tooling (pip-audit flags older versions)
pip install -e ".[dev]"
python -m flare.compiler install   # the pinned Solidity compilers, kept inside .venv; scans never download them

# Command line (exit 0 none found, 1 findings, 2 failed/usage/config/internal error, 3 refused by strict mode)
flare scan path/to/Contract.sol

# API (127.0.0.1 only)
uvicorn --factory flare.api:create_app --host 127.0.0.1 --port 8000
curl -s localhost:8000/health
python - <<'PY'
import json, urllib.request
src = open("path/to/Contract.sol").read()
req = urllib.request.Request("http://127.0.0.1:8000/scan", json.dumps({"name": "Contract.sol", "source": src}).encode(),
                             {"Content-Type": "application/json"})
print(json.load(urllib.request.urlopen(req))["overall_level"])
PY

# Web interface (Node 22 needed once, to build it; nothing else runs in Node)
cd frontend && npm ci && npm run build && cd ..
uvicorn --factory flare.api:create_app --host 127.0.0.1 --port 8000
# then open http://127.0.0.1:8000/ui/

# Tests
python -m pytest -q
(cd frontend && npm test)
```

Results are saved to `~/.flare/flare.db` (set `FLARE_DB_PATH` to move it). Only the analysis result is stored, never the Solidity source. Fetch a stored report with `GET /results/<scan_id>/report?format=md` (also `json` and `pdf`), or use the download buttons in the web interface.

**Strict sandbox mode (default).** A scan runs only if every control required on your platform is enforced on your host; otherwise the API answers 503 `SANDBOX_UNAVAILABLE` (CLI: exit code 3) and nothing is analysed or stored. Required on Linux: environment allow-list, process-group kill, CPU limit, file-size limit, network isolation, memory limit. Required on macOS: the same without the memory limit, plus write restriction. `GET /health` shows `sandbox.scan_permitted`, each control's `enforced` flag and any `warnings`. To scan on a host that lacks a required control anyway, set `FLARE_SANDBOX_MODE=permissive`: scans run, and every result and `/health` list what was not enforced.

**Controls differ by host.** Run `python -m flare.sandbox --explain` to see what your host enforces; the API does not report it. **Linux:** memory limit, plus network isolation where unprivileged user namespaces are allowed (works on Ubuntu 22.04; Ubuntu 24.04+ blocks it by default through AppArmor, so isolation is off until the restriction is relaxed or an AppArmor profile permits `unshare`; see KNOWN_LIMITATIONS.md). **macOS:** `sandbox-exec` denies network and writes outside the work directory (confirmed on GitHub-hosted macOS VMs; to confirm on your Mac see docs/MACOS_VERIFICATION.md); no memory limit. Every host has the scrubbed environment, CPU and file-size limits and its own process group. **On Linux arm64** the official compilers for solc older than 0.8.31 are x86-64 only; use an x86-64 machine or the qemu setup in DECISIONS.md D-08.
