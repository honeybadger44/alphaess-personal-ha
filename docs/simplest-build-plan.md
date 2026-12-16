# Simplest personal build

16 December 2026. Current implementation direction; supersedes the earlier
from-scratch module decomposition. Planning only: no runtime code changed.

## Decision

Adapt the small `funkmaster-dan/ha-alphaess-portal` integration into this independent
personal repository. Do not write HA plumbing from scratch or strip down the large
`CharlesGillanders/homeassistant-alphaESS` integration.

At the inspected revisions the old integration contains 17 Python files / 8,330
lines; the portal integration contains 8 / 398. These counts exclude tests and
translations and indicate scope, not code quality. The portal source already has
normal account login/session refresh, config flow, site discovery, immediate
discharge, Stop, status polling and error backoff.

Keep domain `alphaess_personal`. Preserve the MIT notice for reused portal code
(Daniel Osborne, 2026). Source pin:
`7ec7815f3570e048cf2e8976606894cc25d76d78`.

The old integration is a reference for field meanings only. Its schedule client,
entity catalogue and per-slot control machinery are not part of this build.

## Personal scope

- One account and one selected AlphaESS site containing this master/follower pair.
- One system device. Individual unit details are diagnostic attributes initially.
- Three actions: charge now, discharge now, Stop.
- Action inputs: duration in minutes, upper/lower target SOC, discharge battery
  power in W; charge power only as required/supported by the verified API.
- First of duration/SOC ends the override. Backend expiry is mandatory so HA need
  not remain online to enforce the time limit. Confirm SOC release semantics.
- Essential sensors: system SOC, signed battery power, observed battery state and
  control status. Freshness/last update and last result can be attributes.
- Add stored energy only if capacity scope is established. Other daily energy,
  grid, solar and house readings are deferred until useful and trustworthy.
- One compact personal dashboard after actions and readings work. No presets,
  recurring schedule editor, generic aggregation engine or feature framework.

No support work for other models, regions, installations or migrations from old
versions. Keep normal login/session handling because this installation needs it.
Do not hardcode credentials or commit the owner's identifiers.

## Implementation order

### 1. Resolve the small remaining API gaps

Confirm the exact Charge Now request/status values, accepted parameter ranges,
remote expiry, SOC early termination, cancellation and site scope. Use current
portal documentation/code and synthetic fixtures; do not guess charge values from
the discharge mapping. If account data is necessary, use a separately requested
normal read-only session or redacted capture. No control submission in this step.

Confirm which site-level SOC/power fields already include the follower. Prefer
these authoritative totals over calculating new ones. If a required field needs
combining, document the rule for this installation only; never sum overlapping
master and follower values.

### 2. Adapt the existing small base

Copy the required source with its licence notice and rename its domain, identifiers
and translations consistently. Keep client, coordinator, config flow and entity
base. Remove YAML import/old-version migration, especially the setup loop that
deletes sensor registry entries; we are adding sensors and have no legacy registry
to clean. Remove the original discharge-only switch and number-entity surface when
replacing it with the three actions. Keep personal power/duration limits in config
options as needed, without a large matrix of capability settings.

Keep the implementation flat: existing client/coordinator/config/entity files,
one actions module, one sensor module, manifest and translations. Do not add
separate adapter registries or a multi-module control framework unless actual
behaviour becomes too complex to understand in those files. Check the base's
imports against declared runtime dependencies before installation.

### 3. Add charge/discharge/Stop and essential readings

Use the verified site-scoped immediate route. Validate positive bounded duration,
directional SOC and supported power. Serialize starts/stops. Do not round to
quarter-hours, edit schedules, silently renew a run or automatically replay a write
after a timeout. A timeout is an unknown outcome until a status read resolves it.

Read actual remote state. Startup/polling/reload must not start or extend a run.
Use source timestamps where available; do not make stale/missing data look current.
Do not infer physical discharge just from request acceptance.

Prefer native SOC termination. If the backend holds the override idle at target,
implement a deliberate Stop only for a reliably identified owned run. If neither
can provide the requested early end, report that limit before enabling the feature.
No generic mode restoration or saved-schedule replay is needed.

### 4. Check the behaviour that matters

Offline tests with fake transport/time cover exact charge/discharge/Stop mapping,
15:42 starting immediately with the entered duration, SOC/power validation, early
target/expiry, timeout without replay, restart without renewal, stale data and no
master/follower double-counting. Assert zero schedule-write calls.

Check HA config flow/action registration and dependency setup in an isolated test
instance. Then propose one bounded owner-approved live demonstration with explicit
limits and Stop. Readback and physical power changes are separate observations.
Install into the real HA instance only when requested.

## Good enough

The owner can issue one charge or discharge request with the desired bounds, see
whether the site accepted/started/finished it, stop it, and see accurate system SOC
and battery power. Existing schedules survive. No menus of unrelated entities and
no requirement to maintain HA uptime for the remote duration bound.

Retain these essentials even in a personal build: finite server duration, validated
power/SOC, unknown-outcome handling, correct site targeting, secret redaction and
accurate field scope. General-purpose compatibility work is unnecessary.
