"""Personal AlphaESS telemetry with one explicitly invoked fixed charge test."""

from .const import DOMAIN


def _enable_live_sensors(registry, entry):
    from homeassistant.helpers import entity_registry as er

    ids = {f"site_{entry.data['site_id']}_{key}" for key in ("grid", "load")}
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.unique_id in ids and entity.disabled_by == er.RegistryEntryDisabler.INTEGRATION:
            registry.async_update_entity(entity.entity_id, disabled_by=None)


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
    from homeassistant.helpers import entity_registry as er

    _enable_live_sensors(er.async_get(hass), entry)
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
    from .actions import register_actions

    register_actions(hass)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    from homeassistant.const import Platform

    return await hass.config_entries.async_unload_platforms(entry, [Platform.SENSOR])
