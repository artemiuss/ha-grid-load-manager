# Changelog

## v0.9.1

- Cancel a pending restart as soon as you turn the load on after the grid returns. Before, the rule could turn it on again after you had switched it off. A brief switch-on during an outage still keeps the pending restart.
- Wait for a voltage report received after the grid returned before restarting a load. With a short delay the rule could rely on a reading from before the outage.
- Fix the battery autonomy card when decimal readings add up exactly. It could report duplicate meters, list one load too many, ask to save another 1 W or show a budget 1 W too low. Paste the new [autonomy-card.yaml](autonomy-card.yaml) and keep your entity IDs, capacity, losses and loads.

[Compare with v0.9.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.9.0...v0.9.1)

## v0.9.0

- Replace the table on the battery autonomy card with one sentence: the load to stay under and the load now. Leave out the backup times and the general note. Suggested loads are now a numbered list without a gain for each.
- Add an optional average load sensor, so a brief peak does not change the plan. Without it the card uses the current reading as before.
- Both blueprints are unchanged. Paste the new [autonomy-card.yaml](autonomy-card.yaml) and keep your entity IDs, capacity, losses and loads.

[Compare with v0.8.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.8.0...v0.9.0)

## v0.8.0

- Show the battery autonomy deadline and plan in a single card. The calculation and both blueprints are unchanged. Paste the new [autonomy-card.yaml](autonomy-card.yaml) and keep your entity IDs, capacity, losses and loads.

[Compare with v0.7.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.7.0...v0.8.0)

## v0.7.0

- Choose a local deadline on the dashboard. See the power budget, current backup, ordered load suggestions and cumulative extra runtime.
- Test a separate one-shot automation in preview mode. Live control requires explicit permission and a fresh request for one designated switch.
- Require new grid, connection, charge and watt readings before the second check, so a delayed grid update cannot lead to a switch-off after power returns.
- Check clock changes, stale data, cancellation and revalidation in isolated Home Assistant tests. Existing priority rules and their card are unchanged.

[Compare with v0.6.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.6.0...v0.7.0)

## v0.6.0

- Recheck grid, helper, inverter, voltage and switch states after clearing a pending restart. Test state changes during the service call.
- Link to the [collection site](https://artemiuss.github.io/ha-power-suite/).
- Configure weekly Dependabot checks for the repository workflows.

[Compare with v0.5.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.5.0...v0.6.0)

## v0.5.0

- Choose immediate or battery-dependent outage disconnection per load.
- Check thresholds, percentage units and freshness in setup and normal operation.
- Keep the original immediate behavior and opt-in restoration for existing rules.

[Compare with v0.4.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.4.0...v0.5.0)

## v0.4.0

- Run a setup check from the automation editor without operating devices.
- Check for duplicate helpers, reversed voltage limits, wrong units and unavailable readings.
- Exercise manual checks, silent scheduled triggers and invalid assignments in CI.

[Compare with v0.3.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.3.0...v0.4.0)

## v0.3.0

- Import from the README and configure the automation in grouped Home Assistant editor sections.
- Keep all existing input IDs, defaults and automation behavior.
- Test section visibility and opt-in defaults alongside the existing simulated device tests.

[Compare with v0.2.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.2.0...v0.3.0)

## v0.2.0

- Run checks against Home Assistant Core 2026.11.3 and 2026.12.3.
- Test disconnection, opt-in restoration, stale readings, voltage boundaries and manual cancellation using a virtual switch.
- Publish tested assets with SHA-256 checksums when a version tag passes CI.
- Document upgrades, rollback, contributions and private security reporting.

The packaged files match v0.1.0 byte for byte. Existing installations can keep their current configuration.

[Compare with v0.1.0](https://github.com/artemiuss/ha-grid-load-manager/compare/v0.1.0...v0.2.0)

## v0.1.0

Per-load outage handling with opt-in restoration, voltage checks and manual cancellation.

[Initial release](https://github.com/artemiuss/ha-grid-load-manager/releases/tag/v0.1.0)
