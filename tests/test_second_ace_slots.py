"""The second ACE unit's slots, 5-8 (#51).

Up to 2.9.12 a second unit had box-level entities only. Its reels had no
entities, and every gram fed from it was charged to no reel at all: spool
tracking, the feeding watch and job charging all read the first unit alone.

Nobody on the project owns two units. The second box here carries the reels
from the #51 diagnostics, and the multi-colour job is one of that printer's.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

import pytest
from helpers import PRINTER_ID, setup_entry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.anycubic_cloud.const import (
    ATTR_FILAMENT_USED_G,
    ATTR_SPOOL_PRICE_PER_KG,
    ATTR_SPOOL_SIGNATURE,
    ATTR_SPOOL_WEIGHT_G,
)
from custom_components.anycubic_cloud.coordinator import (
    _all_ace_spools,
    _drop_stray_slot_charges,
    _feeding_slot_index,
)
from custom_components.anycubic_cloud.filament import (
    attribute_job_to_slots,
    fed_shares,
)

# The #51 printer's eight reels, by colour, as the two units report them.
SLOT_COLOURS_51 = {
    0: [241, 240, 237],
    1: [225, 6, 0],
    2: [62, 85, 171],
    3: [117, 120, 123],
    4: [255, 115, 56],
    5: [33, 39, 33],
    6: [253, 219, 39],
    7: [61, 178, 78],
}
# One of its jobs: three materials, numbered by the slicer past four, in the
# file's own colours rather than the reels'.
PAINTS_51 = [
    {"filament_used": 10.99, "material_type": "PLA", "paint_color": [255, 255, 0], "paint_index": 1},
    {"filament_used": 11.43, "material_type": "PLA", "paint_color": [0, 0, 0], "paint_index": 3},
    {"filament_used": 11.69, "material_type": "PLA", "paint_color": [255, 0, 0], "paint_index": 5},
]


def _entity_id(hass: HomeAssistant, suffix: str) -> str | None:
    registry = er.async_get(hass)
    return next(
        (e.entity_id for e in registry.entities.values() if e.unique_id.endswith(f"-{suffix}")),
        None,
    )


async def _enable(hass: HomeAssistant, entry, *suffixes: str) -> list[str]:
    registry = er.async_get(hass)
    ids = []
    for suffix in suffixes:
        entity_id = _entity_id(hass, suffix)
        assert entity_id is not None, suffix
        registry.async_update_entity(entity_id, disabled_by=None)
        ids.append(entity_id)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    return ids


def _project(job_id, paint_infos=None):
    project = MagicMock()
    project.id = job_id
    project.slice_material_info_list = paint_infos
    return project


class TestFeedingSlotAcrossUnits:
    @staticmethod
    def _printer(primary, secondary):
        return SimpleNamespace(
            primary_multi_color_box_loaded_slot=primary,
            secondary_multi_color_box_loaded_slot=secondary,
        )

    def test_one_unit_is_unchanged(self) -> None:
        assert _feeding_slot_index(self._printer(2, None)) == 2
        assert _feeding_slot_index(self._printer(None, None)) is None

    def test_the_second_unit_feeding_is_slot_five_onwards(self) -> None:
        # The #51 diagnostics, taken mid-print: first unit -1, second slot 1.
        assert _feeding_slot_index(self._printer(-1, 1)) == 5
        assert _feeding_slot_index(self._printer(None, 0)) == 4

    def test_both_units_reporting_a_slot_is_no_answer(self) -> None:
        """Charging the wrong reel is worse than charging none."""
        assert _feeding_slot_index(self._printer(0, 1)) is None


class TestFeedingSlotFromTheCloudsBoxes:
    """The real printer object, built from the #51 printer list rows.

    An ACE 2 Pro marks every slot holding a reel with status 5. Up to
    2.9.13-beta.3 the library took that as "this slot is loaded" when a box
    said -1, so the idle first unit read as feeding from its first reel: with
    the second feeding, both units seemed loaded and nothing was charged, and
    between colours the first unit's reel was. The 18 December test print
    charged slots 1 and 2 most of the orange that ACE 2 slot 1 fed.
    """

    @staticmethod
    def _printer(first_loaded, second_loaded):
        from anycubic_cloud_api.data_models.printer import AnycubicPrinter

        def box(box_id, loaded_slot):
            return {
                "id": box_id,
                "loaded_slot": loaded_slot,
                "status": 2 if loaded_slot >= 0 else 1,
                "temp": 22,
                "slots": [
                    {
                        "index": i,
                        "sku": "",
                        "type": "PLA High Speed",
                        "color": SLOT_COLOURS_51[box_id * 4 + i],
                        "status": 5,
                        "edit_status": 0,
                    }
                    for i in range(4)
                ],
            }

        return AnycubicPrinter(
            api_parent=MagicMock(),
            machine_type=20028,
            machine_name="Kobra 4",
            id=1,
            multi_color_box=[box(0, first_loaded), box(1, second_loaded)],
            ignore_init_errors=True,
        )

    def test_the_second_unit_feeding_is_seen(self) -> None:
        assert _feeding_slot_index(self._printer(-1, 0)) == 4
        assert _feeding_slot_index(self._printer(-1, 1)) == 5

    def test_the_first_unit_feeding_is_seen(self) -> None:
        # The 18 December mid-print file: the first unit on its slot 2.
        assert _feeding_slot_index(self._printer(1, -1)) == 1

    def test_neither_feeding_charges_no_reel(self) -> None:
        """Between colours, not the first unit's first reel."""
        assert _feeding_slot_index(self._printer(-1, -1)) is None


