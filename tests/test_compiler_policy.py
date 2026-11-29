import pytest

from flare import compiler
from flare.compiler import PINNED_VERSIONS, ensure_solc, installable_versions, resolve_solc_version
from flare.errors import FlareError


def test_scan_path_never_downloads(monkeypatch):
    monkeypatch.delenv("FLARE_ALLOW_COMPILER_DOWNLOAD", raising=False)
    calls = []
    monkeypatch.setattr(compiler.solc_select, "install_artifacts", lambda *a, **k: calls.append(a) or True)
    monkeypatch.setattr(compiler.solc_select, "installed_versions", lambda: [])
    with pytest.raises(FlareError) as exc:
        ensure_solc("0.8.1")
    assert exc.value.code == "UNSUPPORTED_COMPILER" and "flare.compiler install" in exc.value.message
    assert calls == []


def test_listing_does_not_include_downloadable_versions_by_default(monkeypatch):
    monkeypatch.delenv("FLARE_ALLOW_COMPILER_DOWNLOAD", raising=False)
    monkeypatch.setattr(compiler.solc_select, "installed_versions", lambda: ["0.8.24"])
    monkeypatch.setattr(compiler.solc_select, "get_available_versions", lambda: ["0.8.39", "0.8.24"])
    assert installable_versions() == ["0.8.24"]


def test_download_only_when_explicitly_allowed(monkeypatch):
    monkeypatch.setenv("FLARE_ALLOW_COMPILER_DOWNLOAD", "1")
    monkeypatch.setattr(compiler.solc_select, "installed_versions", lambda: ["0.8.24"])
    monkeypatch.setattr(compiler.solc_select, "get_available_versions", lambda: ["0.8.39"])
    assert installable_versions() == ["0.8.24", "0.8.39"]


def test_pinned_set_covers_every_fixture_and_benchmark_pragma():
    from pathlib import Path
    import re
    root = Path(__file__).resolve().parent.parent
    pragmas = set()
    for p in list(root.glob("tests/fixtures/**/*.sol")) + list(root.glob("benchmark/contracts/*/*.sol")):
        for m in re.finditer(r"pragma solidity ([^;]+);", p.read_text()):
            pragmas.add(m.group(1).strip())
    assert pragmas
    for pragma in pragmas:
        resolve_solc_version(pragma, list(PINNED_VERSIONS))   # raises if the pinned set cannot satisfy it


@pytest.mark.slither
def test_every_pinned_compiler_is_installed():
    """CI gate: `python -m flare.compiler install` must have installed the whole pinned set."""
    missing = [v for v in PINNED_VERSIONS if v not in compiler.solc_select.installed_versions()]
    assert not missing, "run `python -m flare.compiler install`; missing: " + ", ".join(missing)
