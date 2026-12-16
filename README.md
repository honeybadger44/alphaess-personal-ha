# AlphaESS Personal — read-only milestone 1

A small personal Home Assistant integration for one AlphaESS master/follower site.
Version **0.1.1**. Requires **Home Assistant 2025.12 or newer**.

Version 0.1.1 fixes parallel-device discovery: a master ESS record's nested
`followers` are included in site counts and role choices. No additional API
requests or battery controls are added. After updating, restart HA and start
setup again so discovery is refreshed.

## Install and assign your batteries

**Start with [the installation guide](docs/INSTALL.md).** It covers GitHub upload,
HACS installation, portal login, site selection and master/follower assignment.
HACS requires a public GitHub repository. A manual-install ZIP is also provided
for use without a public repo. Nothing has been published automatically.

The metadata is prepared for `honeybadger44/alphaess-personal-ha`; change its
manifest links/codeowner if uploading under another account or name.

## What this version does

- Login using your normal homeowner portal email/password.
- Discover sites and ESS inverter serials; select your site and assign two distinct
  units as master and follower in the setup form.
- Show whole-site battery SOC and power, portal status and last response time.
- Keep master/follower identities visible as linked HA devices.
- Poll every 60 seconds, with configurable interval and failure backoff.
- Offer grid/home power as disabled-by-default sensors for later comparison.

**Read-only:** no battery controls, services, buttons, switches, number entities,
firmware changes or schedule mutations. Authentication/session renewal requires
POST; discovery and telemetry use only allowlisted GET requests.

The combined view is the portal's site view; it does not add the follower to an
already combined master reading. Individual unit telemetry is not invented. Raw
portal power signs are preserved and must be compared with the portal before
being used in automations. Missing/offline readings are unavailable, not zero.
The response timestamp records retrieval, not a verified device measurement time.

## Development

```text
python -m venv .venv
# Activate .venv with your platform's normal command.
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check custom_components tests scripts
python scripts/build_release.py
```

HA's full development requirements are intended for Linux. The offline unit suite
can also run on Windows with HA's Python modules/dependencies available; it uses
real HA classes with mocked framework/network interactions, not a running HA OS.
Never install development requirements into your live HA instance.

Release ZIPs are written to ignored `dist/`. The source-upload ZIP uses Git-tracked
files and excludes private notes, virtualenvs, Git internals and credentials. The
manual ZIP contains only the integration folder and licence.

## Verification and scope

This version is tested offline. It has not been authenticated to your live account
or installed into your HA instance by the build. The portal is a private interface
and may change. Schema differences need observation and a targeted adjustment,
not invented measurements or endpoint probes.

[Milestone 1 plan](docs/superpowers/plans/2026-12-16-milestone-1.md) is the implemented
scope. Earlier immediate-control designs in `docs/` are future research, not
features in this release. Future controls require a separate implementation step.

Authentication/client structure is adapted from
[funkmaster-dan/ha-alphaess-portal](https://github.com/funkmaster-dan/ha-alphaess-portal)
at `7ec7815f3570e048cf2e8976606894cc25d76d78`; telemetry field names/units are supported
by its original `sensor.py` at `9951519`. MIT attribution is preserved in
[LICENSE](LICENSE) and inside the distributed integration folder.
