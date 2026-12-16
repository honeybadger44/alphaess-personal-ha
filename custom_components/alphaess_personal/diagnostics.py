"""Shape-only diagnostics; never return tokens, credentials or raw account responses."""

from .telemetry import observed_time


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    data = coordinator.data or {}
    power = data.get("power") if isinstance(data.get("power"), dict) else {}
    return {
        "milestone": "fixed_charge_test",
        "last_update_success": coordinator.last_update_success,
        "poll_seconds": coordinator._normal_interval,
        "response_keys": sorted(data),
        "power_fields": {key: type(value).__name__ for key, value in power.items()},
        "roles_assigned": {role: bool(entry.data.get(role)) for role in ("master", "follower")},
        "site_membership_checked": True,
        "measurement_timestamp_available": observed_time(data) is not None,
    }