class TestSlotsAcrossUnits:
    @staticmethod
    def _printer(primary, secondary):
        return SimpleNamespace(
            primary_multi_color_box_spool_info_object=primary,
            secondary_multi_color_box_spool_info_object=secondary,
        )

    def test_one_unit_is_its_own_list(self) -> None:
        reels = [{"n": i} for i in range(4)]
        assert _all_ace_spools(self._printer(reels, None)) == reels

    def test_the_second_unit_starts_at_slot_five(self) -> None:
        first = [{"n": i} for i in range(4)]
        second = [{"m": i} for i in range(4)]
        assert _all_ace_spools(self._printer(first, second)) == first + second

    def test_a_short_first_list_does_not_renumber_the_second(self) -> None:
        second = [{"m": i} for i in range(4)]
        spools = _all_ace_spools(self._printer([{"n": 0}], second))
        assert spools[4] == {"m": 0}
        assert spools[1:4] == [None, None, None]

    def test_nothing_reported_is_nothing(self) -> None:
        assert _all_ace_spools(self._printer(None, None)) == []


class TestMeasuredFeedSettlesUnmatchedColours:
    def test_fed_shares_are_proportions(self) -> None:
        assert fed_shares({"1": 300.0, "6": 100.0}) == {1: 0.75, 6: 0.25}

    @pytest.mark.parametrize("junk", [None, {}, {"x": 5}, {"2": -1}, {"2": True}, "nope"])
    def test_fed_shares_ignore_junk(self, junk) -> None:
        assert fed_shares(junk) == {}

    def test_the_51_job_goes_to_the_reels_seen_feeding(self) -> None:
        """No paint matches a reel exactly, and paint 5 is no slot at all."""
        per_slot = attribute_job_to_slots(
            supplies_usage_mm=10000,
            paint_infos=PAINTS_51,
            slot_materials={index: "PLA" for index in SLOT_COLOURS_51},
            slot_colours=SLOT_COLOURS_51,
            fed_mm={"6": 3000.0, "5": 3000.0, "1": 4000.0},
        )

        assert set(per_slot) == {1, 5, 6}
        total = sum(per_slot.values())
        assert per_slot[1] / total == pytest.approx(0.4)
        assert per_slot[6] / total == pytest.approx(0.3)

    def test_without_a_feed_record_paint_index_stands_in_as_before(self) -> None:
        per_slot = attribute_job_to_slots(
            supplies_usage_mm=10000,
            paint_infos=PAINTS_51,
            slot_colours=SLOT_COLOURS_51,
        )
        assert set(per_slot) == {1, 3, 5}

    def test_one_slot_seen_is_not_a_split(self) -> None:
        """A short job seen once can't say how three materials divided."""
        per_slot = attribute_job_to_slots(
            supplies_usage_mm=10000,
            paint_infos=PAINTS_51,
            slot_colours=SLOT_COLOURS_51,
            fed_mm={"6": 500.0},
        )
        assert set(per_slot) == {1, 3, 5}

    def test_an_exact_colour_match_still_wins(self) -> None:
        paints = [
            {"filament_used": 10.0, "material_type": "PLA", "paint_color": [255, 115, 56], "paint_index": 0},
            {"filament_used": 30.0, "material_type": "PLA", "paint_color": [241, 240, 237], "paint_index": 1},
        ]
        per_slot = attribute_job_to_slots(
            supplies_usage_mm=10000,
            paint_infos=paints,
            slot_colours=SLOT_COLOURS_51,
            fed_mm={"2": 100.0, "3": 100.0},
        )
        assert set(per_slot) == {4, 0}


