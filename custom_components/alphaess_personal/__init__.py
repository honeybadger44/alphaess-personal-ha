"""Personal AlphaESS telemetry. No battery services or controls are registered."""

from .const import DOMAIN


async def async_setup_entry(hass, entry):
    from homeassistant.const import Platform
    from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    from .client import PortalAuthError, PortalClient, PortalError
    from .coordinator import PersonalCoordinator
    from .telemetry import validate_roles

    client = PortalClient(
        async_get_clientsession(hass), entry.data["username"], entry.data["password"]
    )
    try:
        sites = await client.discover()
        site = next((s for s in sites if s["id"] == entry.data["site_id"]), None)
        if site is None:
            raise ValueError("Selected site no longer accessible")
        validate_roles(site["devices"], entry.data["master"], entry.data["follower"])
    except PortalAuthError as exc:
        raise ConfigEntryAuthFailed("Sign in to AlphaESS again") from exc
    except (PortalError, ValueError) as exc:
        raise ConfigEntryNotReady("Cannot verify the selected site and assigned units") from exc
    coordinator = PersonalCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    registry = dr.async_get(hass)
    site_identifier = (DOMAIN, "site:" + entry.data["site_id"])
    registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={site_identifier},
        manufacturer="AlphaESS",
        name="AlphaESS Battery System",
        model="Portal whole-site view",
    )
    for role in ("master", "follower"):
        registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, "unit:" + entry.data[role])},
            serial_number=entry.data[role],
            manufacturer="AlphaESS",
            name=f"AlphaESS {role.title()} (assigned)",
            model=f"Assigned {role}",
            via_device=site_identifier,
        )
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.SENSOR])
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    from homeassistant.const import Platform

    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])
