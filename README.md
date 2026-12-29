# Grid Load Manager

[Project catalog](https://artemiuss.github.io/ha-power-suite/) · [Installation diagnostics](https://github.com/artemiuss/ha-power-suite/blob/main/docs/diagnostics.md)

Choose which outlets participate in an outage rule. On grid loss, disconnect a selected load immediately or at a battery threshold. Restoration is disabled by default.

[![CI](https://github.com/artemiuss/ha-grid-load-manager/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/artemiuss/ha-grid-load-manager/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/artemiuss/ha-grid-load-manager)](https://github.com/artemiuss/ha-grid-load-manager/releases/latest)

[Download the latest release](https://github.com/artemiuss/ha-grid-load-manager/releases/latest) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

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

## Install

[![Import blueprint into Home Assistant](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fartemiuss%2Fha-grid-load-manager%2Fblob%2Fmain%2Fgrid_load.yaml)

Use the button to preview and import from the main branch. For a specific release use the YAML file from that release. The editor groups settings into **Check your setup**, **Power supply**, **Load and helpers**, **Outage priority**, **Automatic restoration**. Sections require Home Assistant 2024.10 or newer for this blueprint.

1. Copy [grid_load.yaml](grid_load.yaml) into `config/blueprints/automation/artemiuss/` and reload automations. Alternatively import the raw file URL in Settings → Automations & scenes → Blueprints.
2. Create two Toggle helpers per load. One enables the rule and one records a pending restoration. Start both **off**. Use a separate pending helper for every switch.
3. Create one automation from the blueprint for each supported load. Select a grid binary sensor, inverter connection binary sensor, voltage sensor in volts, switch and both helpers. Both binary sensors must report on in normal operation.
4. Set voltage limits to suit your equipment. The example values refer to a 230 V installation. Set different delays to stagger restarts. Use the [example card](card.yaml) with your enable helpers and remove unused rows.
5. Test with a virtual switch before enabling a real load. Remove competing rules controlling the same outlet.

## Behavior

The rule checks grid and enable changes and reconciles every 30 seconds. It waits for a confirmed switch-off before marking a load for restoration. When restoration is enabled, the grid must stay on for the configured delay, the inverter must be connected and the voltage must be in range with a report less than 60 seconds old. Only grid presence is timed continuously.

A manually disabled outlet stays off under normal grid conditions. During an outage, turn off the participation toggle to cancel pending restoration. A command to turn off an outlet that is already off cannot be distinguished from inactivity. A failed restoration needs manual review.

Use automatic restoration only with equipment designed for unattended restart. This is a convenience automation, not electrical protection.

## Upgrade and rollback

Version 0.3 groups the editor fields. Version 0.4 adds optional setup checks and rejects conflicting assignments. All previous input IDs and defaults remain available. Keep the original blueprint path so existing automations still find it.

Save the blueprint and automation YAML. Record any pending restorations. Update outside an outage with the affected automations disabled. Replace the blueprint at the same path, reload automations and verify the helper assignments and restore setting. Test on a simulated load before re-enabling. To revert, restore the saved files, reload and review pending flags first.

## Verification

CI checks disconnection, opt-in restoration, stale readings, voltage boundaries and manual cancellation using a virtual switch. See [local test instructions](CONTRIBUTING.md) and [private security reporting](SECURITY.md).

## Home Assistant Power

[Battery Tray](https://github.com/artemiuss/ha-battery-tray) · [Battery Forecast](https://github.com/artemiuss/ha-battery-forecast) · **Grid Load Manager** · [Power-Aware Updates](https://github.com/artemiuss/ha-power-aware-updates) · [Plug Monitoring](https://github.com/artemiuss/ha-plug-monitoring)

[Browse the collection](https://github.com/search?q=user%3Aartemiuss+topic%3Aha-power-suite&type=repositories)
