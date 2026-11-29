import pytest

from flare import api as api_module


@pytest.fixture(autouse=True)
def _allow_testclient_host(monkeypatch, request):
    # Starlette's TestClient sends Host: testserver. Production allows loopback names only (R-12);
    # tests/test_host_check.py checks that default without this addition.
    if request.module.__name__.endswith("test_host_check"):
        return
    monkeypatch.setattr(api_module, "ALLOWED_HOSTS", (*api_module.DEFAULT_ALLOWED_HOSTS, "testserver"), raising=False)
