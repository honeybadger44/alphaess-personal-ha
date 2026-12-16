"""Login, choose a site and explicitly assign the two installed units."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import PortalAuthError, PortalClient, PortalError
from .const import DEFAULT_POLL_SECONDS, DOMAIN, NAME
from .telemetry import validate_roles


def login_schema(username=""):
    return vol.Schema(
        {
            vol.Required("username", default=username): str,
            vol.Required("password"): selector.TextSelector(
                selector.TextSelectorConfig(
                    type=selector.TextSelectorType.PASSWORD,
                )
            ),
        }
    )


class PersonalConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._sites = []
        self._site = None
        self._credentials = {}
        self._client = None

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            credentials = {
                "username": user_input["username"].strip(),
                "password": user_input["password"],
            }
            client = PortalClient(async_get_clientsession(self.hass), **credentials)
            try:
                self._sites = await client.discover()
                if not self._sites:
                    errors["base"] = "no_sites"
                else:
                    self._credentials, self._client = credentials, client
                    return await self.async_step_site()
            except PortalAuthError:
                errors["base"] = "invalid_auth"
            except PortalError:
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="user", data_schema=login_schema(), errors=errors)

    async def async_step_site(self, user_input=None):
        errors = {}
        if user_input is not None:
            site = next((s for s in self._sites if s["id"] == user_input["site_id"]), None)
            if site is None:
                errors["base"] = "invalid_site"
            elif len({d["sysSn"] for d in site["devices"]}) < 2:
                errors["base"] = "need_two_units"
            else:
                self._site = site
                await self.async_set_unique_id(site["id"])
                self._abort_if_unique_id_configured()
                return await self.async_step_roles()
        choices = {
            s["id"]: f"{s['name']} ({len(s['devices'])} units) — {s['id']}" for s in self._sites
        }
        return self.async_show_form(
            step_id="site",
            data_schema=vol.Schema(
                {
                    vol.Required("site_id"): vol.In(choices),
                }
            ),
            errors=errors,
        )

    async def async_step_roles(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                validate_roles(self._site["devices"], user_input["master"], user_input["follower"])
            except ValueError:
                errors["base"] = "invalid_roles"
            else:
                try:
                    await self._client.status(self._site["id"])
                except PortalAuthError:
                    errors["base"] = "invalid_auth"
                except PortalError:
                    errors["base"] = "unsupported_telemetry"
                else:
                    return self.async_create_entry(
                        title=f"{NAME} — {self._site['name']}",
                        data={
                            **self._credentials,
                            "site_id": self._site["id"],
                            "site_name": self._site["name"],
                            "master": user_input["master"],
                            "follower": user_input["follower"],
                        },
                        options={"poll_seconds": DEFAULT_POLL_SECONDS},
                    )
        choices = {d["sysSn"]: d["sysSn"] for d in self._site["devices"]}
        return self.async_show_form(
            step_id="roles",
            data_schema=vol.Schema(
                {
                    vol.Required("master"): vol.In(choices),
                    vol.Required("follower"): vol.In(choices),
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            credentials = {
                "username": user_input["username"].strip(),
                "password": user_input["password"],
            }
            client = PortalClient(async_get_clientsession(self.hass), **credentials)
            try:
                sites = await client.discover()
                site = next((s for s in sites if s["id"] == entry.data["site_id"]), None)
                if site is None:
                    raise ValueError("Existing site missing")
                validate_roles(site["devices"], entry.data["master"], entry.data["follower"])
            except PortalAuthError:
                errors["base"] = "invalid_auth"
            except PortalError:
                errors["base"] = "cannot_connect"
            except ValueError:
                errors["base"] = "site_not_found"
            else:
                return self.async_update_reload_and_abort(entry, data_updates=credentials)
        return self.async_show_form(
            step_id="reauth_confirm",
            errors=errors,
            data_schema=login_schema(entry.data.get("username", "")),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return PersonalOptionsFlow()


class PersonalOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        "poll_seconds",
                        default=self.config_entry.options.get(
                            "poll_seconds",
                            DEFAULT_POLL_SECONDS,
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=30, max=900)),
                }
            ),
        )
