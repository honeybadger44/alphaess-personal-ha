"""Exercise HTTP behaviour without contacting any account or device."""

import json
from unittest.mock import patch

import pytest

from custom_components.alphaess_personal.client import (
    PortalAuthError,
    PortalClient,
    PortalError,
    PortalRateLimitError,
)


class Response:
    def __init__(self, data, status=200, headers=None):
        self.data = data
        self.status = status
        self.headers = headers or {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def read(self):
        return json.dumps(self.data).encode()


class Session:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return self.responses.pop(0)


TOKEN = {"accessToken": "test-access", "refreshToken": "test-refresh", "expiresIn": 3600}


def make_client(*responses):
    session = Session(
        [Response({"endPoint": "https://test.alphaess.com/api"}), Response(TOKEN), *responses]
    )
    return PortalClient(session, "owner@example.invalid", "test-password"), session


async def test_discovery_and_status_only_use_reads_after_login():
    client, session = make_client(
        Response([{"id": "site-1", "name": "Home"}]),
        Response({"ess": [{"sysSn": "MASTER"}, {"sysSn": "FOLLOWER"}]}),
        Response({"status": "Normal", "power": {"soc": 76, "battery": 2500}}),
    )
    sites = await client.discover()
    assert sites[0]["devices"] == [{"sysSn": "MASTER"}, {"sysSn": "FOLLOWER"}]
    assert (await client.status("site-1"))["power"]["soc"] == 76
    assert [method for method, _, _ in session.calls] == ["GET", "POST", "GET", "GET", "GET"]
    assert all(call[2]["allow_redirects"] is False for call in session.calls)
    assert not hasattr(client, "discharge") and not hasattr(client, "stop")


async def test_control_request_is_blocked_before_network():
    client, session = make_client()
    with pytest.raises(PortalError, match="Read-only"):
        await client._http(
            "POST", "https://test.alphaess.com/api/internal/v1/sites/a/charge-control"
        )
    assert not session.calls


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://test.alphaess.com/api",
        "https://alphaess.com.attacker.invalid/api",
        "https://test.alphaess.com@attacker.invalid/api",
        "https://test.alphaess.com:8443/api",
        "https://test.alphaess.com:not-a-port/api",
    ],
)
async def test_untrusted_region_never_receives_password(endpoint):
    session = Session([Response({"endPoint": endpoint})])
    with pytest.raises(PortalError):
        await PortalClient(session, "owner@example.invalid", "secret").discover()
    assert len(session.calls) == 1


async def test_redirect_is_not_followed_and_is_not_success():
    client, session = make_client()
    session.responses = [Response({}, 302, {"Location": "https://attacker.invalid/"})]
    with pytest.raises(PortalError):
        await client.discover()
    assert len(session.calls) == 1


async def test_rejected_login_requires_reauthentication():
    client, session = make_client()
    session.responses[1] = Response({}, 401)
    with pytest.raises(PortalAuthError):
        await client.discover()
    assert len(session.calls) == 2


async def test_rate_limit_blocks_all_requests_until_deadline():
    client, session = make_client()
    session.responses = [Response({}, 429, {"Retry-After": "120"})]
    with patch("custom_components.alphaess_personal.client.monotonic", return_value=100):
        with pytest.raises(PortalRateLimitError) as exc:
            await client.discover()
        assert exc.value.retry_after == 120
        with pytest.raises(PortalRateLimitError):
            await client.discover()
    assert len(session.calls) == 1


async def test_wrong_schema_is_not_treated_as_success():
    client, _ = make_client(Response({"error": "no sites"}))
    with pytest.raises(PortalError):
        await client.discover()


async def test_read_401_refreshes_session_once_without_writes_to_devices():
    client, session = make_client(
        Response({}, 401),
        Response(TOKEN),
        Response({"status": "Normal", "power": {"soc": 50}}),
    )
    assert (await client.status("site"))["power"]["soc"] == 50
    posts = [url for method, url, _ in session.calls if method == "POST"]
    assert all(
        url.endswith(("/users-center/sessions", "/users-center/sessions/refresh")) for url in posts
    )


async def test_status_rejects_missing_power_schema():
    client, _ = make_client(Response({"status": "Normal"}))
    with pytest.raises(PortalError, match="schema"):
        await client.status("site")


def test_unrepresentable_expiry_is_reported_as_invalid_session():
    client, _ = make_client()
    with pytest.raises(PortalAuthError):
        client._set_token({**TOKEN, "expiresIn": 10**400})


async def test_verified_charge_payload_accepts_empty_success_response():
    class Empty(Response):
        async def read(self):
            return b""

    client, session = make_client(Empty(None, status=204))
    assert await client.charge_test("home") is None
    method, url, kwargs = session.calls[-1]
    assert method == "POST" and url.endswith("/sites/home/charge-control")
    assert kwargs["json"] == {"strategy": "Charge", "power": 500, "duration": 5, "targetSoc": 100}


async def test_other_charge_payload_is_blocked():
    client, session = make_client()
    client.endpoint = "https://test.alphaess.com/api"
    with pytest.raises(PortalError):
        await client._http(
            "POST",
            client.endpoint + "/internal/v1/sites/home/charge-control",
            json={"strategy": "Charge", "power": 1000, "duration": 5, "targetSoc": 100},
        )
    assert not session.calls


async def test_nested_parallel_follower_is_discovered_with_master():
    from custom_components.alphaess_personal.telemetry import validate_roles

    master = {
        "sysSn": "SYNTHETIC-MASTER",
        "followers": [{"sysSn": "SYNTHETIC-FOLLOWER", "model": "SMILE-G3-B5"}],
    }
    client, session = make_client(
        Response([{"id": "home", "name": "Test home"}]), Response({"ess": [master], "others": []})
    )
    sites = await client.discover()
    devices = sites[0]["devices"]
    assert [d["sysSn"] for d in devices] == ["SYNTHETIC-MASTER", "SYNTHETIC-FOLLOWER"]
    validate_roles(devices, "SYNTHETIC-MASTER", "SYNTHETIC-FOLLOWER")
    assert len(session.calls) == 4  # No extra device requests needed.


async def test_follower_repeated_in_flat_list_is_not_counted_twice():
    follower = {"sysSn": "F"}
    client, _ = make_client(
        Response([{"id": "home"}]),
        Response({"ess": [{"sysSn": "M", "followers": [follower]}, follower]}),
    )
    assert [d["sysSn"] for d in (await client.discover())[0]["devices"]] == ["M", "F"]


@pytest.mark.parametrize("followers", [{"sysSn": "F"}, [None], [{"model": "unknown"}]])
async def test_invalid_nested_follower_schema_is_not_silently_dropped(followers):
    client, _ = make_client(
        Response([{"id": "home"}]), Response({"ess": [{"sysSn": "M", "followers": followers}]})
    )
    with pytest.raises(PortalError, match="schema"):
        await client.discover()
