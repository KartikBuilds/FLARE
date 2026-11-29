import pytest

from flare.config import ConfigError, load_settings
from flare.source import MAX_BYTES, MAX_LINES


def test_defaults_match_documented_limits():
    s = load_settings({})
    assert s.max_bytes == MAX_BYTES == 500_000
    assert s.max_lines == MAX_LINES == 3_000
    assert s.scan_timeout_s == 30.0
    assert s.log_level == "INFO"


def test_valid_overrides_are_read():
    s = load_settings({"FLARE_MAX_BYTES": "100000", "FLARE_SCAN_TIMEOUT_S": "10", "FLARE_LOG_LEVEL": "debug"})
    assert s.max_bytes == 100_000
    assert s.scan_timeout_s == 10.0
    assert s.log_level == "DEBUG"


@pytest.mark.parametrize(
    "env",
    [
        {"FLARE_MAX_BYTES": "abc"},
        {"FLARE_MAX_BYTES": "0"},
        {"FLARE_MAX_BYTES": str(MAX_BYTES + 1)},
        {"FLARE_MAX_LINES": "-5"},
        {"FLARE_SCAN_TIMEOUT_S": "0"},
        {"FLARE_SCAN_TIMEOUT_S": "301"},
        {"FLARE_LOG_LEVEL": "VERBOSE"},
    ],
)
def test_invalid_configuration_fails_clearly(env):
    with pytest.raises(ConfigError) as exc:
        load_settings(env)
    assert exc.value.code == "CONFIG_INVALID"
    assert exc.value.message.startswith("FLARE_")


def test_phase3_defaults():
    s = load_settings({})
    assert s.max_memory_mb == 2048 and s.max_concurrent_scans == 2
    assert s.db_path.name == "flare.db"


def test_phase3_overrides(tmp_path):
    s = load_settings({"FLARE_MAX_MEMORY_MB": "1024", "FLARE_MAX_CONCURRENT_SCANS": "4",
                       "FLARE_DB_PATH": str(tmp_path / "x.db")})
    assert (s.max_memory_mb, s.max_concurrent_scans, s.db_path.name) == (1024, 4, "x.db")


@pytest.mark.parametrize("env", [
    {"FLARE_MAX_MEMORY_MB": "63"}, {"FLARE_MAX_MEMORY_MB": "99999"},
    {"FLARE_MAX_CONCURRENT_SCANS": "0"}, {"FLARE_MAX_CONCURRENT_SCANS": "9"},
    {"FLARE_DB_PATH": ""},
])
def test_phase3_invalid_values_fail_clearly(env):
    with pytest.raises(ConfigError) as exc:
        load_settings(env)
    assert exc.value.message.startswith("FLARE_")
