# Running FLARE locally

Needs Python 3.11+ and network access once, to download the Solidity compiler version a contract asks for. Nothing is deployed or sent anywhere else.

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

**On Linux x86-64** the official compiler runs natively and the worker is also memory-limited and has no network. **On macOS** the worker still has a scrubbed environment, CPU and file-size limits and its own process group, but no network or memory isolation (see KNOWN_LIMITATIONS.md). **On Linux arm64** the official compilers for solc older than 0.8.31 are x86-64 only; use an x86-64 machine or the qemu setup in DECISIONS.md D-08.
