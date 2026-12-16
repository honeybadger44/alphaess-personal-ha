from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from custom_components.alphaess_personal.client import PortalAuthError, PortalError
from custom_components.alphaess_personal.config_flow import PersonalConfigFlow

SITES = [
    {
        "id": "home",
        "name": "My home",
        "devices": [
            {"sysSn": "MASTER"},
            {"sysSn": "FOLLOWER"},
        ],
    }
]


def flow():
    obj = PersonalConfigFlow()
    obj.hass = MagicMock()
    obj.context = {}
    obj.async_set_unique_id = AsyncMock()
    obj._abort_if_unique_id_configured = MagicMock()
    return obj


async def test_login_site_and_role_assignment():
    obj = flow()
    client = MagicMock(
        discover=AsyncMock(return_value=SITES),
        status=AsyncMock(
            return_value={
                "status": "Normal",
                "power": {"soc": 76},
            }
        ),
    )
    with (
        patch("custom_components.alphaess_personal.config_flow.PortalClient", return_value=client),
        patch("custom_components.alphaess_personal.config_flow.async_get_clientsession"),
    ):
        first = await obj.async_step_user(
            {"username": " owner@example.invalid ", "password": "test"}
        )
    assert first["step_id"] == "site"
    result = await obj.async_step_site({"site_id": "home"})
    assert result["step_id"] == "roles"
    result = await obj.async_step_roles({"master": "MASTER", "follower": "FOLLOWER"})
    assert result["type"] == "create_entry"
    assert result["data"] == {
        "username": "owner@example.invalid",
        "password": "test",
        "site_id": "home",
        "site_name": "My home",
        "master": "MASTER",
        "follower": "FOLLOWER",
    }
    client.status.assert_awaited_once_with("home")
    obj.async_set_unique_id.assert_awaited_once_with("home")


async def test_roles_cannot_alias_or_use_another_site():
    obj = flow()
    obj._sites = SITES
    obj._site = SITES[0]
    for master, follower in (("MASTER", "MASTER"), ("MASTER", "OTHER")):
        result = await obj.async_step_roles({"master": master, "follower": follower})
        assert result["errors"]["base"] == "invalid_roles"


async def test_removed_site_selection_rejected():
    obj = flow()
    obj._sites = SITES
    result = await obj.async_step_site({"site_id": "other"})
    assert result["errors"]["base"] == "invalid_site"


async def test_login_errors_are_clear_and_sanitized():
    for exception, expected in (
        (PortalAuthError("secret"), "invalid_auth"),
        (PortalError("secret"), "cannot_connect"),
    ):
        obj = flow()
        with (
            patch("custom_components.alphaess_personal.config_flow.PortalClient") as cls,
            patch("custom_components.alphaess_personal.config_flow.async_get_clientsession"),
        ):
            cls.return_value.discover = AsyncMock(side_effect=exception)
            result = await obj.async_step_user({"username": "test", "password": "secret"})
        assert result["errors"]["base"] == expected


async def test_no_sites_or_single_unit_cannot_be_assigned_as_parallel_pair():
    obj = flow()
    obj._sites = [{"id": "single", "name": "Only one", "devices": [{"sysSn": "M"}]}]
    result = await obj.async_step_site({"site_id": "single"})
    assert result["errors"]["base"] == "need_two_units"


async def test_reauthentication_checks_existing_membership():
    obj = flow()
    obj._reauth_entry = SimpleNamespace(
        data={"site_id": "home", "master": "MASTER", "follower": "FOLLOWER"}
    )
    obj._get_reauth_entry = MagicMock(return_value=obj._reauth_entry)
    obj.async_update_reload_and_abort = MagicMock(return_value={"type": "abort"})
    with (
        patch("custom_components.alphaess_personal.config_flow.PortalClient") as cls,
        patch("custom_components.alphaess_personal.config_flow.async_get_clientsession"),
    ):
        cls.return_value.discover = AsyncMock(return_value=[])
        result = await obj.async_step_reauth_confirm({"username": "wrong", "password": "test"})
    assert result["errors"]["base"] == "site_not_found"
    obj.async_update_reload_and_abort.assert_not_called()