class TestStrayChargesFromBefore:
    """Grams the old paint_index fallback left on slots past four."""

    def _store(self, slots):
        return {"printers": {str(PRINTER_ID): {"slots": slots}}}

    def test_an_unseen_slot_past_four_is_dropped(self) -> None:
        store = self._store({"5": {ATTR_SPOOL_WEIGHT_G: 1000.0, ATTR_FILAMENT_USED_G: 12.4}})
        _drop_stray_slot_charges(store)
        assert store["printers"][str(PRINTER_ID)]["slots"] == {}

    @pytest.mark.parametrize(
        "slot",
        [
            {ATTR_SPOOL_SIGNATURE: "PLA|#fff|", ATTR_FILAMENT_USED_G: 3.0},
            {ATTR_SPOOL_WEIGHT_G: 750.0, ATTR_FILAMENT_USED_G: 0.0},
            {ATTR_SPOOL_PRICE_PER_KG: 22.0, ATTR_FILAMENT_USED_G: 0.0},
        ],
    )
    def test_a_slot_someone_used_is_kept(self, slot) -> None:
        store = self._store({"6": dict(slot)})
        _drop_stray_slot_charges(store)
        assert "6" in store["printers"][str(PRINTER_ID)]["slots"]

    def test_the_first_units_slots_are_never_touched(self) -> None:
        store = self._store({"3": {ATTR_SPOOL_WEIGHT_G: 1000.0, ATTR_FILAMENT_USED_G: 9.0}})
        _drop_stray_slot_charges(store)
        assert "3" in store["printers"][str(PRINTER_ID)]["slots"]

    @pytest.mark.parametrize(
        "store", [{}, {"printers": None}, {"printers": {"1": "x"}}, {"printers": {"1": {"slots": {"z": {}}}}}]
    )
    def test_odd_stores_are_left_alone(self, store) -> None:
        _drop_stray_slot_charges(store)


