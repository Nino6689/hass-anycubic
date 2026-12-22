"""Shared building blocks for the test suite.

Kept out of conftest.py so test modules can import them directly. tests/ is
deliberately not a package -- adding __init__.py makes pytest load the Home
Assistant plugin twice and its caplog fixture then recurses.
"""

from __future__ import annotations

import copy
import json
import pathlib
from unittest.mock import MagicMock

from anycubic_cloud_api import AnycubicPrinter
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "printer_kobra_s1.json"
PRINTER_ID = 12345678
# Valid JWT shape with a far-future exp, so token-expiry repairs stay quiet.
TEST_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJleHAiOjQ4ODM5NjgwMDB9.sig"


def _slot(index: int, colour: list[int], material: str = "PLA High Speed") -> dict:
    return {
        "index": index,
        "sku": "",
        "type": material,
        "color": colour,
        "status": 5,
        "edit_status": 1,
        "color_group": [[*colour, 255]],
        "icon_type": 0,
        "consumables_percent": 100,
    }


# The second ACE 2 Pro on the Kobra 4 in #51, as its diagnostics report it.
SECOND_ACE_SLOTS = [
    _slot(0, [255, 115, 56]),
    _slot(1, [33, 39, 33]),
    _slot(2, [253, 219, 39]),
    _slot(3, [61, 178, 78]),
]


def build_printer(ace_units: int = 1) -> AnycubicPrinter:
    """Build a real printer object from the captured cloud payload.

    `ace_units` clones the captured box to model a printer with more than one
    ACE attached. There is no second unit on the development machine, so this
    is the only way the secondary entities are exercised at all (#33).
    """
    data = json.loads(FIXTURE.read_text())

    if ace_units > 1:
        box = data["multi_color_box"]
        boxes = [dict(box)] if isinstance(box, dict) else [dict(b) for b in box]
        first = boxes[0]
        # Each clone gets a DIFFERENT loaded slot on purpose. Identical boxes
        # would let a bug that reads the first box while claiming to read the
        # second pass every test -- which is exactly what happened before this
        # line said so.
        data = dict(data, multi_color_box=[dict(first, id=index, loaded_slot=index) for index in range(ace_units)])
        # The second unit holds different reels, for the same reason: slots
        # 5-8 that mirror 1-4 would hide a reading taken from the wrong box.
        # These are the second ACE 2 Pro's own slots from the #51 diagnostics.
        data["multi_color_box"][1]["slots"] = copy.deepcopy(SECOND_ACE_SLOTS)
    return AnycubicPrinter(
        api_parent=MagicMock(),
        machine_type=data["machine_type"],
        machine_name=data["name"],
        id=data["id"],
        name=data["name"],
        device_status=data["device_status"],
        is_printing=data["is_printing"],
        machine_mac=data["base"]["machine_mac"],
        fw_version=data["version"],
        machine_data=data["machine_data"],
        type_function_ids=data["type_function_ids"],
        parameter=data["parameter"],
        tools=data["tools"],
        multi_color_box=data["multi_color_box"],
        external_shelves=data.get("external_shelves"),
        # The fixture has always carried this; not passing it left every
        # FDM-only entity filtered out of every test, silently.
        material_type=data["base"]["material_type"],
        material_used=data["base"]["material_used"],
        print_totaltime=data["base"]["print_totaltime"],
        print_count=data["base"]["print_count"],
        ignore_init_errors=True,
    )


async def setup_entry(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Run setup for an entry and settle the event loop."""
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
