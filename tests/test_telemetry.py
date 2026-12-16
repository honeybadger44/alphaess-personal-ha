import math

import pytest

from custom_components.alphaess_personal.telemetry import numeric_reading, validate_roles


def test_site_values_are_never_added_to_follower_again():
    raw = {"status": "Normal", "power": {"soc": 76.0, "battery": 1452}}
    assert numeric_reading(raw, "soc") == 76.0
    assert numeric_reading(raw, "battery") == 1452
    assert raw["power"]["battery"] == 1452


@pytest.mark.parametrize("value", [None, True, "76", math.nan, math.inf, {}, [], 10**400])
def test_invalid_telemetry_is_missing_not_zero(value):
    assert numeric_reading({"status": "Normal", "power": {"soc": value}}, "soc") is None


def test_offline_values_are_not_published_as_current():
    assert numeric_reading({"status": "Offline", "power": {"soc": 76}}, "soc") is None
    assert numeric_reading({"power": {"soc": 76}}, "soc") is None


def test_zero_and_negative_power_preserved():
    assert numeric_reading({"status": "Normal", "power": {"battery": -1234}}, "battery") == -1234
    assert numeric_reading({"status": "Normal", "power": {"battery": 0}}, "battery") == 0
    assert numeric_reading({"status": "Normal", "power": {"soc": 101}}, "soc") is None


def test_roles_must_be_distinct_and_belong_to_selected_site():
    devices = [{"sysSn": "M"}, {"sysSn": "F"}]
    validate_roles(devices, "M", "F")
    with pytest.raises(ValueError):
        validate_roles(devices, "M", "M")
    with pytest.raises(ValueError):
        validate_roles(devices, "M", "OTHER-SITE")
