# Grid Load Manager

[Project catalog](https://artemiuss.github.io/ha-power-suite/) · [Installation diagnostics](https://github.com/artemiuss/ha-power-suite/blob/main/docs/diagnostics.md)

Set a backup deadline, see the average power you can afford and decide which loads to turn off. Use the dashboard on its own or add an optional outage rule. Automatic restoration is disabled by default.

[![CI](https://github.com/artemiuss/ha-grid-load-manager/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/artemiuss/ha-grid-load-manager/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/artemiuss/ha-grid-load-manager)](https://github.com/artemiuss/ha-grid-load-manager/releases/latest)

[Download the latest release](https://github.com/artemiuss/ha-grid-load-manager/releases/latest) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

## Plan for a backup deadline

<img src="docs/autonomy.png" alt="Battery autonomy card showing the load to stay under and two suggested changes with simulated readings" width="460">

1. In **Settings → Devices & services → Helpers**, create a **Date and/or time** helper with **Time** only. Set its entity ID to `input_datetime.grid_autonomy_target` or change both occurrences in [autonomy-card.yaml](autonomy-card.yaml).
2. Add a **Manual** dashboard card and paste the whole file. Replace the battery percentage, reserve percentage and house consumption (W) entity IDs at the top of the template. Set full battery capacity in Wh and the loss multiplier. The example uses 14,400 Wh and 1.07. Check both against your system. If you have a sensor with the average house load, enter it as `average`. It must report in W at least once every five minutes. The plan then no longer changes each time a kettle turns on.
3. Edit `loads` in the order you would turn them off. Give each a short name and its own watt sensor. Include the corresponding switch if it reports regularly. Omit the `switch` field for a meter-only suggestion. Use `[]` for budget only. Include only nonessential loads measured within the house total, with no overlapping meters.
4. Save and set **Run until**, for example **08:00**. The shared helper is the only value edited by the card. The card never switches equipment. It requires no package, custom resource or restart. Keep the empty Markdown card at the end of the file. It stays hidden and makes Home Assistant load the Markdown element.

The card shows its text through Home Assistant's own Markdown element inside an entities card. This arrangement is not a documented feature. If a future version shows an error in its place, use [the two-card version from v0.7.0](https://github.com/artemiuss/ha-grid-load-manager/blob/v0.7.0/autonomy-card.yaml).

The deadline is the next occurrence in Home Assistant's time zone. At the deadline the plan rolls forward to tomorrow. The calculation accounts for clock changes and asks for a different target if the chosen local time is ambiguous or skipped. The card updates with entity changes and the minute clock.

**Stay under** shows the budget, the average house load the battery could sustain until the deadline. Usable energy in Wh equals capacity × (charge − reserve) / 100 / loss multiplier. Divide by hours remaining and round down to whole watts. The next figure is the load used in the plan, either `average` or the current reading. The plan assumes no incoming energy. These estimates can change as appliances cycle. A budget under 50 W is outside the estimate range.

When over budget, turn off the listed loads from the top. The list ends once their current draw covers the excess. For example, 4 kWh over eight hours allows 500 W. At 1,000 W the card asks you to save 500 W and lists a 300 W and a 200 W load. If the listed loads fall short, the card reports the remaining watts to save. A load that runs only briefly saves less than its current draw suggests.

Battery, house and device sensors must report in the expected units at least once every five minutes. The same applies to a reserve sensor and any switch you include. A `number` or `input_number` reserve is treated as a setting. Unchanged values count when Home Assistant receives a new report. Missing or invalid main readings suppress the estimate. An off switch is ignored and unverified loads are skipped. Duplicate IDs and a combined draw above the house total block suggestions. Treat grid-connected readings as a simulation of losing the grid now.

### Optional one-shot control

Install [autonomy.yaml](autonomy.yaml) separately as an automation blueprint. The dashboard needs no automation. This blueprint is independent of the priority rules below and has no restart action.

1. Create **one** automation and a dedicated Toggle helper, initially off. Select one nonessential switch safe to interrupt and its own power meter. Use a virtual switch for testing. Keep essential equipment and devices managed by other rules out of this automation.
2. Select the same time helper, house meter, charge, reserve setting (`number` or `input_number`), capacity and losses as the card. Select separate grid and inverter connection binary sensors. Both should be on under normal conditions.
3. Leave **Permit one automatic switch-off per request** disabled. Choose **Run actions** to see an eligibility report in Notifications. A manual run always previews, including after you enable live control.
4. After checking the results, enable permission only if appropriate. During an outage, manually turn the request Toggle from off to on. Turn it off to cancel during the one-minute wait. Reset it to off after the check. Leaving it on cannot initiate another attempt.

A user request starts two checks a minute apart. Both require a connected inverter and a grid outage already stable for a minute at the first check. The outlet must draw at least 50 W and less than the house total. The budget must be at least 50 W, the deficit at least 100 W and the deadline at least five minutes away. Grid, inverter, charge, switch and both watt readings must be under two minutes old. Grid, inverter connection, charge and both watt meters must report again during the wait. A source that updates less often than once a minute therefore makes the recheck fail safely without a switch command. The rule checks for changes to the request, grid, connection, outlet, deadline and reserve. A failed recheck ends the attempt. Inspect the automation trace if needed. There are no retries or automatic restarts.

To roll back, disable the one-shot automation, remove it and its blueprint, then remove the dashboard card and any dedicated helpers you no longer use. Existing outage rules can stay in place.

![Grid Load Manager with simulated readings](docs/preview.png)

## Outage priority

Choose a priority per load. Keep the same battery sensor and thresholds on related rules. Existing rules default to **low**.

| Priority | Disconnect during an outage |
|---|---|
| Low | Immediately, as in previous versions |
| Normal | At or below the normal threshold (default 70%) |
| High | At or below the high threshold (default 30%) |

The high threshold must be lower than the normal one. Normal and high require a percentage sensor reporting at least every five minutes. If the reading is missing, stale or invalid the rule leaves the load unchanged. Check sensor reporting frequency before relying on staged disconnection. Use **Check only** to review the inputs.

The rule evaluates on grid, enable and connection changes and every 30 seconds. Loads already below their thresholds can disconnect together. A rebound in charge never triggers restoration. The existing restoration controls apply after the grid returns. Keep essential equipment outside these rules.

## Check before enabling

When creating a rule, turn on **Check only** before the first save. Select your entities, save and choose **Run actions**. Read the result in Home Assistant Notifications. Check for duplicate helpers, reversed voltage limits, wrong units and unavailable readings. Fix any problems and repeat. The report checks one rule at a time. Confirm the device assignments yourself.

While **Check only** is on, automatic triggers stay silent and device actions are skipped. Turn it off after review. Older rules keep their previous behavior by default. Explicitly incompatible units and conflicting selections block the affected actions. Missing unit metadata still requires manual verification.

## Install the per-load priority rule

[![Import blueprint into Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fartemiuss%2Fha-grid-load-manager%2Fblob%2Fmain%2Fgrid_load.yaml)

Use the button to preview and import from the main branch. For a specific release use the YAML file from that release. The editor groups settings into **Check your setup**, **Power supply**, **Load and helpers**, **Outage priority**, **Automatic restoration**. Sections require Home Assistant 2024.10 or newer for this blueprint.

1. Copy [grid_load.yaml](grid_load.yaml) into `config/blueprints/automation/artemiuss/` and reload automations. Alternatively import the raw file URL in Settings → Automations & scenes → Blueprints.
2. Create two Toggle helpers per load. One enables the rule and one records a pending restoration. Start both **off**. Use a separate pending helper for every switch.
3. Create one automation from the blueprint for each supported load. Select a grid binary sensor, inverter connection binary sensor, voltage sensor in volts, switch and both helpers. Both binary sensors must report on in normal operation.
4. Set voltage limits to suit your equipment. The example values refer to a 230 V installation. Set different delays to stagger restarts. Use the [example card](card.yaml) with your enable helpers and remove unused rows.
5. Test with a virtual switch before enabling a real load. Remove competing rules controlling the same outlet.

## Behavior

The rule checks grid and enable changes and reconciles every 30 seconds. It waits for a confirmed switch-off before marking a load for restoration. When restoration is enabled, the grid must stay on for the configured delay, the inverter must be connected and the voltage must be in range with a report received since the grid returned and less than 60 seconds old. Only grid presence is timed continuously.

A manually disabled outlet stays off under normal grid conditions. Turning an outlet on after the grid returns cancels its pending restoration at once, so it stays off if you turn it off again. An outlet that is still on when the grid returns needs no restart either. Turning it on and off during an outage does not cancel restoration. During an outage, turn off the participation toggle to cancel pending restoration. A command to turn off an outlet that is already off cannot be distinguished from inactivity. A failed restoration needs manual review.

Use automatic restoration only with equipment designed for unattended restart. This is a convenience automation, not electrical protection.

## Upgrade and rollback

Version 0.3 groups the editor fields. Version 0.4 adds optional setup checks and rejects conflicting assignments. All previous input IDs and defaults remain available. Keep the original blueprint path so existing automations still find it.

Save the blueprint and automation YAML. Record any pending restorations. Update outside an outage with the affected automations disabled. Replace the blueprint at the same path, reload automations and verify the helper assignments and restore setting. Test on a simulated load before re-enabling. To revert, restore the saved files, reload and review pending flags first.

## Verification

CI checks disconnection, opt-in restoration, stale readings, voltage boundaries and manual cancellation using a virtual switch. See [local test instructions](CONTRIBUTING.md) and [private security reporting](SECURITY.md).

## Home Assistant Power

[Battery Tray](https://github.com/artemiuss/ha-battery-tray) · [Battery Forecast](https://github.com/artemiuss/ha-battery-forecast) · **Grid Load Manager** · [Power-Aware Updates](https://github.com/artemiuss/ha-power-aware-updates) · [Plug Monitoring](https://github.com/artemiuss/ha-plug-monitoring)

[Browse the collection](https://github.com/search?q=user%3Aartemiuss+topic%3Aha-power-suite&type=repositories)
