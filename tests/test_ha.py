from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.alphaess_personal.client import (
    PortalAuthError,
    PortalError,
    PortalRateLimitError,
)
from custom_components.alphaess_personal.coordinator import PersonalCoordinator
from custom_components.alphaess_personal.sensor import READINGS, PersonalSensor


def coordinator():
    hass = MagicMock()
    entry = MagicMock()
    entry.options = {}
    entry.data = {"site_id": "home", "site_name": "Home", "master": "M", "follower": "F"}
    return PersonalCoordinator(hass, entry, MagicMock(status=AsyncMock()))


async def test_poll_failures_back_off_and_auth_requests_reauthentication():
    obj = coordinator()
    for error in (PortalError("offline"), PortalRateLimitError(300)):
        obj.client.status.side_effect = error
        with pytest.raises(UpdateFailed):
            await obj._async_update_data()
    assert obj.update_interval.total_seconds() >= 300
    obj.client.status.side_effect = PortalAuthError("no")
    with pytest.raises(ConfigEntryAuthFailed):
        await obj._async_update_data()


async def test_successful_poll_records_retrieval_time_and_restores_interval():
    obj = coordinator()
    obj.client.status.return_value = {"status": "Normal", "power": {"soc": 70}}
    assert (await obj._async_update_data())["power"]["soc"] == 70
    assert isinstance(obj.last_received, datetime)
    assert obj.update_interval.total_seconds() == 60


def test_sensor_uses_site_scope_and_marks_missing_data_unavailable():
    obj = coordinator()
    obj.data = {
        "status": "Normal",
        "power": {"soc": 76, "battery": 1234, "observedAt": datetime.now(timezone.utc).isoformat()},
    }
    obj.last_update_success = True
    obj.last_received = datetime.now(timezone.utc)
    soc = PersonalSensor(obj, READINGS[0])
    assert soc.native_value == 76
    assert soc.available
    assert soc.extra_state_attributes["scope"] == "whole_site"
    obj.data["power"]["soc"] = None
    assert soc.native_value is None
    assert not soc.available
    obj.last_update_success = False
    assert not soc.available


async def test_only_sensor_platform_is_registered_and_unload_never_writes():
    from unittest.mock import patch

    from custom_components.alphaess_personal import async_setup_entry, async_unload_entry

    hass = MagicMock()
    hass.config_entries.async_forward_entry_setups = AsyncMock()
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    entry = MagicMock()
    entry.data = {
        "username": "test",
        "password": "test",
        "site_id": "home",
        "master": "M",
        "follower": "F",
    }
    client = MagicMock(
        discover=AsyncMock(
            return_value=[{"id": "home", "devices": [{"sysSn": "M"}, {"sysSn": "F"}]}]
        )
    )
    poller = MagicMock(async_config_entry_first_refresh=AsyncMock())
    with (
        patch("custom_components.alphaess_personal.client.PortalClient", return_value=client),
        patch(
            "custom_components.alphaess_personal.coordinator.PersonalCoordinator",
            return_value=poller,
        ),
        patch("homeassistant.helpers.aiohttp_client.async_get_clientsession"),
        patch("homeassistant.helpers.device_registry.async_get"),
    ):
        assert await async_setup_entry(hass, entry)
        assert await async_unload_entry(hass, entry)
    platforms = hass.config_entries.async_forward_entry_setups.call_args.args[1]
    assert [str(p) for p in platforms] == ["sensor"]
    assert entry.runtime_data is poller
    client.discover.assert_awaited_once()


def test_live_grid_and_home_load_are_enabled_by_default():
    obj = coordinator()
    for reading in READINGS:
        if reading[0] in ("grid", "load"):
            assert PersonalSensor(obj, reading).entity_registry_enabled_default


def test_cached_measurements_are_stale_even_after_a_successful_http_read():
    obj = coordinator()
    obj.last_update_success = True
    obj.last_received = datetime.now(timezone.utc)
    obj.data = {
        "status": "Normal",
        "power": {"soc": 70, "observedAt": (obj.last_received - timedelta(minutes=10)).isoformat()},
    }
    assert not PersonalSensor(obj, READINGS[0]).available

    stamp = next(r for r in READINGS if r[0] == "observed_at")
    assert PersonalSensor(obj, stamp).available
    obj.data["power"]["observedAt"] = (obj.last_received + timedelta(minutes=5)).isoformat()
    assert not PersonalSensor(obj, READINGS[0]).available
    obj.data["power"].pop("observedAt")
    assert not PersonalSensor(obj, READINGS[0]).available


def test_upgrade_only_enables_grid_load_disabled_by_integration():
    from types import SimpleNamespace
    from unittest.mock import patch

    from homeassistant.helpers import entity_registry as er

    from custom_components.alphaess_personal import _enable_live_sensors

    registry = MagicMock()
    entry = SimpleNamespace(entry_id="entry", data={"site_id": "home"})
    items = [
        SimpleNamespace(
            entity_id="sensor.grid",
            unique_id="site_home_grid",
            disabled_by=er.RegistryEntryDisabler.INTEGRATION,
        ),
        SimpleNamespace(
            entity_id="sensor.load",
            unique_id="site_home_load",
            disabled_by=er.RegistryEntryDisabler.USER,
        ),
    ]
    with patch.object(er, "async_entries_for_config_entry", return_value=items):
        _enable_live_sensors(registry, entry)
    registry.async_update_entity.assert_called_once_with("sensor.grid", disabled_by=None)
