# Immediate battery control — proposed design

Updated 16 December 2026. Planning document; no controller implemented or deployed.

## Core requirement

One personal HA battery controller for the AlphaESS master/follower installation:
**charge now or discharge now for a requested number of minutes, ending earlier
at the upper/lower SOC threshold, with a requested discharge power**. Provide
essential, correctly scoped telemetry. Start/stop must not rewrite schedules.

Interpretation for planning: stop at whichever limit arrives first. Power means
total battery output in W, not a target net grid export. Both are explicit design
interpretations of the owner's request. Charge power is an optional supported
parameter, not an additional required user control unless the backend requires it.

## Approach

The owner wants the simplest personal build, revisiting the earlier from-scratch
proposal. Keep this independent repo and adapt the small portal integration's
existing HA/client foundation. The [simplest build plan](simplest-build-plan.md)
supersedes the earlier generic module decomposition and is the current direction.
Do not strip down the large old HACS integration. Within this approach:

- Recommended: authenticated portal immediate control, plus portal site telemetry
  where its schema and freshness can be established. One account/session and one
  site are preferable to mixing unrelated views.
- Contingency: portal controls plus a separate read-only Open API telemetry adapter
  if essential portal fields are unavailable. This requires separate credentials
  and explicit timestamp/source reconciliation.
- Excluded: schedule rewriting disguised as Charge Now, perpetual short command
  renewal, or a new physical controller/Modbus connection.

The private portal interface can change. Keep its mapping behind a small adapter;
an unknown response must disable the affected capability rather than trigger a
guess or fallback write. See [research](immediate-control-research-20261216.md).

## User-facing contract

Proposed actions in domain `alphaess_personal`:

| Action | Inputs | Expected result |
|---|---|---|
| `charge_now` | System config entry; `duration_minutes`; `target_soc`; optional supported `power_w` | Immediate bounded charge override |
| `discharge_now` | System config entry; `duration_minutes`; `target_soc`; `power_w` | Immediate bounded battery-discharge override |
| `stop` | System config entry | Cancel the immediate override and release to normal strategy |

No rows of 15/30/60-minute buttons or per-slot settings. Expose actions for HA
automations; a later compact dashboard can invoke them. A recurring timetable can
call these actions from an HA automation, but a schedule editor is outside v1.

Require a finite positive duration within confirmed backend limits, finite numeric
SOC in the appropriate direction from fresh current SOC, and supported site power.
Reject booleans, NaN/infinity, invalid ranges and already-met targets before a write.
Do not quietly clamp, round times, extend duration or reduce the configured reserve.
If charge power is required by the API, use an explicitly configured, validated
site value. Never infer it from nominal ratings shown in a possibly aggregate field.

## Control lifecycle and limits

- Serialize writes per site. One whole-system run at a time; no duplicate per-unit
  writes. Starting another run while one is active is rejected until an explicit
  Stop completes. No implicit renew or silent direction reversal.
- Separate command result from reported dispatch and measured battery behaviour:
  requested, accepted, dispatch-confirmed, physically-observed, stopping,
  completed, failed-before-send/rejected, outcome-unknown.
- A start/stop timeout can mean the server already acted. Do not retry the write.
  Reconcile with reads; until resolved do not accept conflicting starts or claim
  the system stopped. Status reads never renew or change a run. Separately, the
  controller may issue one deliberate Stop for a known owned run when a verified
  termination condition requires it; reconcile ambiguous Stop results without retry.
- Send the duration and SOC bound to the remote control operation itself. Record
  request time, duration and a conservative local deadline estimate, replacing it
  with server timing if supplied. The server's own expiry semantics need validation.
- Threshold achieved means end the override, not stay idle for the remaining run.
  Prefer backend-native termination. If the backend only idles at SOC, an explicit
  owned-run Stop may be needed from fresh telemetry; the dependency on HA/cloud
  availability and measurement lag must be disclosed. Duration remains remotely
  bounded even when HA is offline. Do not promise exact early-stop behaviour before
  that distinction is verified.
- Manual Stop is available during a known owned run or ambiguous owned request.
  Never interpret Stop as forcing zero battery flow: ordinary self-consumption or
  another legitimate strategy may resume.
- Preserve pre-existing schedules and mode settings by not editing them. Releasing
  an override must use documented cancellation semantics, not replay an old mode
  or configuration snapshot over subsequent app changes.
- Recognize external control. An external dispatch is shown as external; do not
  cancel it automatically or treat matching SOC/power as proof of our ownership.
  If ownership cannot be distinguished reliably, limit automatic cancellation
  rather than risk cancelling a VPP/app run. If neither native SOC termination nor
  a reliably owned automatic Stop is available, expose end-override-at-SOC as
  unsupported and do not claim the requested full behaviour.
- Persist nonsecret intent/deadline for reconciliation across restart, not an
  automatic restart instruction. Startup, reload and unload never issue a start
  or blind Stop. Read remote state first; scheduled expiry is never extended.

## Essential telemetry

Default visible entities: battery SOC (%), signed battery power (W; positive
discharge / negative charge after verified normalization), actual reported state
(charging/discharging/idle/unknown), immediate-control status and data freshness.
Show target SOC, requested power, remaining time estimate, effective deadline and
last result as attributes where useful; keep requested and observed values separate.
An accepted command is not physical telemetry.

Stored energy is included only when a valid capacity/SOC basis exists. Daily
charge/discharge energy and grid/PV/load are later additions after their scope and
day boundaries are verified. Master/follower detail is diagnostic, not two copies
of all default controls. No trees, CO2 equivalents, unused EV controls or financial
estimates.

Prefer confirmed whole-site data. Only calculate capacity-weighted SOC from
independent non-overlapping banks. Only sum independent power/counter fields.
Never add an aggregate master reading to its follower contribution. Missing or
stale required constituents make the combined reading unavailable, not zero.
Track measurement time separately from HTTP response time; mismatched snapshots
cannot silently be treated as simultaneous. No new wiring or metering assumptions.

## Proposed software boundaries

- Adapt the portal base's `client.py`, `coordinator.py`, `config_flow.py` and entity
  base, then add one actions module and `sensor.py`. Keep validation and site-state
  handling close to their users; split further only if actual complexity warrants it.
- Use one site's verified field mapping instead of a generic aggregation/capability
  framework. Scheduling write methods are excluded.
- Remove the base's old migration and sensor-registry cleanup code; retain normal
  login/session refresh, error handling and source licence attribution.
- HA config flow, actions and minimal sensors: UI glue, credentials in config
  entries, reauthentication and redacted diagnostics. Setup, status reads and
  teardown do not write; only explicit user control and the owned-run termination
  path above can issue control operations.

## Delivery gates

1. Resolve the remaining immediate API contracts using documentation/current portal
   code and, only if separately requested, normal authenticated read-only discovery.
2. Agree this design and write the executable implementation plan against verified
   request/status schemas. The attached [delivery plan](immediate-control-plan.md)
   defines investigation and acceptance gates; it does not invent missing schemas.
3. Build offline contract/model/control tests, then HA integration. Confirm start,
   expiry, SOC termination, cancellation, restart and ambiguous outcomes in mocks.
4. Any later live demonstration requires a bounded specific owner instruction.
   Verify portal dispatch, fresh physical response, end conditions and unchanged
   schedules separately. Do not deploy or replace the existing integration silently.
