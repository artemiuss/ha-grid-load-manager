"""Exercise the installed dashboard template and optional rule in isolated HA Core."""

import asyncio
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from homeassistant import bootstrap, config_entries, loader
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA, async_validate_config_item
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers.script import Script
from homeassistant.helpers.template import Template
from homeassistant.util import dt as dt_util
from homeassistant.util.yaml import load_yaml

ROOT = Path(__file__).resolve().parents[1]
NY = ZoneInfo("America/New_York")
TARGET = "input_datetime.grid_autonomy_target"
HOUSE = "sensor.inverter_load_power"
BATTERY = "sensor.inverter_battery"
RESERVE = "number.inverter_battery_shutdown_soc"
WORKSHOP = "sensor.workshop_power"
OFFICE = "sensor.office_power"


def render_card(hass):
    card = load_yaml(str(ROOT / "autonomy-card.yaml"))
    frame, hidden = card["cards"]
    selector, markdown = frame["entities"]
    assert selector["entity"] == TARGET
    assert markdown["type"] == "custom:hui-markdown-card" and markdown["text_only"] is True
    # The hidden card makes Home Assistant load the Markdown element.
    assert hidden["type"] == "markdown" and hidden["show_empty"] is False
    assert Template(hidden["content"], hass).async_render(parse_result=False) == ""
    source = markdown["content"]
    # 10 kWh at 50% with 10% reserve gives 4 kWh after applying unity losses.
    source = source.replace("14400", "10000").replace("1.07", "1")
    inputs = {
        TARGET: ("08:00:00", None),
        HOUSE: (1000, "W"),
        BATTERY: (50, "%"),
        RESERVE: (10, "%"),
        WORKSHOP: (300, "W"),
        OFFICE: (200, "W"),
        "switch.workshop": ("on", None),
        "switch.office": ("on", None),
    }

    def preview(at="2026-12-10T00:00", overrides=None, text=source):
        now = datetime.fromisoformat(at).replace(tzinfo=NY)
        for key, reading in (inputs | (overrides or {})).items():
            hass.states.async_remove(key)
            if reading is None:
                continue
            value, unit, *age = reading
            hass.states.async_set(
                key, str(value), {"unit_of_measurement": unit},
                timestamp=now.timestamp() - (age[0] if age else 0),
            )
        with (
            patch.object(dt_util, "now", return_value=now),
            patch.object(dt_util, "start_of_local_day", return_value=now.replace(hour=0, minute=0)),
        ):
            return Template(text, hass).async_render(parse_result=False)

    card = preview()
    assert "\n1. Workshop · 300 W\n2. Office · 200 W" in card  # Indented Markdown would render as code.
    assert "08:00 today" in card and "500 W" in card and "8h 00m to go" in card
    # A reading taken now says nothing certain about the average, so no runtime is promised.
    assert "backup" not in card and "Still need" not in card
    assert "Office" not in preview(overrides={HOUSE: (750, "W")})
    assert "On track" in preview(overrides={HOUSE: (500, "W")})
    assert "at least 1 W" in preview(overrides={HOUSE: (500.1, "W")})
    assert "On track" in preview(overrides={HOUSE: (0, "W")})
    assert "0 W available" in preview(overrides={BATTERY: (10, "%")})
    # The average decides, the live reading only checks the suggested loads.
    averaged = source.replace("average = ''", "average = 'sensor.house_average'")
    usual = {"sensor.house_average": (500, "W")}
    assert "Now 1000 W" in card and "Stay under **500 W**" in card
    assert "Average now 500 W" in preview(overrides=usual, text=averaged)
    assert "On track" in preview(overrides=usual, text=averaged)
    busy = preview(overrides={"sensor.house_average": (750, "W"), HOUSE: (900, "W"), WORKSHOP: (800, "W"),
                              OFFICE: (50, "W")}, text=averaged)
    assert "at least 250 W" in busy and "1. Workshop · 800 W" in busy and "Office" not in busy and "backup" not in busy and "duplicate" not in busy
    assert "duplicate" in preview(overrides={"sensor.house_average": (900, "W"), HOUSE: (400, "W")}, text=averaged)
    for bad in (None, ("unknown", "W"), (500, "kW"), (500, "W", 300)):
        assert "Check house load" in preview(overrides={"sensor.house_average": bad}, text=averaged)
    # Decimal readings that match exactly must not fail on a binary rounding error.
    exact = {BATTERY: (39, "%"), WORKSHOP: (310.1, "W"), OFFICE: (210.3, "W")}
    for total in (520.4, 520.5):
        card = preview(overrides=exact | {HOUSE: (total, "W")}, text=markdown["content"])
        assert "1. Workshop · 310.1 W" in card and "Office" not in card and "duplicate" not in card, card
    assert "duplicate" in preview(overrides=exact | {HOUSE: (520.3, "W")}, text=markdown["content"])
    enough = preview(overrides={HOUSE: (700.7, "W"), WORKSHOP: (100.1, "W"), OFFICE: (100.6, "W")})
    assert "2. Office" in enough and "Still need" not in enough, enough
    assert "Still need to save 1 W" in preview(
        overrides={HOUSE: (700.8, "W"), WORKSHOP: (100.1, "W"), OFFICE: (100.6, "W")})
    assert "Office" not in preview(overrides={HOUSE: (700.7, "W"), WORKSHOP: (200.7, "W")})
    assert "Still need to save 1 W" in preview(
        overrides={HOUSE: (701.7, "W"), WORKSHOP: (100.1, "W"), OFFICE: (100.6, "W")})
    assert "On track" in preview(overrides={HOUSE: (500.00000000000006, "W")})
    assert "On track" in preview(overrides={BATTERY: (34.8, "%"), HOUSE: (310, "W")})
    assert "estimate floor" in preview(overrides={BATTERY: (11, "%")})
    assert "250 W" in preview(text=source.replace("losses = 1", "losses = 2"))
    print("PASS energy, loss factor, reserve, exact budget, ordered suggestions and shortfall")

    for key, bad in [
        (TARGET, ("25:00:00", None)), (BATTERY, (50, "%", 300)),
        (BATTERY, ("unknown", "%")), (BATTERY, (101, "%")),
        (RESERVE, (10, "V")), (HOUSE, (-1, "W")), (HOUSE, (1, "kW")),
        (HOUSE, (1000, "W", 300)), (HOUSE, (1000, "W", -1)),
    ]:
        for value in (None, bad):
            assert "Stay under" not in preview(overrides={key: value}), (key, value)
    assert "Stay under" in preview(overrides={RESERVE: (10, "%", 3600)})
    for key, bad in [
        (WORKSHOP, (300, "W", 300)), (WORKSHOP, (1, "kW")), (WORKSHOP, None),
        ("switch.workshop", ("off", None)), ("switch.workshop", ("unavailable", None)),
        ("switch.workshop", ("on", None, 300)),
    ]:
        value = preview(overrides={key: bad})
        assert "Workshop" not in value and "Still need to save 300 W" in value
    assert "Workshop" in preview(text=source.replace("'switch': 'switch.workshop', ", ""),
                                 overrides={"switch.workshop": None})
    assert "duplicate" in preview(text=source.replace(OFFICE, WORKSHOP))
    assert "duplicate" in preview(overrides={WORKSHOP: (900, "W")})
    print("PASS missing, stale, wrong units, invalid state, optional switches and duplicate load guards")

    assert "08:00 tomorrow** · 24h" in preview("2026-12-10T08:00")
    assert "08:00 tomorrow** · 9h" in preview("2026-12-10T23:00")
    for date, hours, skipped in [("2026-03-08", 7, "02:30:00"), ("2026-11-01", 9, "01:30:00")]:
        assert f"{hours}h 00m to go" in preview(date)
        assert "clock change" in preview(date, {TARGET: (skipped, None)})
    print("PASS local midnight, next occurrence and both DST transitions")


