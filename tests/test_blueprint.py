"""Run the published blueprint through Home Assistant without physical devices."""

import asyncio
import tempfile
import time
from pathlib import Path

from homeassistant import bootstrap, config_entries, loader
from homeassistant.components.automation.config import (
    AUTOMATION_BLUEPRINT_SCHEMA,
    async_validate_config_item,
)
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers.script import Script
from homeassistant.util.yaml import load_yaml

ROOT = Path(__file__).resolve().parents[1]
FILENAME = "grid_load.yaml"
INPUTS = {
    "grid": "binary_sensor.grid",
    "connection": "binary_sensor.connected",
    "voltage": "sensor.voltage",
    "load": "switch.load",
    "pending": "input_boolean.pending",
    "enabled": "input_boolean.enabled",
}


async def run(directory):
    hass = HomeAssistant(directory)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    await loader.async_get_custom_components(hass)
    assert await bootstrap.async_load_base_functionality(hass)
    source = load_yaml(str(ROOT / FILENAME))
    blueprint = Blueprint(
        source, expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA
    )
    assert not blueprint.validate()
    sections = source["blueprint"]["input"]
    assert set(sections) == {'setup', 'power_supply', 'controlled_device', 'shedding', 'recovery'}
    assert set(blueprint.inputs) == set('check_only grid connection voltage load enabled pending priority battery normal_at high_at restore minimum maximum settle'.split())
    assert blueprint.inputs["restore"]["default"] is False
    for section in sections.values():
        if section.get("collapsed"):
            assert all("default" in field for field in section["input"].values())
    print("PASS editor sections, stable input IDs and opt-in defaults")
    assert load_yaml(str(ROOT / "card.yaml"))["show_header_toggle"] is False
    assert blueprint.inputs["check_only"]["default"] is False
    calls = []
    reports = []

    async def report(call):
        reports.append(call.data["message"])
        calls.append("persistent_notification.create")

    hass.services.async_register("persistent_notification", "create", report)

    async def compile_rule(**options):
        values = BlueprintInputs(
            blueprint, {"use_blueprint": {"input": {**INPUTS, **options}}}
        )
        values.validate()
        config = await async_validate_config_item(hass, "test", values.async_substitute())
        assert config["triggers"]
        return Script(
            hass, config["actions"], "test", "automation", variables=config["variables"]
        )

    def set_state(key, value, age=0, attrs=None):
        hass.states.async_set(
            INPUTS.get(key, key), str(value), attrs, timestamp=time.time() - age
        )

    async def expect(rule, label, *expected, variables=None):
        calls.clear()
        await asyncio.wait_for(rule.async_run(variables or {}, Context()), timeout=5)
        assert calls == list(expected), (label, calls, expected)
        print("PASS", label)

    during_clear = None

    async def record(call):
        target, = call.data["entity_id"]
        calls.append((target, call.service))
        hass.states.async_set(target, "on" if call.service == "turn_on" else "off")
        if target == INPUTS["pending"] and call.service == "turn_off" and during_clear:
            during_clear()

    for domain in ("switch", "input_boolean"):
        for service in ("turn_on", "turn_off"):
            hass.services.async_register(domain, service, record)

    assert blueprint.inputs["restore"]["default"] is False
    manual = await compile_rule()
    restore = await compile_rule(restore=True)
    off = ("switch.load", "turn_off")
    on = ("switch.load", "turn_on")
    mark = ("input_boolean.pending", "turn_on")
    clear = ("input_boolean.pending", "turn_off")
    set_state("grid", "off")
    set_state("connection", "on")
    set_state("enabled", "on")
    set_state("pending", "off")
    set_state("load", "on")
    set_state("voltage", 230)
    notification = "persistent_notification.create"
    check = await compile_rule(check_only=True, restore=True)
    await expect(check, "safe setup during outage", notification)
    assert "Inputs look valid" in reports[-1]
    await expect(check, "periodic check remains silent", variables={"trigger": {"platform": "time_pattern"}})
    await expect(await compile_rule(check_only=True, pending=INPUTS["enabled"]), "duplicate helper report", notification)
    assert "separate toggle" in reports[-1]
    await expect(await compile_rule(pending=INPUTS["enabled"]), "duplicate helpers blocked")
    await expect(await compile_rule(check_only=True, minimum=240, maximum=220), "inverted limits", notification)
    assert "Minimum voltage" in reports[-1]
    await expect(manual, "no automatic restoration by default", off)
    await expect(restore, "already off before loss")
    set_state("load", "on")
    set_state("connection", "off")
    await expect(restore, "disconnected inverter")
    set_state("connection", "on")
    await expect(restore, "confirmed switch-off", off, mark)
    await expect(restore, "repeated outage reading")
    set_state("grid", "on")
    await expect(restore, "settling")
    set_state("grid", "off")
    set_state("grid", "on", age=65)
    for voltage in ("unknown", 185, 255):
        set_state("voltage", voltage)
        await expect(restore, f"blocked at {voltage} V")
    set_state("voltage", 230, age=65)
    await expect(restore, "stale voltage")
    set_state("voltage", 232)
    set_state("voltage", 232, attrs={"unit_of_measurement": "mV"})
    await expect(restore, "wrong voltage units")
    set_state("voltage", 232, attrs={"unit_of_measurement": "V"})
    await expect(restore, "normal restoration clears pending first", clear, on)
    set_state("load", "off")
    await expect(restore, "respect manual off")
    set_state("pending", "on")
    set_state("enabled", "off")
    await expect(restore, "cancel restoration", clear)
    set_state("enabled", "on")
    await expect(restore, "cancelled load stays off")

    assert blueprint.inputs["priority"]["default"] == "low"
    assert blueprint.inputs["battery"]["default"] == ""
    normal = await compile_rule(priority="normal", battery="sensor.soc")
    high = await compile_rule(priority="high", battery="sensor.soc", restore=True)
    set_state("grid", "off")
    set_state("load", "on")
    set_state("pending", "off")
    await expect(await compile_rule(priority="normal"), "missing battery prevents staged shutdown")
    await expect(await compile_rule(priority="normal", check_only=True), "missing battery report", notification)
    assert "recent percentage" in reports[-1]
    for value, age, unit in [(20, 301, "%"), (20, 0, "V"), (-1, 0, "%"), ("unavailable", 0, "%"), (71, 0, "%")]:
        set_state("sensor.soc", value, age=age, attrs={"unit_of_measurement": unit})
        await expect(normal, f"deferred at {value} {unit} with age {age}")
    set_state("sensor.soc", 70, attrs={"unit_of_measurement": "%"})
    await expect(high, "high priority survives normal threshold")
    await expect(normal, "normal threshold is inclusive", off)
    set_state("load", "on")
    set_state("sensor.soc", 30, attrs={"unit_of_measurement": "%"})
    await expect(await compile_rule(priority="high", battery="sensor.soc", normal_at=20, high_at=30),
                 "inverted thresholds blocked")
    await expect(await compile_rule(priority="high", battery="sensor.soc", high_at=25),
                 "custom threshold")
    await expect(high, "high threshold with opt-in restoration", off, mark)
    set_state("sensor.soc", 90, attrs={"unit_of_measurement": "%"})
    await expect(high, "no restart on charge rebound during outage")
    set_state("grid", "on", age=65)
    set_state("voltage", 230)
    await expect(high, "existing restoration checks still apply", clear, on)
    for key, value in (("grid", "off"), ("connection", "off"), ("enabled", "off"),
                       ("pending", "on"), ("load", "on"), ("voltage", 170)):
        set_state("grid", "off")
        set_state("grid", "on", age=65)
        set_state("connection", "on")
        set_state("enabled", "on")
        set_state("pending", "on")
        set_state("load", "off")
        set_state("voltage", 231)
        during_clear = lambda k=key, v=value: set_state(k, v)
        await expect(restore, f"cancel restart if {key} changes while clearing pending", clear)
    during_clear = None
    set_state("voltage", 231)
    set_state("pending", "on")
    await expect(manual, "stale pending never overrides disabled restoration", clear)
    await hass.async_stop(force=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with tempfile.TemporaryDirectory() as directory:
        asyncio.run(run(directory))
