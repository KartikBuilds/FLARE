# Verify FLARE on your own Mac

GitHub-hosted macOS runners are real macOS but virtual machines. To verify the sandbox controls on physical hardware, run these on your Mac (Python 3.11, Xcode command-line tools). Nothing is uploaded; the checks use the repository's own fixtures.

```bash
git clone https://github.com/KartikBuilds/FLARE.git && cd FLARE
git checkout phase-2-4-closure
python3.11 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
python -m flare.compiler install          # downloads the pinned compilers once
sw_vers; uname -m
python -m flare.sandbox --explain         # raw evidence behind each control
python -m pytest -q -rs                   # full suite; skips are listed with reasons
python -m scripts.phase4_smoke            # live server + real compiler + real Slither
```

## What a good result looks like
- Strict mode (default) permits scans on macOS only if network isolation and write restriction are enforced; the missing memory limit is a disclosed warning. `curl -s localhost:8000/health` (after starting the API) must show `"scan_permitted": true`.
- `python -m flare.sandbox` shows `"network_isolation": true` and `"write_restriction": true`. `"memory_limit": false` is expected on macOS.
- `pytest` ends with no failures. Expected skips on macOS: the two Linux-only memory tests. `test_network_is_unreachable_from_the_worker` and `test_macos_worker_cannot_write_outside_its_work_directory_but_can_inside` must show `PASSED`, not `SKIPPED`.
- `scripts.phase4_smoke` prints one JSON line ending with `"passed": true` and eight checks all `"ok": true`.

If a flag is false or a test fails, send the full output of the first command and the failing test. A false flag is a finding, not an error: FLARE reports what the host does not enforce.
