# Development backlog

## 16 December priority update

Current implementation direction: [simplest-build-plan.md](simplest-build-plan.md).
Adapt the small portal integration instead of starting from an empty implementation
or stripping down the large general-purpose HACS integration.

The clarified core specification is [immediate-control-design.md](immediate-control-design.md),
with a [gated delivery plan](immediate-control-plan.md) and
[source research](immediate-control-research-20261216.md).
Implement immediate duration/SOC-bounded charging and discharging plus essential
site telemetry first. Recurring schedule editing (item 6 below) is deferred beyond
v1. No quarter-hour schedule mutation is an acceptable immediate-control fallback.

## Original bootstrap backlog (14 December)

This records next steps, not implemented features or a fully approved control
design. Bootstrap is complete when the independent repo and these requirements
are present; live control is a later deliverable.

1. **Confirm immediate API contract.** Find the owner's charge-now/discharge-now
   endpoints in documentation or existing source, including targeting, limits,
   expiry, stop behaviour and status. Keep schedule APIs clearly separate.
2. **Establish measurement scope.** Build a field-level mapping from redacted
   master/follower snapshots. Resolve which capacities, SOCs, power measurements
   and counters represent the system versus an individual bank. Document unresolved
   grid/PV/load measurement points without guessing a wiring diagnosis.
3. **Agree the small implementation design.** Settle the essential entity list,
   action inputs, authoritative data sources and error/readback behaviour. Add a
   concrete implementation plan once the contracts are known.
4. **Build a read-only HA integration.** Config flow, protected credentials,
   asynchronous client/coordinator, minimal entities, redacted diagnostics and
   offline tests. Validate timestamps, sign conventions, stale/partial data and
   capacity weighting with synthetic fixtures.
5. **Implement immediate controls.** Typed validation, serialization, preserved
   existing state, explicit outcomes and no blind write retries. Use mocked API
   tests before any separately authorized live test.
6. **Add charging/discharging schedules.** One coherent interface, local timezone
   handling, actual API precision, midnight boundaries and external-change checks.
7. **Personal dashboard and migration.** Show one system with optional unit detail;
   preserve the existing integration until a reviewed installation/test is requested.

The project must not require additional hardware, cloud protocol emulation or
RS485 bus access as a prerequisite.
