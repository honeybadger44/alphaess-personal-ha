# Immediate-control research — 16 December 2026

## Finding

The owner's distinction is supported: the AlphaESS homeowner portal documents
one-off Charge Now and Discharge Now controls with power, target SOC, an end time
and Stop. These are different from rewriting recurring schedules. The reference
HACS integration's duration helper instead creates a quarter-hour schedule window.

The public Open API reference reviewed lists schedule controls, not this portal
dispatch operation. Use a portal client for immediate control; do not invent a
public Open API equivalent or fall back silently to a schedule write.

## Sources inspected

- [AlphaESS homeowner dashboard documentation](https://docs.alphaess.com/portals/portal-home-owners/getting-started/home-dashboard-at-a-glance.html),
  specifically Live energy flow and the multi-system Whole Home/unit tabs.
- [Portal integration source](https://github.com/funkmaster-dan/ha-alphaess-portal),
  pinned locally at commit `7ec7815f3570e048cf2e8976606894cc25d76d78`.
  Its README reports AU portal / SMILE-G3-B5 use; this is another maintainer's
  report, not a test on the owner's system.
- [Pinned client.py](https://github.com/funkmaster-dan/ha-alphaess-portal/blob/7ec7815f3570e048cf2e8976606894cc25d76d78/custom_components/alphaess_portal/client.py),
  `find_site`, `status`, `discharge`, `stop` and login/session handling.
- [Pinned switch.py](https://github.com/funkmaster-dan/ha-alphaess-portal/blob/7ec7815f3570e048cf2e8976606894cc25d76d78/custom_components/alphaess_portal/switch.py),
  dispatch-source status and requested versus reported power fields.
- [Pinned coordinator.py](https://github.com/funkmaster-dan/ha-alphaess-portal/blob/7ec7815f3570e048cf2e8976606894cc25d76d78/custom_components/alphaess_portal/coordinator.py),
  active/idle polling and backoff. Read polling does not renew discharge.
- [Open API reference](https://github.com/CharlesGillanders/alphaess-openAPI/blob/main/docs/API.md).
- Existing `../references/homeassistant-alphaESS/`, commit `d0494ff`,
  `coordinator.py` TimeHelper and schedule handling.

The portal reference is MIT, copyright Daniel Osborne 2026. Preserve its notice
if implementation later copies substantial code. No third-party product code was
copied into this repo during research.

## Source-backed portal contract

These are source observations, not requests sent to the owner's account:

| Operation | Source observation | Confidence/limit |
|---|---|---|
| Authentication | Portal email/password, regional endpoint discovery, bearer session and refresh | Separate from developer AppID/AppSecret; no login attempted |
| Installation discovery | GET `/internal/v1/sites`, then each site's `/devices`; match an owned inverter to `site_id` | Site membership must be explicit; do not pick first site |
| Current state | GET `/internal/v1/sites/{site_id}/real-status` | Contains `power.dispatch` in the reference; full telemetry schema not established |
| Start discharge | POST `/internal/v1/sites/{site_id}/charge-control` | Reference sends `strategy=Discharge`, `power`, `targetSoc`, `duration` |
| Stop | Same control route, `strategy=Standby` in reference | Intended to release override; not proof of zero battery flow or owner-system behaviour |
| Dispatch status | `power.dispatch.source == IMMEDIATE_DISCHARGE` | Confirms a reported dispatch source, not independently measured battery response |
| Reported power limit | `power.dispatch.powerLimitKw` | kW field; request power is interpreted as W by reference |
| Charge Now | Described by AlphaESS documentation | Exact request value and charge dispatch-source name remain unconfirmed; do not guess |

The reference passes duration in minutes and SOC in percent, and uses local UI
bounds 1–180 minutes, 5–100% and 100–30000 W. Those are reference integration
choices, not validated limits for this owner's parallel installation. Do not use
30000 W as an installed-system rating.

## What this changes in the design

- Operate at site level once both units' membership is confirmed; do not send the
  same full-power command once per inverter.
- Let the remote operation carry its own finite duration and SOC limit. HA polling
  is observational and must not perpetually renew a run.
- Treat requested battery power separately from grid export. Home loads, PV and
  installation limits affect export.
- Confirm whether reaching SOC cancels the override or only idles the battery
  until duration expiry. The owner's requirement is the former: end the override
  at the first boundary and return control to the pre-existing strategy.
- Status and unit data must establish aggregation scope before combining them.
  Whole Home is a useful lead, not proof of every individual JSON field's scope.

## Unresolved contract gates

1. Exact Charge Now request and status discriminator; duration precision and legal
   bounds; per-direction power and SOC capabilities.
2. Remote expiry, SOC threshold, cancellation and normal-mode resumption semantics.
3. Whether portal commands affect this whole parallel site, a selected unit, or
   require a different selection for unit control. The reference uses a site route.
4. Server measurement timestamps, units, aggregate battery SOC/power and membership
   semantics. Fetch-time alone is not proof of fresh measurements.
5. Dispatch identifier/source ownership sufficient to reconcile a lost response,
   avoid stopping another actor's override and recognize external changes.

## Work performed and limits

Only source/documentation inspection and local planning. No account login,
authenticated cloud requests, device commands, HA installation or settings change.
GitHub metadata API returned a rate-limit 403; no retry. A public Git clone provided
the source instead. The publicly linked initial portal JS module was inspected
without executing it; it did not contain the control contract. No recursive asset
crawl was performed. Private reference copies are in the parent's ignored
`.research/` directory, not committed here.
