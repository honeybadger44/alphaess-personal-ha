from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.alphaess_personal.actions import perform_charge_test
from custom_components.alphaess_personal.client import PortalError


def coordinator():
    import asyncio

    obj = MagicMock()
    obj.entry.data = {"site_id": "home"}
    obj.charge_test_lock = asyncio.Lock()
    obj.charge_test_attempted = False
    obj.client.status = AsyncMock(
        return_value={
            "status": "Normal",
            "power": {
                "soc": 50,
                "gridStatus": "ON_GRID",
                "dispatching": False,
                "isDispatch": False,
                "calibrating": False,
                "observedAt": datetime.now(timezone.utc).isoformat(),
            },
        }
    )
    obj.client.charge_test = AsyncMock()
    obj.async_request_refresh = AsyncMock()
    return obj


async def test_exact_test_is_one_shot_and_refresh_does_not_repeat_write():
    obj = coordinator()
    await perform_charge_test(obj)
    obj.client.charge_test.assert_awaited_once_with("home")
    with pytest.raises(HomeAssistantError):
        await perform_charge_test(obj)
    obj.client.charge_test.assert_awaited_once()


async def test_unknown_write_outcome_cannot_be_retried():
    obj = coordinator()
    obj.client.charge_test.side_effect = PortalError("timeout")
    with pytest.raises(HomeAssistantError):
        await perform_charge_test(obj)
    with pytest.raises(HomeAssistantError):
        await perform_charge_test(obj)
    obj.client.charge_test.assert_awaited_once()


async def test_existing_dispatch_blocks_test():
    obj = coordinator()
    obj.client.status.return_value["power"]["dispatching"] = True
    with pytest.raises(HomeAssistantError):
        await perform_charge_test(obj)
    obj.client.charge_test.assert_not_awaited()


@pytest.mark.parametrize(
    "key,value",
    [
        ("observedAt", None),
        ("observedAt", "2000-01-01T00:00:00Z"),
        ("gridStatus", "OFF_GRID"),
        ("calibrating", True),
        ("isDispatch", True),
        ("isDispatch", None),
        ("soc", 100),
        ("soc", None),
    ],
)
async def test_unsafe_or_unknown_preflight_cannot_send(key, value):
    obj = coordinator()
    obj.client.status.return_value["power"][key] = value
    with pytest.raises(HomeAssistantError):
        await perform_charge_test(obj)
    obj.client.charge_test.assert_not_awaited()
    assert obj.charge_test_attempted is False
