import pytest
from fastapi.testclient import TestClient

from flare.api import create_app
from flare.config import load_settings

VALID = "pragma solidity ^0.8.20;\ncontract A {}\n"


@pytest.mark.parametrize("name", ["../A.sol", "dir/A.sol", "dir\\A.sol", "A" * 260 + ".sol"])
def test_unsafe_file_names_are_rejected(name, tmp_path):
    client = TestClient(create_app(load_settings({"FLARE_DB_PATH": str(tmp_path / "f.db")})))
    resp = client.post("/scan", json={"name": name, "source": VALID})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "INVALID_FILE_NAME"
