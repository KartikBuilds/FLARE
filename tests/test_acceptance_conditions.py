"""Owner risk acceptances (2026-11-29) are conditional. These tests keep the conditions true."""
from pathlib import Path

from flare import sandbox
from flare.config import load_settings
from flare.models import DISCLAIMER

ROOT = Path(__file__).resolve().parent.parent
CI = (ROOT / ".github" / "workflows" / "ci.yml").read_text()


def test_r11_dependency_audit_remains_in_ci():
    assert "pip-audit==" in CI and "Dependency vulnerability audit" in CI


def test_r06_ci_still_verifies_the_apparmor_profile():
    assert "docs/security/apparmor/flare-unshare" in CI and (ROOT / "docs/security/apparmor/flare-unshare").exists()
    start = CI.index('- name: "4c.')
    nxt = CI.find("- name:", start + 1)
    step = CI[start:nxt if nxt != -1 else len(CI)]
    import re
    assert not re.search(r"^\s*continue-on-error:\s*true", step, re.M), "a regression of the R-06 fix must turn CI red (review M-8)"


def test_r04_strict_mode_is_the_default_and_fails_closed():
    assert load_settings({}).sandbox_mode == "strict"
    missing = {k: False for k in ("environment_allow_list", "process_group_kill", "cpu_limit",
                                  "file_size_limit", "memory_limit", "network_isolation", "write_restriction")}
    for platform in ("linux", "darwin"):
        assert sandbox.policy("strict", missing, platform)["scan_permitted"] is False


def test_r08_disclaimer_states_it_is_not_an_audit():
    assert "not an audit" in DISCLAIMER and "does not mean the contract is safe" in DISCLAIMER
    readme = (ROOT / "docs" / "RUNNING.md").read_text()
    assert "not an audit" in readme and "trusted machine" in readme
