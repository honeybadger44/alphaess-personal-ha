# Personal integration brief

Recorded 14 December 2026; refined 16 December 2026. Requirements come from the owner's discussion;
architecture and entity choices are proposals for the next implementation step.

## Owner requirements

- A personal Home Assistant project in a new independent repo inside the existing
  AlphaESS research directory.
- A substantially smaller surface than the current general-purpose integration.
- Proper representation and combination of master/follower readings, including SOC.
- Charge/discharge now for x minutes or until the upper/lower SOC limit, whichever
  arrives first, with requested discharge power. Recurring schedule editing is
  outside v1; existing schedules must remain untouched.
- Prefer the API's immediate charge/discharge controls reported by the owner over
  the existing duration buttons that create quarter-hour schedule windows.
- No trees-planted readings, irrelevant sensors or proliferation of controls.

## Observations from supplied HA readings

The pasted snapshot is dated 14 December 2026. The follower reports 19.2 kWh
installed capacity and 5 kW nominal inverter power; the apparent master reports
38.4 kWh and 10 kW. Both show 76% SOC. These are clues that some master fields may
already describe the system. They are not proof that all master fields aggregate.

The follower's Periodic Schedule Read is Unknown. The master's is readable; recorded
schedule flags are unavailable. These resemble reported upstream failure modes, but
the installed version, full diagnostics and exact failure cause remain unconfirmed.

The existing checkout's duration helper advances to the next quarter-hour. This
is a schedule operation, not evidence of a dedicated immediate command.

The parent project also documents unresolved PV/grid/load metering symptoms.
A new integration can clarify missing or unreliable data but cannot manufacture
accurate readings from unverified measurement points.

## Approaches considered

1. Simplify a dashboard over the old integration: less work, but retains its
   control model and underlying entities.
2. Fork and trim the existing integration: reuses HA plumbing, with substantial
   general-purpose behaviour to understand and maintain.
3. Fresh personal integration: the direction requested for this repository. Build
   a narrow product while consulting existing source and endpoint documentation.
   Any future source reuse must preserve the source's applicable licence.

Only repository creation and research/planning are implemented here. The current
proposal is [immediate-control-design.md](immediate-control-design.md), with its
[gated delivery plan](immediate-control-plan.md). Remaining API contracts must be
settled before executable control behaviour is built.

## Proposed architecture

- HA domain `alphaess_personal`, with one installation config entry.
- One system device; optional master/follower child devices for diagnosis.
- Small, independently testable API adapter, coordinator, aggregation model and
  control layer. Avoid putting transport, aggregation and control in one module.
- Configured role mapping and explicit field scopes: system-wide, per-unit or
  unknown. Unknown scope stays uncombined until established.
- Use system SOC if confirmed authoritative. Otherwise weight only independent,
  non-overlapping bank SOCs by their confirmed capacities. Sum stored energy or
  power only when the constituent measurements are established as independent.
- Preserve signs, units, timestamps and source information. Mark stale partial
  data unavailable instead of silently treating a missing unit as zero.
- First-class charge/discharge actions with a bounded request, effective limits
  and a clearly displayed result. Stop/return-to-normal is a candidate feature
  whose API semantics must be confirmed, not assumed.
- Preserve unrelated remote schedules and detect external control changes. Do not
  build a recurring schedule editor in v1 or use schedule mutation for immediate actions.

## Proposed minimal entity surface

- System SOC, stored energy if derivable, battery power and operating state.
- Daily charge and discharge energy, provided day boundaries and scopes agree.
- Grid/PV/load values only when their measurement scope is established; existing
  SolaX readings may be relevant context, not an automatically summed source.
- Immediate charge/discharge actions with duration, SOC target and discharge power;
  Stop releases an owned override using verified backend cancellation semantics.
- Data freshness and command result; other per-unit details disabled by default
  or exposed through diagnostics as appropriate.

## Acceptance boundaries

A control is not verified just because HTTP/API returns success. Test and report
separately: request validation, server acceptance, readback where supported, and
observed physical behaviour. An unknown outcome must remain unknown.

No changes to the current HA installation, batteries, cloud schedules or wiring
are part of the bootstrap. No remote repository has been created.
