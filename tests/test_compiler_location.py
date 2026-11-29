"""The pinned compilers are found whether or not the virtual environment is activated.

solc-select keeps compilers under $VIRTUAL_ENV/.solc-select when VIRTUAL_ENV is set and under
~/.solc-select otherwise. Installing with an activated venv and then running `.venv/bin/flare`
(VIRTUAL_ENV unset) made every scan fail with UNSUPPORTED_COMPILER (CI release-check, run 46292681402).
"""

import os
import subprocess
import sys

import pytest

PROBE = "import flare.compiler; from solc_select import constants; print(constants.ARTIFACTS_DIR)"


@pytest.mark.skipif(sys.prefix == sys.base_prefix, reason="only meaningful inside a virtual environment")
def test_compiler_directory_does_not_depend_on_venv_activation():
    activated = {**os.environ, "VIRTUAL_ENV": sys.prefix}
    plain = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    a = subprocess.run([sys.executable, "-c", PROBE],
                       env=activated, capture_output=True, text=True, check=True).stdout.strip()
    b = subprocess.run([sys.executable, "-c", PROBE],
                       env=plain, capture_output=True, text=True, check=True).stdout.strip()
    assert a == b
    assert a.startswith(sys.prefix)


@pytest.mark.skipif(sys.prefix == sys.base_prefix, reason="only meaningful inside a virtual environment")
def test_another_activated_venv_does_not_redirect_flares_compilers(tmp_path):
    # Phase 6 gate M-1: FLARE running from its own venv uses that venv even if another one is active.
    other = {**os.environ, "VIRTUAL_ENV": str(tmp_path / "otherenv")}
    out = subprocess.run([sys.executable, "-c", PROBE], env=other, capture_output=True, text=True, check=True).stdout.strip()
    assert out.startswith(sys.prefix)
