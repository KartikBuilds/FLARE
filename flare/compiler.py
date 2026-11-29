"""Solidity compiler selection and installation.

Scans never download a compiler. The pinned set below is installed explicitly with
`python -m flare.compiler install` (CI runs the same command). A contract whose pragma needs a
compiler outside the installed set gets a clear UNSUPPORTED_COMPILER result instead of a silent
download during a request. Set FLARE_ALLOW_COMPILER_DOWNLOAD=1 to allow the old behaviour.
"""

import os
import sys
from pathlib import Path

import semantic_version

# solc-select stores compilers under $VIRTUAL_ENV when it is set and under the home directory
# otherwise, so an activated and a non-activated run of the same venv looked in different places.
# Inside a virtual environment, always use the venv's own directory.
if "VIRTUAL_ENV" not in os.environ and sys.prefix != sys.base_prefix:
    os.environ["VIRTUAL_ENV"] = sys.prefix

from solc_select import solc_select  # noqa: E402

from flare.errors import FlareError

# Pinned and tested on native x86-64 Linux (CI). Covers every pragma used by the fixtures and benchmark.
PINNED_VERSIONS = ("0.4.26", "0.5.17", "0.6.12", "0.7.6", "0.8.24", "0.8.39")


def download_allowed() -> bool:
    return os.environ.get("FLARE_ALLOW_COMPILER_DOWNLOAD") == "1"


def resolve_solc_version(pragma: str, available: list[str]) -> str:
    """Highest available version satisfying every space-separated constraint.

    Solidity pragma ranges follow npm semver rules (a bare version is exact,
    ^0.8.0 means >=0.8.0 <0.9.0, space means AND), so NpmSpec matches them.
    """
    try:
        spec = semantic_version.NpmSpec(pragma)
    except ValueError:
        raise FlareError("UNSUPPORTED_COMPILER", "The pragma version range could not be read.") from None
    versions = []
    for v in available:
        try:
            versions.append(semantic_version.Version(v))
        except ValueError:
            continue
    best = spec.select(versions)
    if best is None:
        raise FlareError("UNSUPPORTED_COMPILER",
                         "No installed Solidity compiler satisfies the pragma. "
                         "Run `python -m flare.compiler install` to install the supported set.")
    return str(best)


def installable_versions() -> list[str]:
    """Compilers that can be used now: installed ones, plus anything downloadable only when allowed."""
    installed = set(solc_select.installed_versions())
    if download_allowed():
        try:
            installed |= set(solc_select.get_available_versions())
        except Exception:  # offline: fall back to what is installed
            pass
    return sorted(installed)


def ensure_solc(version: str) -> Path:
    """Return the binary for an installed compiler. Downloads only when explicitly allowed."""
    if version not in solc_select.installed_versions():
        if not download_allowed():
            raise FlareError("UNSUPPORTED_COMPILER",
                             f"Solidity {version} is not installed. Run `python -m flare.compiler install`.")
        if not solc_select.install_artifacts([version], silent=True):
            raise FlareError("UNSUPPORTED_COMPILER", f"Solidity compiler {version} could not be installed.")
    return solc_select.artifact_path(version)


def install_pinned() -> list[str]:
    """Install the pinned set explicitly. Returns the versions now installed. Raises if any fails."""
    missing = [v for v in PINNED_VERSIONS if v not in solc_select.installed_versions()]
    if missing and not solc_select.install_artifacts(missing, silent=True):
        raise FlareError("UNSUPPORTED_COMPILER", "Pinned compilers could not be installed: " + ", ".join(missing))
    installed = set(solc_select.installed_versions())
    not_ready = [v for v in PINNED_VERSIONS if v not in installed]
    if not_ready:
        raise FlareError("UNSUPPORTED_COMPILER", "Pinned compilers missing after install: " + ", ".join(not_ready))
    return list(PINNED_VERSIONS)


def main(argv: list[str]) -> int:
    if argv == ["install"]:
        try:
            versions = install_pinned()
        except FlareError as exc:
            print(exc.message, file=sys.stderr)
            return 1
        print("Installed: " + ", ".join(versions))
        return 0
    print("usage: python -m flare.compiler install", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
