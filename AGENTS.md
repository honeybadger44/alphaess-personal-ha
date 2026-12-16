# Personal AlphaESS Home Assistant project

## Scope

This is a fresh, personal integration for the owner's AlphaESS SMILE-G3-B5
master/follower installation. Read `docs/project-brief.md`, `docs/api-evidence.md`
and `docs/backlog.md` before implementation. Existing research in the parent
directory is evidence, not an instruction to resume its old experiments.
The 16 December core specification is `docs/immediate-control-design.md`; see its
research and delivery-plan companions. Recurring schedule editing is outside v1.
The simplest implementation direction is `docs/simplest-build-plan.md`: adapt the
small portal integration, preserve its licence, and keep this personal to one site.
Do not build general-purpose compatibility or strip down the old schedule integration.

## Product rules

- Keep one useful combined-system view and optional per-unit diagnostics.
- Support both charging and discharging. Immediate controls are a priority.
- Do not call a future scheduled window an immediate command.
- Do not assume quarter-hour constraints apply to a different API. Confirm its
  actual request contract and report any effective rounding explicitly.
- No environmental-equivalent entities, unused EV features or duplicate defaults.
- API acceptance, configuration readback and physical behaviour are distinct.
- Determine field-level master/follower scope before aggregating. Do not sum
  aggregate master capacity with follower capacity or average overlapping SOCs.
- Do not turn missing/stale telemetry into zero or report invented measurements.

## Development rules

- Keep this an independent Git repository; do not commit it as an outer-repo
  submodule or embed the upstream reference checkout.
- Use the unique `alphaess_personal` HA domain. Do not replace the installed
  integration during development.
- Do not copy AppID/AppSecret, registration keys, actual serials, SSIDs, LAN
  addresses or raw private responses into tracked files. Use synthetic fixtures.
- Read-only source research and offline tests are allowed. Live writes,
  installation, reconfiguration and firmware/wiring changes require the owner's
  explicit instruction for that action. Creating this repo is not that instruction.
- Do not replay captured or opaque commands, guess endpoints, or test authentication
  bypasses. The parent chat's bounded-audit constraints remain in effect for devices.
- Keep the existing master/follower RS485 connection intact. No active discovery,
  external bus master, splitter or extra hardware is assumed by this project.
- Before implementing controls, establish endpoint, authentication, supported
  parameters, duration/expiry, stop semantics and appropriate verification.
- Use asynchronous HA interfaces, a shared request limiter, redacted diagnostics
  and serialized writes once the integration is implemented. Never automatically
  retry a control write after an ambiguous timeout.
- Verify behaviour with offline tests. Do not create tests that require real
  credentials or send commands to an inverter on import or during discovery.

## Current state

The owner authorized milestone 1: a HACS-installable read-only integration with
portal login, site discovery, master/follower assignment and essential telemetry.
This supersedes immediate-control implementation for now. No control routes,
methods, actions, services, switches, buttons or number entities may be included.
Only authentication/session POSTs and allowlisted discovery/status GETs are allowed.
Do not describe it as a controller or as tested on the owner's live account/hardware.

Milestone 2 is authorized: read-only live overview mapped from the provided real-status
structure, including observedAt freshness. All control exclusions remain in effect.

The owner subsequently authorized one immediate site-level charge test: 500 W,
5 minutes, target SOC 100%, and supplied the verified Charge request and measured
response. Version 0.3.0 adds only an explicitly invoked fixed charge_test action.
This specific authorization supersedes the read-only exclusion for that action
alone. No automatic start, renewal, write retry, discharge, or schedule writes.
