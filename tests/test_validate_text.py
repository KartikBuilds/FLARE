import hashlib

import pytest

from flare.errors import FlareError
from flare.source import validate_text

OK = b"pragma solidity ^0.8.20;\ncontract A {}\n"


def test_validate_text_returns_source_metadata():
    s = validate_text("A.sol", OK)
    assert s.name == "A.sol"
    assert s.sha256 == hashlib.sha256(OK).hexdigest()
    assert s.size_bytes == len(OK)
    assert s.line_count == 2
    assert s.pragma == "^0.8.20"


def test_validate_text_enforces_supplied_limits():
    with pytest.raises(FlareError) as exc:
        validate_text("A.sol", OK, max_bytes=10)
    assert exc.value.code == "FILE_TOO_LARGE"
    with pytest.raises(FlareError) as exc:
        validate_text("A.sol", OK, max_lines=1)
    assert exc.value.code == "TOO_MANY_LINES"


def test_validate_text_rejects_non_utf8_and_nul():
    with pytest.raises(FlareError) as exc:
        validate_text("A.sol", b"\xff\xfe pragma solidity")
    assert exc.value.code == "INVALID_SOURCE"
    with pytest.raises(FlareError) as exc:
        validate_text("A.sol", b"pragma solidity ^0.8.0;\x00")
    assert exc.value.code == "INVALID_SOURCE"
