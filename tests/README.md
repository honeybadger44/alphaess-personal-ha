# Offline tests

Add behavioural tests alongside the API, aggregation and HA integration code as
they are implemented. No tests or runtime dependencies are required for the
documentation-only bootstrap.

Use synthetic fixtures. Cover double-counting of aggregate master data,
capacity-weighted SOC for independent banks, missing/stale units, sign and unit
conversion, ambiguous control timeouts, effective API time precision, midnight
boundaries and preserving unrelated schedules.

Tests must not contact the LAN, cloud API or live Home Assistant installation.
