# Offline tests

Run `python -m pytest` after installing `requirements-dev.txt` into a development
venv (Linux is the supported full HA development platform). Tests use synthetic
portal responses and real HA classes with mocked framework interactions.
No account/device/HA-server requests are made. Coverage includes read-only HTTP
guards, discovery, role assignment, telemetry validity, flow errors, reauth,
poll failures, sensor availability, lifecycle and HACS packaging.

A passing suite is not a claim of live-account or HA OS commissioning.
