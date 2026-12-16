"""Source-backed site readings. Never aggregate overlapping master/follower data."""

import math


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
