"""A Kobra X's camera light, beside its head light (#63).

A Kobra X answers a light query with two lights: type 1, the head light,
and type 3, the camera light, the one LED its owner can actually see. The
integration only ever read and switched the lowest type, so its one light
entity switched the head light and the camera light could not be reached.

The printer light keeps the lowest type, so nothing an owner has set up on
it changes. The camera light is a second entity, created only on a printer
that has reported types 1 and 3: on a Photon P1 Max, type 3 is the only
light, and it is the printer light; a Kobra S1 names type 3 beside type 2
but does not act on it, so it gets no camera light either.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import pytest
from anycubic_cloud_api import AnycubicPrinter
from anycubic_cloud_api.data_models.consumable import AnycubicConsumableData
from helpers import PRINTER_ID, build_printer
from helpers import setup_entry as _setup
from homeassistant.core import HomeAssistant

from custom_components.anycubic_cloud.const import ATTR_LIGHT_TYPES

PRINTER_LIGHT = "light.anycubic_kobra_s1_printer_light"
CAMERA_LIGHT = "light.anycubic_kobra_s1_camera_light"


def _query(*lights: tuple[int, int]) -> dict:
    return {
        "type": "light",
        "action": "query",
        "state": "done",
        "data": {
            "lights": [
                {"type": light_type, "status": status, "brightness": 100 if status else 0} for light_type, status in lights
            ]
        },
    }


def _control(light_type: int, status: int) -> dict:
    return {
        "type": "light",
        "action": "control",
        "state": "done",
        "data": {"type": light_type, "status": status, "brightness": 100 if status else 0},
    }


def _report(printer: AnycubicPrinter, payload: dict) -> None:
    printer.process_mqtt_update("anycubic/printer/light", AnycubicConsumableData(json.loads(json.dumps(payload))))


# The head light on and the camera light off, as in a Kobra X's diagnostics.
KOBRA_X_LIGHTS = _query((3, 0), (1, 1))


async def _setup_with(hass: HomeAssistant, entry, payload: dict):
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    _report(coordinator.get_printer_for_id(PRINTER_ID), payload)
    await coordinator._async_force_data_refresh()
    await hass.async_block_till_done()
    return coordinator


@pytest.fixture
def fresh_printer_each_fetch(mock_api):
    """A new printer object per fetch, as the cloud gives: a rebuild forgets."""
    api, printer = mock_api
    api.printer_info_for_id = AsyncMock(side_effect=lambda *a, **k: build_printer())
    return api, printer


class TestAKobraX:
    async def test_it_gets_a_camera_light_and_keeps_its_printer_light(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        await _setup_with(hass, mock_entry, KOBRA_X_LIGHTS)

        assert hass.states.get(PRINTER_LIGHT).state == "on"  # type 1, the head light
        assert hass.states.get(CAMERA_LIGHT).state == "off"  # type 3

    async def test_each_light_follows_its_own_reports(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        coordinator = await _setup_with(hass, mock_entry, KOBRA_X_LIGHTS)
        printer = coordinator.get_printer_for_id(PRINTER_ID)

        _report(printer, _control(3, 1))
        await coordinator._async_force_data_refresh()
        await hass.async_block_till_done()

        assert hass.states.get(CAMERA_LIGHT).state == "on"
        assert hass.states.get(PRINTER_LIGHT).state == "on"

        _report(printer, _control(1, 0))
        await coordinator._async_force_data_refresh()
        await hass.async_block_till_done()

        assert hass.states.get(PRINTER_LIGHT).state == "off"
        assert hass.states.get(CAMERA_LIGHT).state == "on"

    @pytest.mark.parametrize(
        ("entity_id", "service", "light_type"),
        [
            (CAMERA_LIGHT, "turn_on", 3),
            (CAMERA_LIGHT, "turn_off", 3),
            (PRINTER_LIGHT, "turn_on", None),
            (PRINTER_LIGHT, "turn_off", None),
        ],
    )
    async def test_each_entity_switches_its_own_light(
        self, hass: HomeAssistant, mock_entry, mock_api, entity_id, service, light_type
    ) -> None:
        coordinator = await _setup_with(hass, mock_entry, KOBRA_X_LIGHTS)

        with patch.object(coordinator, "set_printer_light", AsyncMock()) as set_light:
            await hass.services.async_call("light", service, {"entity_id": entity_id}, blocking=True)

        assert set_light.await_args.kwargs["light_type"] == light_type
        assert set_light.await_args.kwargs["light_on"] is (service == "turn_on")

    async def test_the_order_names_the_camera_light(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        coordinator = await _setup_with(hass, mock_entry, KOBRA_X_LIGHTS)

        with (
            patch.object(AnycubicPrinter, "set_light", AsyncMock()) as set_light,
            patch.object(coordinator, "_connect_mqtt_for_action_response", AsyncMock()),
        ):
            await coordinator.set_printer_light(PRINTER_ID, light_on=True, brightness=100, light_type=3)

        assert set_light.await_args.kwargs == {"light_on": True, "brightness": 100, "light_type": 3}

    async def test_both_types_are_remembered(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        coordinator = await _setup_with(hass, mock_entry, KOBRA_X_LIGHTS)

        assert coordinator._remembered_light_types(PRINTER_ID) == [1, 3]

    async def test_a_store_holding_only_the_head_light_learns_the_camera_light(
        self, hass: HomeAssistant, mock_entry, mock_api
    ) -> None:
        """Every 2.x Kobra X install has [1] stored: the lowest type was all
        that was ever written down."""
        await _setup(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._capabilities = {"printers": {str(PRINTER_ID): {ATTR_LIGHT_TYPES: [1]}}}

        _report(coordinator.get_printer_for_id(PRINTER_ID), KOBRA_X_LIGHTS)
        await coordinator._async_force_data_refresh()
        await hass.async_block_till_done()

        assert coordinator._remembered_light_types(PRINTER_ID) == [1, 3]
        assert hass.states.get(CAMERA_LIGHT) is not None

    async def test_three_lights_including_1_and_3_get_a_camera_light(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        await _setup_with(hass, mock_entry, _query((3, 1), (2, 0), (1, 0)))

        assert hass.states.get(CAMERA_LIGHT).state == "on"
        assert hass.states.get(PRINTER_LIGHT).state == "off"

    async def test_it_survives_a_reload_as_unknown_until_the_printer_speaks(
        self, hass: HomeAssistant, mock_entry, fresh_printer_each_fetch
    ) -> None:
        await _setup_with(hass, mock_entry, KOBRA_X_LIGHTS)

        await hass.config_entries.async_reload(mock_entry.entry_id)
        await hass.async_block_till_done()

        assert hass.states.get(CAMERA_LIGHT).state == "unknown"
        assert hass.states.get(PRINTER_LIGHT).state == "unknown"


class TestPrintersWithOneLight:
    async def test_a_kobra_s1_gets_no_camera_light(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        await _setup_with(hass, mock_entry, _query((2, 1)))

        assert hass.states.get(PRINTER_LIGHT).state == "on"
        assert hass.states.get(CAMERA_LIGHT) is None

    async def test_a_printer_whose_only_light_is_type_3_has_it_as_the_printer_light(
        self, hass: HomeAssistant, mock_entry, mock_api
    ) -> None:
        """A Photon P1 Max reports type 3 alone."""
        coordinator = await _setup_with(hass, mock_entry, _query((3, 1)))

        assert hass.states.get(PRINTER_LIGHT).state == "on"
        assert hass.states.get(CAMERA_LIGHT) is None

        with patch.object(coordinator, "set_printer_light", AsyncMock()) as set_light:
            await hass.services.async_call("light", "turn_off", {"entity_id": PRINTER_LIGHT}, blocking=True)

        assert set_light.await_args.kwargs["light_type"] is None

    async def test_a_kobra_s1_naming_type_3_beside_type_2_gets_no_camera_light(
        self, hass: HomeAssistant, mock_entry, mock_api
    ) -> None:
        """A real Kobra S1's light query names 3 and 2, and it answers no order for 3."""
        coordinator = await _setup_with(hass, mock_entry, _query((3, 0), (2, 1)))

        assert hass.states.get(PRINTER_LIGHT).state == "on"
        assert hass.states.get(CAMERA_LIGHT) is None

        with patch.object(coordinator, "set_printer_light", AsyncMock()) as set_light:
            await hass.services.async_call("light", "turn_off", {"entity_id": PRINTER_LIGHT}, blocking=True)

        assert set_light.await_args.kwargs["light_type"] is None
        assert coordinator.get_printer_for_id(PRINTER_ID).light_types[0] == 2

    async def test_a_kobra_s1_remembering_2_and_3_gets_no_camera_light(
        self, hass: HomeAssistant, mock_entry, mock_api
    ) -> None:
        """The store a real Kobra S1 install holds."""
        await _setup(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._capabilities = {"printers": {str(PRINTER_ID): {ATTR_LIGHT_TYPES: [2, 3]}}}

        await coordinator._async_force_data_refresh()
        await hass.async_block_till_done()

        assert hass.states.get(CAMERA_LIGHT) is None

    async def test_no_light_reported_means_no_camera_light(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        await _setup(hass, mock_entry)

        assert hass.states.get(CAMERA_LIGHT) is None
