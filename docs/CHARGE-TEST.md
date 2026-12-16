# First HA charge test — version 0.3.0

The owner authorized the specific commissioning test: grid charge at **500 W for
5 minutes**, target SOC **100%**, for the single selected site. The owner supplied
the exact Charge payload from the portal, an empty response, and confirmed charging.
The returned dispatch source was IMMEDIATE_CHARGE, mode SOC_CONTROL and reported
power limit 0.5 kW. Measured negative battery power and grid/load balance corroborate
physical charging. No raw response, account name/email or serials are stored here.

Automatic expiry/return to normal remains unconfirmed until observed. The request's
duration is sent to the portal, but acceptance alone does not prove termination.

## Update and invoke explicitly

1. Finish observing the portal test already running. Confirm dispatch clears and
   normal operation resumes. Do not launch another run merely to capture evidence.
2. HACS -> AlphaESS Personal -> Redownload version 0.3.0, then restart HA. Existing
   site and role assignments remain. Updating/restarting never sends a charge request.
3. When ready for a **separate deliberate HA test**, open Developer Tools -> Actions.
4. Select **AlphaESS Personal: Charge test (500 W, 5 minutes)**, then choose your
   AlphaESS Personal integration entry in the installation selector.
5. Run the action once. This sends exactly:

   ```json
   {"power":500,"targetSoc":100,"duration":5,"strategy":"Charge"}
   ```

It is one site-level request, not one per inverter. No configurable power/duration,
discharge action or schedule editing is exposed in this test release. It is no
longer a read-only integration; version 0.2.0 remains the read-only milestone.

## Preconditions and observations

Fresh (<3-minute-old, no more than 60 seconds ahead), Normal, on-grid status with
SOC below 100%, no dispatch and no calibration is required before sending. The
integration serializes tests and permits one attempt per integration load. Polls
never renew a command. A timeout/rejection is not retried; inspect the portal
instead. Do not reload simply to retry an ambiguous test.

Observe separately:

- Portal dispatch source IMMEDIATE_CHARGE and the reported power limit.
- Battery power becoming negative (the actual value can differ from requested power).
- Grid import approximately home load plus battery charging, allowing PV and timing.
- Dispatch clearing after five minutes and ordinary operation resuming.

The stored energy change is only about 42 Wh before losses, so SOC may barely move.
Use the portal's Stop control if a deliberate cancellation is needed; an HA Stop
action has not been added. Successful invocation/empty HTTP success means a request
was sent, not that physical charging or automatic termination is verified.

No command has been sent from the build machine. Tests use synthetic data and fake
transport. Live HA invocation and end-to-end expiry are separate commissioning checks.
