"""Source-backed site readings. Never aggregate overlapping master/follower data."""

import math
from datetime import datetime, timezone


def observed_time(data: dict) -> datetime | None:
    power = data.get("power")
    value = power.get("observedAt") if isinstance(power, dict) else None
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value)
        return stamp.astimezone(timezone.utc) if stamp.tzinfo is not None else None
    except ValueError:
        return None


def battery_state(data: dict) -> str | None:
    value = numeric_reading(data, "battery")
    if value is None:
        return None
    return "discharging" if value > 0 else "charging" if value < 0 else "idle"


def numeric_reading(data: dict, key: str) -> float | int | None:
    if data.get("status") != "Normal":
        return None
    power = data.get("power")
    value = power.get(key) if isinstance(power, dict) else None
    try:
        valid = type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        return None
    if key == "soc" and not 0 <= value <= 100:
        return None
    return value


def validate_roles(devices: list[dict], master: str, follower: str) -> None:
    serials = {d.get("sysSn") for d in devices}
    if master == follower:
        raise ValueError("Master and follower must be different")
    if master not in serials or follower not in serials:
        raise ValueError("Both units must belong to the selected site")
