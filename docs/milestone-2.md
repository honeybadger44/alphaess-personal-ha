# Milestone 2 — live overview, version 0.2.0

Mapped from owner-supplied real-status structure on 16 December 2026. No raw owner
response, serial identifiers or historical measurements are committed as fixtures.

- Solar, battery, grid and home power use the existing site's numeric fields in W.
- SOC uses percent; no second addition of follower contributions.
- Battery state derives from signed power: positive discharge (confirmed by portal
  screenshot), negative charge, exact zero idle. It does not claim a control mode.
- Grid connection preserves `power.gridStatus` (for example ON_GRID).
- Last measurement uses timezone-aware `power.observedAt`; last response remains
  a distinct retrieval timestamp. Missing/invalid/old/future measurements do not
  become fresh just because HTTP succeeds.
- All live fields share measurement freshness: max(180 seconds, 3 polling intervals)
  of age and at most 60 seconds ahead. Timestamp diagnostics remain visible when
  stale measurements are successfully retrieved.
- Upgrade enables grid/load entries disabled by the integration, never those
  explicitly disabled by the user. Existing unique IDs and role assignments stay.
- No new endpoints or battery controls; cloud polling remains 60 seconds by default.

The payload's daily energy, income, heating and technical flags are omitted from
the minimal view. Work mode, capacity and reserve are absent from this response;
they need a verified source before adding sensors. Solar is exposed as reported,
including zero, without attempting to compensate for the physical metering issue.

Offline tests cover state derivation, zero preservation, missing/naive measurement
timestamps, stale/future observations and selective entity enabling, alongside the
existing authentication/discovery/read-only tests. See [INSTALL](INSTALL.md) to update.
