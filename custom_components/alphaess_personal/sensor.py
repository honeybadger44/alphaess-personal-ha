"""Minimal whole-site telemetry; no per-unit sums or state-changing entities."""

from datetime import datetime, timezone

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.helpers.entity import DeviceInfo, EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .telemetry import numeric_reading

# Fields and W/% units from the portal reference's original sensor.py (9951519).
READINGS = (
    ("soc", "Battery state of charge", "%", SensorDeviceClass.BATTERY),
    ("battery", "Battery power", "W", SensorDeviceClass.POWER),
    ("grid", "Grid power", "W", SensorDeviceClass.POWER),
    ("load", "Home load", "W", SensorDeviceClass.POWER),
    ("status", "Portal system status", None, None),
    ("last_received", "Last portal response", None, SensorDeviceClass.TIMESTAMP),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([PersonalSensor(entry.runtime_data, reading) for reading in READINGS])


class PersonalSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, reading):
        super().__init__(coordinator)
        (
            self.key,
            self._attr_name,
            self._attr_native_unit_of_measurement,
            self._attr_device_class,
        ) = reading
        self._attr_unique_id = f"site_{coordinator.entry.data['site_id']}_{self.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "site:" + coordinator.entry.data["site_id"])},
            manufacturer="AlphaESS",
            name="AlphaESS Battery System",
            model="Portal whole-site view",
        )
        if self.key not in ("status", "last_received"):
            self._attr_state_class = SensorStateClass.MEASUREMENT
        else:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        # Grid/home metering is not yet established for this installation.
        if self.key in ("grid", "load"):
            self._attr_entity_registry_enabled_default = False

    @property
    def native_value(self):
        if self.key == "last_received":
            return self.coordinator.last_received
        if self.key == "status":
            value = (self.coordinator.data or {}).get("status")
            return value if isinstance(value, str) and value else None
        return numeric_reading(self.coordinator.data or {}, self.key)

    @property
    def available(self):
        received = self.coordinator.last_received
        if received is None or not self.coordinator.last_update_success:
            return False
        age = (datetime.now(timezone.utc) - received).total_seconds()
        if age > max(180, self.coordinator._normal_interval * 3):
            return False
        return self.native_value is not None

    @property
    def extra_state_attributes(self):
        received = self.coordinator.last_received
        attrs = {
            "scope": "whole_site",
            "master_serial": self.coordinator.entry.data["master"],
            "follower_serial": self.coordinator.entry.data["follower"],
            "last_response_received": received.isoformat() if received else None,
            "measurement_timestamp": "not exposed by this mapping",
        }
        if self.key in ("battery", "grid"):
            attrs["sign_convention"] = "Raw portal sign; verify direction against the portal"
        return attrs
