"""An explicitly invoked, fixed commissioning test; never scheduled or renewed."""

from datetime import datetime, timezone

import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError

from .client import PortalError
from .const import DOMAIN
from .telemetry import numeric_reading, observed_time


async def perform_charge_test(coordinator):
    if coordinator.charge_test_lock.locked() or coordinator.charge_test_attempted:
        raise HomeAssistantError(
            "This test was already attempted. Check the portal; do not repeat it."
        )
    async with coordinator.charge_test_lock:
        try:
            data = await coordinator.client.status(coordinator.entry.data["site_id"])
        except PortalError:
            raise HomeAssistantError(
                "Cannot verify current status; no charge request sent"
            ) from None
        power = data.get("power", {})
        stamp = observed_time(data)
        soc = numeric_reading(data, "soc")
        if (
            stamp is None
            or not -60 <= (datetime.now(timezone.utc) - stamp).total_seconds() <= 180
            or soc is None
            or soc >= 100
            or power.get("gridStatus") != "ON_GRID"
            or power.get("dispatching") is not False
            or power.get("isDispatch") is not False
            or power.get("calibrating") is not False
        ):
            raise HomeAssistantError(
                "Test requires fresh, normal, on-grid data without another dispatch/calibration"
            )
        # Mark BEFORE sending: even an error may mean the server executed the write.
        coordinator.charge_test_attempted = True
        try:
            await coordinator.client.charge_test(coordinator.entry.data["site_id"])
        except PortalError:
            raise HomeAssistantError(
                "Charge request outcome unknown/rejected. Check the portal; it will not be retried."
            ) from None
        await coordinator.async_request_refresh()


def register_actions(hass):
    if hass.services.has_service(DOMAIN, "charge_test"):
        return

    async def run(call):
        entry = hass.config_entries.async_get_entry(call.data["config_entry_id"])
        coordinator = getattr(entry, "runtime_data", None) if entry else None
        if (
            entry is None
            or entry.domain != DOMAIN
            or entry.state != ConfigEntryState.LOADED
            or coordinator is None
        ):
            raise HomeAssistantError("Select a loaded AlphaESS Personal integration entry")
        await perform_charge_test(coordinator)

    hass.services.async_register(
        DOMAIN,
        "charge_test",
        run,
        schema=vol.Schema(
            {
                vol.Required("config_entry_id"): str,
            }
        ),
    )
