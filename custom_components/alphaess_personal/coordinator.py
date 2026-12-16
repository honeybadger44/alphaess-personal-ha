"""One status read for the entire site; failed reads invalidate telemetry."""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import PortalAuthError, PortalError
from .const import DEFAULT_POLL_SECONDS, DOMAIN


class PersonalCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client):
        self.entry = entry
        self.client = client
        self.last_received = None
        self._failures = 0
        self.charge_test_lock = asyncio.Lock()
        self.charge_test_attempted = False
        self._normal_interval = entry.options.get("poll_seconds", DEFAULT_POLL_SECONDS)
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=self._normal_interval),
        )

    async def _async_update_data(self):
        try:
            data = await self.client.status(self.entry.data["site_id"])
        except PortalAuthError as exc:
            raise ConfigEntryAuthFailed("Sign in to AlphaESS again") from exc
        except PortalError as exc:
            self._failures += 1
            seconds = max(
                self._normal_interval,
                min(900, 60 * 2 ** min(self._failures - 1, 4)),
                getattr(exc, "retry_after", 0),
            )
            self.update_interval = timedelta(seconds=seconds)
            raise UpdateFailed("Cannot read AlphaESS portal; backing off") from exc
        self._failures = 0
        self.last_received = datetime.now(timezone.utc)
        self.update_interval = timedelta(seconds=self._normal_interval)
        return data
