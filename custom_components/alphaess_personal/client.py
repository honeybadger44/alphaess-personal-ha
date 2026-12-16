"""Restricted AlphaESS portal client.

Authentication adapted from ha-alphaess-portal, copyright Daniel Osborne 2026,
MIT licence. See LICENSE. The sole write exception is the fixed owner-authorized charge test.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import math
import re
from time import monotonic
from urllib.parse import quote, urlsplit

import aiohttp
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


class PortalError(Exception):
    """Sanitized connection or schema error."""


class PortalAuthError(PortalError):
    """Credentials/session require reauthentication."""


class PortalRateLimitError(PortalError):
    def __init__(self, retry_after: int = 60):
        super().__init__("Portal rate limit; retry later")
        self.retry_after = retry_after


def _trusted_endpoint(value: object) -> str:
    if not isinstance(value, str):
        raise PortalError("Invalid region response")
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        raise PortalError("Unexpected AlphaESS region endpoint") from None
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.hostname.endswith(".alphaess.com")
        or parsed.username
        or parsed.password
        or parsed.netloc.endswith(":")
        or port not in (None, 443)
        or parsed.query
        or parsed.fragment
        or parsed.path.rstrip("/") not in ("", "/api")
    ):
        raise PortalError("Unexpected AlphaESS region endpoint")
    return value.rstrip("/")


class PortalClient:
    """Authentication, allowlisted reads and one strictly fixed commissioning write."""

    def __init__(self, session: aiohttp.ClientSession, username: str, password: str):
        self.session = session
        self.username = username.strip()
        self.password = password
        self.endpoint: str | None = None
        self._token: dict | None = None
        self._expires = 0.0
        self._retry_at = 0.0
        self._lock = asyncio.Lock()
        self._headers = {
            "Client-End": "Web",
            "Client-Name": "Portal",
            "Tenant": "alphaess",
            "Accept-Language": "en-US",
        }

    async def _http(self, method: str, url: str, **kwargs):
        parsed = urlsplit(url)
        # Guard at the transport boundary, including code added in the future.
        _trusted_endpoint(f"{parsed.scheme}://{parsed.netloc}")
        allowed = (
            (
                method == "GET"
                and url == "https://platform.alphaess.com/api/users-center/users/region"
            )
            or (
                method == "GET"
                and re.fullmatch(
                    r"(?:/api)?/internal/v1/sites(?:/[^/]+/(?:devices|real-status))?", parsed.path
                )
            )
            or (
                method == "POST"
                and re.fullmatch(r"(?:/api)?/users-center/sessions(?:/refresh)?", parsed.path)
            )
        )
        test_write = (
            method == "POST"
            and self.endpoint is not None
            and url.startswith(self.endpoint + "/internal/v1/sites/")
            and re.fullmatch(r"(?:/api)?/internal/v1/sites/[^/]+/charge-control", parsed.path)
            and kwargs.get("json")
            == {"power": 500, "targetSoc": 100, "duration": 5, "strategy": "Charge"}
        )
        if not (allowed or test_write) or parsed.query or parsed.fragment:
            raise PortalError("Read-only client refused request")
        if monotonic() < self._retry_at:
            raise PortalRateLimitError(max(1, math.ceil(self._retry_at - monotonic())))
        try:
            async with self.session.request(
                method,
                url,
                headers=dict(self._headers),
                timeout=aiohttp.ClientTimeout(total=25),
                allow_redirects=False,
                **kwargs,
            ) as response:
                if response.status in (401, 403):
                    raise PortalAuthError("Portal authentication rejected")
                if response.status == 429:
                    try:
                        delay = max(60, int(response.headers.get("Retry-After", "60")))
                    except (ValueError, TypeError):
                        delay = 60
                    self._retry_at = monotonic() + delay
                    raise PortalRateLimitError(delay)
                if not 200 <= response.status < 300:
                    raise PortalError(f"Portal HTTP {response.status}")
                raw = await response.read()
                if test_write and not raw:
                    return None
                if len(raw) > 1_048_576:
                    raise PortalError("Portal response too large")
                return json.loads(raw)
        except (aiohttp.ClientError, TimeoutError):
            raise PortalError("Cannot connect to the AlphaESS portal") from None
        except (ValueError, UnicodeError):
            raise PortalError("Invalid portal JSON response") from None

    def _set_token(self, data):
        if not isinstance(data, dict) or not all(
            isinstance(data.get(k), str) and data[k] for k in ("accessToken", "refreshToken")
        ):
            raise PortalAuthError("Invalid portal session")
        expiry = data.get("expiresIn")
        try:
            valid = type(expiry) in (int, float) and math.isfinite(expiry) and expiry > 0
        except OverflowError:
            valid = False
        if not valid:
            raise PortalAuthError("Invalid portal session expiry")
        self._token = data
        self._expires = monotonic() + max(0, expiry - 60)
        self._headers["Authorization"] = "Bearer " + data["accessToken"]

    async def _login(self):
        self._headers.pop("Authorization", None)
        route = await self._http(
            "GET",
            "https://platform.alphaess.com/api/users-center/users/region",
            params={"usernameOrEmail": self.username},
        )
        self.endpoint = _trusted_endpoint(
            route.get("endPoint") if isinstance(route, dict) else None
        )
        padder = padding.PKCS7(128).padder()
        raw = padder.update(self.password.encode()) + padder.finalize()
        encryptor = Cipher(
            algorithms.AES(hashlib.sha256(self.username.encode()).digest()),
            modes.CBC(hashlib.md5(self.username.encode()).digest()),
        ).encryptor()
        encrypted = base64.b64encode(encryptor.update(raw) + encryptor.finalize()).decode()
        self._set_token(
            await self._http(
                "POST",
                self.endpoint + "/users-center/sessions",
                json={
                    "type": "password",
                    "email": self.username,
                    "password": encrypted,
                },
            )
        )

    async def _refresh(self):
        try:
            self._set_token(
                await self._http(
                    "POST",
                    self.endpoint + "/users-center/sessions/refresh",
                    json={"refreshToken": self._token["refreshToken"]},
                )
            )
        except PortalAuthError:
            self._token = None
            self._headers.pop("Authorization", None)
            raise

    async def _get(self, path: str):
        async with self._lock:
            if self._token is None:
                await self._login()
            elif monotonic() >= self._expires:
                await self._refresh()
            try:
                return await self._http("GET", self.endpoint + path)
            except PortalAuthError:
                await self._refresh()
                return await self._http("GET", self.endpoint + path)

    async def discover(self) -> list[dict]:
        sites = await self._get("/internal/v1/sites")
        if not isinstance(sites, list):
            raise PortalError("Unexpected sites schema")
        found = []
        for site in sites:
            if not isinstance(site, dict) or not isinstance(site.get("id"), (str, int)):
                raise PortalError("Unexpected site identity schema")
            site_id = str(site["id"])
            data = await self._get(f"/internal/v1/sites/{quote(site_id, safe='')}/devices")
            devices = data.get("ess") if isinstance(data, dict) else None
            if not isinstance(devices, list) or any(
                not isinstance(d, dict) or not isinstance(d.get("sysSn"), str) or not d["sysSn"]
                for d in devices
            ):
                raise PortalError("Unexpected devices schema")
            if devices:
                # Parallel installations return a top-level master with its units
                # in followers, rather than one top-level ESS record per unit.
                units = {}
                for master in devices:
                    followers = master.get("followers")
                    if followers is None:
                        followers = []
                    if not isinstance(followers, list) or any(
                        not isinstance(d, dict)
                        or not isinstance(d.get("sysSn"), str)
                        or not d["sysSn"]
                        for d in followers
                    ):
                        raise PortalError("Unexpected followers schema")
                    for unit in (master, *followers):
                        units.setdefault(unit["sysSn"], unit)
                found.append(
                    {
                        "id": site_id,
                        "name": str(site.get("name") or "AlphaESS site"),
                        "devices": list(units.values()),
                    }
                )
        return found

    async def status(self, site_id: str) -> dict:
        data = await self._get(f"/internal/v1/sites/{quote(str(site_id), safe='')}/real-status")
        if not isinstance(data, dict) or not isinstance(data.get("power"), dict):
            raise PortalError("Unsupported telemetry schema")
        return data

    async def charge_test(self, site_id: str):
        """One exact owner-authorized commissioning request; no write retries."""
        async with self._lock:
            if self._token is None:
                await self._login()
            elif monotonic() >= self._expires:
                await self._refresh()
            return await self._http(
                "POST",
                self.endpoint + f"/internal/v1/sites/{quote(str(site_id), safe='')}/charge-control",
                json={"power": 500, "targetSoc": 100, "duration": 5, "strategy": "Charge"},
            )
