"""Fixes for the minors in docs/reviews/phase-2-4-closure-gate-r3-sonnet.md (tests written first)."""

import pytest
from fastapi.testclient import TestClient

from flare.api import create_app
from flare.config import load_settings
from flare.errors import FlareError
from flare.source import validate_text

GOOD = "pragma solidity ^0.8.0;\ncontract A {}\n"


def code(err):
    return err.value.code


def test_m1_bare_carriage_return_does_not_hide_an_import():
    # solc ends a // comment at \r as well as \n.
    src = 'pragma solidity ^0.8.0;\n// note\rimport "./x.sol";\ncontract A {}\n'
    with pytest.raises(FlareError) as err:
        validate_text("A.sol", src.encode())
    assert code(err) == "UNRESOLVED_IMPORT"


def test_m6_source_without_any_contract_is_rejected_not_reported_clean():
    with pytest.raises(FlareError) as err:
        validate_text("A.sol", b"pragma solidity ^0.8.0;\n")
    assert code(err) == "NO_CONTRACT"
    for kind in ("contract", "library", "interface", "abstract contract"):
        validate_text("A.sol", f"pragma solidity ^0.8.0;\n{kind} A {{}}\n".encode())
    # A declaration only inside a comment or string does not count.
    with pytest.raises(FlareError):
        validate_text("A.sol", b'pragma solidity ^0.8.0;\n// contract A {}\nstring constant s = "contract B";\n')


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")})))


def test_m2_long_multibyte_name_is_rejected_cleanly(client):
    name = "é" * 128 + ".sol"  # 132 characters, 260 bytes
    resp = client.post("/scan", json={"name": name, "source": GOOD})
    assert resp.status_code == 422 and resp.json()["error"]["code"] == "INVALID_FILE_NAME"


def test_m3_upper_case_extension_is_rejected_before_analysis(client):
    resp = client.post("/scan", json={"name": "a.SOL", "source": GOOD})
    assert resp.status_code == 422 and resp.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"