async def exercise_rule(hass):
    source = load_yaml(str(ROOT / "autonomy.yaml"))
    blueprint = Blueprint(source, expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA)
    assert not blueprint.validate()
    assert blueprint.inputs["live"]["default"] is False
    request = "input_boolean.request"
    grid = "binary_sensor.grid"
    connection = "binary_sensor.connected"
    load = "switch.workshop"
    options = dict(request=request, grid=grid, connection=connection, load=load, target=TARGET,
                   battery=BATTERY, reserve=RESERVE, house=HOUSE, capacity=10000,
                   losses=1, meter=WORKSHOP)

    async def compile_rule(**extra):
        bp = BlueprintInputs(blueprint, {"use_blueprint": {"input": options | extra}})
        bp.validate()
        raw = bp.async_substitute()
        await async_validate_config_item(hass, "test", raw)
        # Advance a synthetic clock in place of waiting one minute between samples.
        assert raw["actions"][3] == {"delay": "00:01:00"}
        raw["actions"][3] = {"action": "fixture.advance"}
        cfg = await async_validate_config_item(hass, "test", raw)
        return Script(hass, cfg["actions"], "test", "automation", variables=cfg["variables"])

    preview = await compile_rule()
    live = await compile_rule(live=True)
    baseline = datetime(2026, 12, 10, tzinfo=NY)
    now = baseline
    initial = {
        request: ("on", None, 0), grid: ("off", None, 61),
        connection: ("on", None, 61), load: ("on", None, 0), TARGET: ("08:00:00", None, 0),
        BATTERY: (50, "%", 0), RESERVE: (10, "%", 0), HOUSE: (1000, "W", 0),
        WORKSHOP: (300, "W", 0),
    }
    calls = []
    changes = {}
    user = Context(user_id="fixture")

    def state(key, value, unit=None, age=0):
        hass.states.async_set(key, str(value), {"unit_of_measurement": unit},
                              timestamp=now.timestamp() - age, context=user)

    async def advance(call):
        nonlocal now
        now += timedelta(seconds=60)
        refresh = {HOUSE: initial[HOUSE], WORKSHOP: initial[WORKSHOP], BATTERY: initial[BATTERY],
                   grid: ("off",), connection: ("on",)}
        for key, reading in (refresh | changes).items():
            if reading is not None:
                state(key, *reading)

    async def record(call):
        calls.append(call.data.get("entity_id", ["report"])[0])

    hass.services.async_register("fixture", "advance", advance)
    hass.services.async_register("persistent_notification", "create", record)
    hass.services.async_register("switch", "turn_off", record)

    async def expect(rule, expected, *, manual=False, before=None, during=None, touch=()):
        nonlocal now, changes
        now = baseline
        changes = during or {}
        calls.clear()
        for key in initial:
            hass.states.async_remove(key)
        state(request, "off", age=30)
        old = hass.states.get(request)
        for key, reading in (initial | (before or {})).items():
            if reading is not None:
                state(key, *reading)
        # Repeat an unchanged value just before the request: it stays fresh for
        # the first check but is not a new report after the one-minute wait.
        for key in touch:
            state(key, *initial[key][:2], 1)
            assert hass.states.get(key).last_changed.timestamp() == now.timestamp() - initial[key][2]
        event = dict(platform="state", from_state=old, to_state=hass.states.get(request), entity_id=request)
        with (
            patch.object(dt_util, "now", side_effect=lambda: now),
            patch.object(dt_util, "start_of_local_day", return_value=baseline),
        ):
            await rule.async_run({} if manual else {"trigger": event}, Context())
        assert calls == expected, (calls, expected, before, during)

    await expect(preview, ["report"])
    await expect(live, ["report"], manual=True)
    await expect(live, [load])
    for key, bad in [
        (grid, ("on",)), (connection, ("off",)), (load, ("unavailable",)),
        (TARGET, ("unknown",)), (BATTERY, None), (BATTERY, (50, "%", 120)),
        (WORKSHOP, (5, "W")), (WORKSHOP, (300, "kW")), (RESERVE, (51, "%")),
        (HOUSE, (590, "W")), (HOUSE, (1100, "W", -1)), (grid, ("off", None, 59)),
    ]:
        await expect(live, ["report"], before={key: bad})
    for key, bad in [
        (grid, ("on",)), (connection, ("off",)), (request, ("off",)), (load, ("off",)),
        (WORKSHOP, None), (HOUSE, None), (HOUSE, (550, "W")), (TARGET, ("09:00:00",)),
        (BATTERY, ("unavailable", "%")), (RESERVE, (5, "%")),
    ]:
        await expect(live, [], during={key: bad})
    await expect(live, [load], touch=[grid, connection, BATTERY, HOUSE, WORKSHOP])
    for key in (grid, connection, BATTERY, HOUSE, WORKSHOP):
        await expect(live, [], touch=[key], during={key: None})
    print("PASS default preview, manual run, one target, outage, freshness, cancellation and rechecks")
    print("PASS no switch-off unless grid, connection, charge and both meters report during the wait")


async def run(directory):
    hass = HomeAssistant(directory)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    await loader.async_get_custom_components(hass)
    assert await bootstrap.async_load_base_functionality(hass)
    try:
        render_card(hass)
        await exercise_rule(hass)
    finally:
        await hass.async_stop(force=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with tempfile.TemporaryDirectory() as directory:
        asyncio.run(run(directory))
