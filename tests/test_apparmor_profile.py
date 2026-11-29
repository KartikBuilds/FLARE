"""R-06: the documented AppArmor profile must keep permitting only unshare to create a user namespace."""
from pathlib import Path

PROFILE = Path(__file__).resolve().parent.parent / "docs" / "security" / "apparmor" / "flare-unshare"


def test_profile_exists_and_is_scoped_to_unshare_only():
    text = PROFILE.read_text()
    rules = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    assert any(ln.startswith("profile flare-unshare /usr/bin/unshare") for ln in rules)
    assert "userns," in rules
    # one profile only, bound to one executable: it must not widen user namespaces for other programs
    assert sum(ln.startswith("profile ") for ln in rules) == 1
    assert "kernel.apparmor_restrict_unprivileged_userns" not in "\n".join(rules)
