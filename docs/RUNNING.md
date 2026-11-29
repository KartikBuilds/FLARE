# Running FLARE locally

Needs Python 3.11+ and network access once, to install the pinned Solidity compilers (`python -m flare.compiler install`). Scans never download compilers. Nothing is deployed or sent anywhere else.

```bash
git clone <this repository> && cd flare-work
git checkout phase-1-backend-foundation
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
python -m flare.compiler install   # the pinned Solidity compilers; scans never download them

# Command line
flare path/to/Contract.sol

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

# Tests
python -m pytest -q
```

Results are saved to `~/.flare/flare.db` (set `FLARE_DB_PATH` to move it). Only the analysis result is stored, never the Solidity source. Fetch a stored report with `GET /results/<scan_id>/report?format=md`.

**Controls differ by host.** Run `python -m flare.sandbox --explain` to see what your host enforces; the API does not report it. **Linux:** memory limit, plus network isolation where unprivileged user namespaces are allowed (works on Ubuntu 22.04; Ubuntu 24.04+ blocks it by default through AppArmor, so isolation is off until the restriction is relaxed or an AppArmor profile permits `unshare`; see KNOWN_LIMITATIONS.md). **macOS:** `sandbox-exec` denies network and writes outside the work directory (confirmed on GitHub-hosted macOS VMs; to confirm on your Mac see docs/MACOS_VERIFICATION.md); no memory limit. Every host has the scrubbed environment, CPU and file-size limits and its own process group. **On Linux arm64** the official compilers for solc older than 0.8.31 are x86-64 only; use an x86-64 machine or the qemu setup in DECISIONS.md D-08.