class TestTheSecondUnitsEntities:
    async def test_slots_five_to_eight_are_on_the_second_device(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        await setup_entry(hass, mock_entry)
        registry = er.async_get(hass)

        box_two = registry.async_get(_entity_id(hass, "secondary_ace_spools")).device_id
        box_one = registry.async_get(_entity_id(hass, "ace_spools")).device_id
        assert box_one != box_two

        for slot in range(5, 9):
            for suffix in ("", "_filament_remaining", "_filament_used", "_filament_remaining_percent"):
                entity_id = _entity_id(hass, f"ace_slot_{slot}{suffix}")
                assert entity_id is not None, f"ace_slot_{slot}{suffix}"
                assert registry.async_get(entity_id).device_id == box_two
            for suffix in ("_feed", "_reset_spool", "_spool_weight", "_spool_price"):
                entity_id = _entity_id(hass, f"ace_slot_{slot}{suffix}")
                assert entity_id is not None, f"ace_slot_{slot}{suffix}"
                assert registry.async_get(entity_id).device_id == box_two

        for slot in range(1, 5):
            assert registry.async_get(_entity_id(hass, f"ace_slot_{slot}")).device_id == box_one

    async def test_slot_five_reads_the_second_units_first_reel(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        await setup_entry(hass, mock_entry)

        five = hass.states.get(_entity_id(hass, "ace_slot_5"))
        one = hass.states.get(_entity_id(hass, "ace_slot_1"))
        assert five.state == "PLA High Speed"
        assert one.state == "PETG"
        assert five.attributes["slot"] == 5
        assert five.attributes["color"] == [255, 115, 56]

    async def test_one_unit_gets_none_of_them(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        await setup_entry(hass, mock_entry)

        assert _entity_id(hass, "ace_slot_4") is not None
        for slot in range(5, 9):
            assert _entity_id(hass, f"ace_slot_{slot}") is None
            assert _entity_id(hass, f"ace_slot_{slot}_feed") is None
        states = mock_entry.runtime_data.data["printers"][PRINTER_ID]["states"]
        assert states["ace_slot_5"] is None

    async def test_feeding_slot_six_feeds_the_second_units_slot_two(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        _, printer = mock_api_two_ace
        await setup_entry(hass, mock_entry)
        (feed,) = await _enable(hass, mock_entry, "ace_slot_6_feed")

        called = AsyncMock()
        with patch.object(type(printer), "multi_color_box_feed_filament", called):
            await hass.services.async_call("button", "press", {"entity_id": feed}, blocking=True)

        called.assert_awaited_once_with(slot_index=1, box_id=1)

    async def test_weight_and_reset_act_on_the_second_units_reel(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        await setup_entry(hass, mock_entry)
        weight, reset = await _enable(hass, mock_entry, "ace_slot_8_spool_weight", "ace_slot_8_reset_spool")
        coordinator = mock_entry.runtime_data

        await hass.services.async_call("number", "set_value", {"entity_id": weight, "value": 750}, blocking=True)
        assert coordinator.get_spool_weight(PRINTER_ID, 7) == 750.0
        assert coordinator.get_spool_weight(PRINTER_ID, 3) == 1000.0

        coordinator._filament_slot_state(PRINTER_ID, 7)[ATTR_FILAMENT_USED_G] = 40.0
        coordinator._filament_slot_state(PRINTER_ID, 3)[ATTR_FILAMENT_USED_G] = 40.0
        await hass.services.async_call("button", "press", {"entity_id": reset}, blocking=True)
        assert coordinator._filament_slot_state(PRINTER_ID, 7)[ATTR_FILAMENT_USED_G] == 0.0
        assert coordinator._filament_slot_state(PRINTER_ID, 3)[ATTR_FILAMENT_USED_G] == 40.0


class TestJobsFedFromTheSecondUnit:
    async def test_a_job_fed_from_slot_seven_comes_off_that_reel(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api_two_ace
        kind = type(printer)

        # Mid-print, as #51 reported it: the first unit at -1, the second
        # feeding from its third slot.
        with (
            patch.object(kind, "latest_project", PropertyMock(return_value=_project(4242))),
            patch.object(kind, "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(kind, "latest_project_supplies_usage", PropertyMock(return_value=100)),
            patch.object(kind, "primary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
            patch.object(kind, "secondary_multi_color_box_loaded_slot", PropertyMock(return_value=2)),
        ):
            await c._async_update_filament()

        with (
            patch.object(kind, "latest_project", PropertyMock(return_value=_project(4242))),
            patch.object(kind, "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(kind, "latest_project_supplies_usage", PropertyMock(return_value=10000)),
            patch.object(kind, "primary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
            patch.object(kind, "secondary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
        ):
            await c._async_update_filament()
            states = c._build_printer_dict(printer)["states"]

        assert c._filament_slot_state(PRINTER_ID, 6)[ATTR_FILAMENT_USED_G] > 25
        assert states["ace_slot_7_filament_used"] > 25
        assert states["ace_slot_7_filament_remaining"] < 1000
        # Not the first unit's third reel, which is where the index alone
        # would have put it.
        assert c._filament_slot_state(PRINTER_ID, 2)[ATTR_FILAMENT_USED_G] == 0.0

    async def test_a_multi_colour_job_across_both_units_follows_the_feed(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api_two_ace
        kind = type(printer)
        project = _project(4343, PAINTS_51)

        # (first unit, second unit, filament used so far): slot 5 feeds
        # 1000 mm, then slot 2 feeds 3000 mm.
        for primary, secondary, used in ((None, 0, 0), (None, 0, 1000), (1, None, 1000), (1, None, 4000)):
            with (
                patch.object(kind, "latest_project", PropertyMock(return_value=project)),
                patch.object(kind, "latest_project_print_in_progress", PropertyMock(return_value=True)),
                patch.object(kind, "latest_project_supplies_usage", PropertyMock(return_value=used)),
                patch.object(kind, "primary_multi_color_box_loaded_slot", PropertyMock(return_value=primary)),
                patch.object(kind, "secondary_multi_color_box_loaded_slot", PropertyMock(return_value=secondary)),
            ):
                await c._async_update_filament()

        with (
            patch.object(kind, "latest_project", PropertyMock(return_value=project)),
            patch.object(kind, "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(kind, "latest_project_supplies_usage", PropertyMock(return_value=4000)),
            patch.object(kind, "primary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
            patch.object(kind, "secondary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
        ):
            await c._async_update_filament()

        slot_two = c._filament_slot_state(PRINTER_ID, 1)[ATTR_FILAMENT_USED_G]
        slot_five = c._filament_slot_state(PRINTER_ID, 4)[ATTR_FILAMENT_USED_G]
        assert slot_five > 0 and slot_two > 0
        assert slot_two / slot_five == pytest.approx(3.0, rel=0.05)
        # Paint index 5 would have been slot 6: nothing went there.
        assert c._filament_slot_state(PRINTER_ID, 5)[ATTR_FILAMENT_USED_G] == 0.0

    async def test_the_second_units_reels_are_tracked_through_a_swap(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        """A part-used reel taken out of slot 5 keeps its grams for later."""
        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api_two_ace

        c._filament_slot_state(PRINTER_ID, 4)[ATTR_FILAMENT_USED_G] = 123.0
        original = printer.secondary_multi_color_box_spool_info_object
        swapped = [dict(original[0], color=[1, 2, 3], color_hex="#010203"), *original[1:]]

        with patch.object(type(printer), "secondary_multi_color_box_spool_info_object", PropertyMock(return_value=swapped)):
            await c._async_update_filament()
        assert c._filament_slot_state(PRINTER_ID, 4)[ATTR_FILAMENT_USED_G] == 0.0

        await c._async_update_filament()
        assert c._filament_slot_state(PRINTER_ID, 4)[ATTR_FILAMENT_USED_G] == 123.0

    async def test_the_forecast_reads_the_reel_feeding_from_the_second_unit(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api_two_ace
        kind = type(printer)

        c._filament_slot_state(PRINTER_ID, 6)[ATTR_FILAMENT_USED_G] = 990.0
        c._filament["jobs"] = {"Benchy": [50.0]}
        project = _project(4444)
        project.name = "Benchy"

        with (
            patch.object(kind, "latest_project", PropertyMock(return_value=project)),
            patch.object(kind, "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(kind, "primary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
            patch.object(kind, "secondary_multi_color_box_loaded_slot", PropertyMock(return_value=2)),
        ):
            states = c._build_printer_dict(printer)["states"]

        assert states["job_filament_insufficient"] is True
        assert states["job_filament_shortfall"] == pytest.approx(40.0)

    async def test_drying_the_second_unit_reads_its_remembered_reel(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        """The remembered feeding slot is numbered across both units."""
        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api_two_ace
        kind = type(printer)
        # Slot 7: the second unit's third reel. The first unit's third is
        # PLA, its first PETG.
        c._printer_filament_state(PRINTER_ID)["feeding_slot"] = 6

        with (
            patch.object(kind, "primary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
            patch.object(kind, "secondary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
        ):
            assert c.loaded_material(PRINTER_ID, box_id=1) == "PLA High Speed"
            # Slot 7 is not the first unit's: it falls back to its first reel.
            assert c.loaded_material(PRINTER_ID, box_id=0) == "PETG"


class TestAnUpgradedInstall:
    async def test_stray_grams_from_2_9_12_never_reach_slot_six(
        self, hass: HomeAssistant, hass_storage, mock_entry, mock_api_two_ace
    ) -> None:
        """The #51 printer's own history: paint 5 was charged to index 5."""
        from custom_components.anycubic_cloud.const import STORAGE_KEY, STORAGE_VERSION

        hass_storage[f"{STORAGE_KEY}.filament.{mock_entry.entry_id}"] = {
            "version": STORAGE_VERSION,
            "data": {
                "printers": {
                    str(PRINTER_ID): {
                        "slots": {
                            "1": {ATTR_SPOOL_WEIGHT_G: 1000.0, ATTR_FILAMENT_USED_G: 30.0},
                            "5": {ATTR_SPOOL_WEIGHT_G: 1000.0, ATTR_FILAMENT_USED_G: 35.0},
                        }
                    }
                }
            },
        }

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data

        assert c._filament_slot_state(PRINTER_ID, 5)[ATTR_FILAMENT_USED_G] == 0.0
        assert c._filament_slot_state(PRINTER_ID, 1)[ATTR_FILAMENT_USED_G] == 30.0
        states = mock_entry.runtime_data.data["printers"][PRINTER_ID]["states"]
        assert states["ace_slot_6_filament_remaining"] == 1000.0
