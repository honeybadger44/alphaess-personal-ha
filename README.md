# AlphaESS Personal 0.3.0

Personal portal telemetry and one explicit commissioning action. See
[installation instructions](docs/INSTALL.md) and [charge test](docs/CHARGE-TEST.md).

This version is no longer read-only: it adds only `alphaess_personal.charge_test`,
a fixed 500 W / 5 minute / 100% SOC immediate charge request. Nothing runs on
startup, polling or reload. Do not invoke it while the portal test is still running.

Combined site telemetry includes solar/battery/grid/home power, SOC, battery state,
grid connection and distinct observation/retrieval timestamps. Master/follower
identities are assigned in setup. No overlapping totals are summed.

Run development checks with `python -m pytest` and `python -m ruff check
custom_components tests scripts`. Build ZIPs with `python scripts/build_release.py`.
HA development dependencies are in requirements-dev.txt (Linux supported).

Portal authentication is adapted from funkmaster-dan/ha-alphaess-portal; upstream
MIT attribution is retained in LICENSE and the integration package.
