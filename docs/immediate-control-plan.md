# Immediate-control investigation and delivery plan

Status: proposed, 16 December 2026. This is a gated delivery plan, not an instruction
to run commands against the batteries. Source contracts still need completing.

Current implementation direction: [simplest-build-plan.md](simplest-build-plan.md).
Reuse the small portal integration's HA/client foundation. The detailed personal
adaptation plan there supersedes the original module/task decomposition below;
the API gates and behavioural acceptance cases remain applicable.

Goal: immediate charge/discharge with minutes, directional SOC cutoff and discharge
power, plus essential site telemetry; no recurring-schedule mutation.

Spec: [immediate-control-design.md](immediate-control-design.md).
Evidence: [immediate-control-research-20261216.md](immediate-control-research-20261216.md).

## Phase 1 — Complete the contract without live control

- [x] Inspect the existing integration's duration/schedule path.
- [x] Confirm documented portal Charge Now, Discharge Now and Stop features.
- [x] Find and pin source for site-scoped immediate discharge, duration and status.
- [ ] Obtain the exact charge request discriminator and matching response/status
  mapping from documentation or current first-party page code; do not infer by symmetry.
- [ ] Establish supported duration/SOC/power ranges, expiry and early-SOC behaviour,
  cancellation semantics and parallel-site targeting.
- [ ] Establish the telemetry response schema, server timestamps and whole-site/unit
  field scopes. Public code may suffice; if not, request a normal read-only account
  discovery session or a redacted portal capture, without any control submission.
- [ ] Write synthetic fixtures for discharge/charge/normal/external dispatch, missing
  capability, site membership and stale/partial readings. Record provenance and
  schema versions in `tests/fixtures/README.md`; never commit owner secrets.

Deliverable: `docs/contracts/portal-immediate.md`, `docs/contracts/telemetry.md`
and fixtures with every action/field mapped to evidence. Unsupported features are
explicitly unavailable. No implementation claims before these gates pass.

## Phase 2 — Turn the agreed design into a concrete implementation plan

- [ ] Review the finite-duration/first-SOC-boundary semantics and minimal entity list
  with the owner. Record any adjustments in the spec.
- [ ] Produce task-by-task implementation steps under `docs/superpowers/plans/`,
  using the verified endpoint/schema facts and exact model interfaces. Dependencies
  and HA minimum version are selected from current HA documentation at that time.
- [ ] Separate portal transport, models, control lifecycle, aggregation, coordinator
  and HA glue as needed, starting from the small portal base. Do not create a generic
  framework or fork the old schedule machinery.

Deliverable: an executable plan whose tests use synthetic responses and a fake
clock/transport. Research gaps remain capability gates, not guessed constants.

## Phase 3 — Implement and verify offline

Task order for that later plan:

1. Adapt/rename the small portal base and retain its source licence; remove its
   legacy migrations and sensor cleanup. Verify dependency declarations.
2. Add the verified charge mapping and three actions with validation, serialization,
   remote bounds and read reconciliation in the existing client/coordinator structure.
3. Add essential site telemetry and a small personal HA surface in domain
   `alphaess_personal`. Use specific field mapping, avoiding speculative totals.

For each behaviour, write a failing test, implement the smallest change, then run
the targeted test. No device-backed tests or credential-required imports.

Required acceptance cases:

- A discharge request at 15:42 uses the immediate route with the requested minutes,
  SOC and watts; no quarter-hour conversion and zero schedule-route requests.
- Charge uses its separately verified mapping. Missing support blocks it explicitly.
- Target direction, invalid/nonfinite numeric inputs, power/range limits and stale
  SOC are rejected before transport writes; no silent clamping or reserve change.
- Status polling sends only reads, does not renew duration, and respects cooldowns.
- Server expiry and early SOC completion are distinguished from idle-but-dispatched;
  owned cancellation is sent only where verified semantics require it.
- Lost start/Stop response yields outcome-unknown, a status reconciliation and no
  automatic write retry. Status that cannot distinguish ownership stays unresolved.
- A second start is rejected while active/ambiguous; explicit Stop and confirmed
  release precede another start. Test concurrent action calls.
- HA restart/reload restores observations without restarting/extending a run;
  startup/unload has no hidden control writes.
- External/VPP/app dispatch is not automatically cancelled or claimed as owned.
- An aggregate 38.4 kWh master and 19.2 kWh follower never become 57.6 kWh. In a
  separate synthetic independent-bank case, 10 kWh at 80% plus 20 kWh at 50%
  gives 60% SOC. Unknown scope remains unavailable.
- Missing unit, stale server timestamp, delayed API response, mismatched observation
  times and unexpected signs/units do not produce believable fabricated totals.
- HA reload/reauth, HTTP 401/403/429, timeout and malformed successful response are
  handled with visible, redacted state; no credentials in diagnostics.

## Phase 4 — Read-only commissioning, then a bounded live demonstration

- [ ] With separate owner authorization, authenticate normally and identify the
  selected site, its units and their capabilities. No account binding or mode edits.
- [ ] Compare essential telemetry with the portal Whole Home and individual views;
  settle aggregation and current metering limitations before enabling combined values.
- [ ] Request the owner's specific bounded live start/stop test only when the
  implementation, limits, cleanup and expected observations are reviewable.
- [ ] Observe dispatch status and fresh measured power separately; check actual
  duration, threshold, Stop, normal-strategy resumption and unchanged schedules.
- [ ] Only propose live HA installation/migration after those results are documented.

## Review focus

The main risks are acting on the wrong site, counting aggregate data twice, confusing
backend acceptance with physical effect, retaining an override after SOC, and
extending/repeating a run following a network error or HA restart. Each has an
offline acceptance case above and a separate commissioning check where applicable.
