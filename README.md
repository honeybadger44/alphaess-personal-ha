# AlphaESS Personal HA

A personal Home Assistant integration for Kip's AlphaESS SMILE-G3-B5
master/follower battery installation. A fresh project, independent of the
general-purpose `homeassistant-alphaESS` integration.

## Status

Repository foundation only. No installable integration, API client, sensors or
control actions have been implemented yet. Do not copy this directory into Home
Assistant expecting it to run. No inverter or Home Assistant settings were changed
while creating this project.

## What this should do

- Present one battery system, with master and follower identifiable underneath.
- Show battery SOC, stored energy, battery power and charge/discharge state.
- Charge or discharge now for a specified number of minutes, ending earlier at
  the upper/lower SOC target, with requested battery-discharge power.
- Show effective timing, SOC limit and supported power together. Leave recurring
  schedules untouched; a recurring schedule editor is outside v1.
- Distinguish requested, accepted, verified, failed and unknown command outcomes.
- Keep individual unit readings and technical information available as diagnostics.
- Omit trees planted, carbon equivalents, unused EV features and duplicate entities.

Correct aggregation and trustworthy control take priority over entity count.
Combining two reported numbers is not automatically correct for this parallel
installation. Missing or stale readings must not become plausible-looking zeros.

## Starting points

- [Simplest personal build plan](docs/simplest-build-plan.md) — current direction:
  adapt the small portal integration, add immediate charge and essential telemetry.
- [Immediate-control design](docs/immediate-control-design.md)
- [Immediate-control delivery plan](docs/immediate-control-plan.md)
- [16 December research findings](docs/immediate-control-research-20261216.md)
- [Requirements and proposed architecture](docs/project-brief.md)
- [API evidence and unresolved immediate controls](docs/api-evidence.md)
- [Implementation backlog](docs/backlog.md)
- [Development instructions](AGENTS.md)

## Layout

```text
custom_components/alphaess_personal/   Reserved HA integration location
docs/                                Requirements, evidence and development backlog
tests/                               Reserved for offline behavioural tests
private/                             Ignored local configuration and captures
```

The proposed HA domain is `alphaess_personal`, separate from the existing
`alphaess` domain. There are no runtime dependencies yet. Credentials belong in
HA's config entry once implemented; development credentials and serial mappings
belong only in ignored local files. No credentials were copied from the parent
research project.

This is a local Git repository with no remote configured. Publishing or installing
it into the live HA instance is a separate step.
