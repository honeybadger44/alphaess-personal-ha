# API evidence and immediate controls

Initial baseline checked 14 December 2026. Updated 16 December; no device or
authenticated cloud requests were sent.

## 16 December update

AlphaESS portal documentation confirms one-off Charge Now and Discharge Now with
power, SOC, end time and Stop. A pinned independent portal client supplies a
site-scoped discharge/status/Stop contract, separate from Open API schedules.
The charge request discriminator, backend SOC termination semantics, owner-site
targeting and full telemetry schema still need confirmation. Read the current
[research findings](immediate-control-research-20261216.md),
[design](immediate-control-design.md) and [plan](immediate-control-plan.md).

The baseline below records what was known on 14 December; the discharge endpoint
gap has since narrowed. It is not evidence that immediate control is unavailable.

## 14 December baseline

- The owner reports API controls for charge now and discharge now. These are
  priority requirements; their exact endpoints and request contracts have not
  yet been located and confirmed for this integration.
- The parent's private November urgent-charge capture records a successful legacy
  schedule update, configuration readback and eventual restoration. It establishes
  historical cloud scheduling for the master, not a dedicated immediate API.
- The local `homeassistant-alphaESS` reference is v0.9.0, commit `d0494ff`, and uses
  `alphaessopenapi==0.0.21`. Its duration helper rounds forward to a quarter-hour.
- The reviewed upstream Open API reference lists fixed-slot and periodic schedule
  endpoints. It does not establish the dedicated immediate controls reported by
  the owner. This is a documentation gap, not proof those controls do not exist.
- Older parent research identifies a local installer fast-charge path, but explicitly
  says it was not demonstrated working on the owner's LAN. It must not be promoted
  into a verified cloud API, nor copied as a command implementation.

## Establish before implementing immediate controls

1. Which API exposes each action: supported Open API, another authenticated cloud
   API, or a supported local interface? Obtain exact documented endpoint names.
2. Authentication and permissions for this installation; no credential guessing.
3. Valid direction, SOC, power, duration/expiry and stop parameters and units.
4. Master-only versus per-inverter targeting in this parallel installation.
5. Interaction with normal mode, existing schedules, reserve and export limits.
6. Readback/status available after acceptance; how physical response can be checked.
7. Timeout semantics. A timed-out write must not be retried automatically or shown
   as a confirmed failure if it could already have executed.

No endpoint names, enable values or generic mode codes should be guessed to fill
these gaps. Do not silently implement immediate controls by rewriting schedules.

## Source pointers

- Upstream integration: https://github.com/CharlesGillanders/homeassistant-alphaESS
- Upstream API reference:
  https://github.com/CharlesGillanders/alphaess-openAPI/blob/main/docs/API.md
- Vendor developer portal: https://open.alphaess.com/developmentManagement/apiList
  (authentication may be required; not accessed with credentials during bootstrap).
- Upstream issue 291, unknown periodic schedule/unavailable controls:
  https://github.com/CharlesGillanders/homeassistant-alphaESS/issues/291
- Upstream issue 269, schedule write failures:
  https://github.com/CharlesGillanders/homeassistant-alphaESS/issues/269
- Parent source: `../references/homeassistant-alphaESS/custom_components/alphaess/coordinator.py`.
- Parent evidence: `../docs/native-app-trace-20261019.md` and
  `../docs/parallel-metering-fault-brief-20261214.md`.
- Parent private urgent-charge evidence: `../redacted/urgent-master-charge-20261122T154233/`.
  Do not copy unredacted captures or credentials into this repo.

These parent-relative paths are development context, not runtime dependencies.
