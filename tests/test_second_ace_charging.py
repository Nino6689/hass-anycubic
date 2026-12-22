"""A print fed from the second ACE unit that Home Assistant never saw feeding (#51).

The first test of 2.9.13-beta.1 on a Kobra 4 with two ACE 2 Pro: a job drew
white and green from the first unit and black from the second unit's slot 2
(slot 6). Slot 6 read 0 g afterwards, and the black was on the first unit's
reels with the rest.

Three things were wrong, and each has its part here:

- The cloud's record of a printer names its first unit only, so nothing
  refreshed the second one's loaded slot between MQTT reports.
- The slicer calls the plastic "PLA" and the ACE calls the reel "PLA High
  Speed", so no colour ever matched its slot.
- One colour matching no reel left every other colour unplaced too, even
  one that sat on exactly one reel.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

import pytest
from helpers import PRINTER_ID, setup_entry
from homeassistant.core import HomeAssistant

from custom_components.anycubic_cloud.const import ATTR_FILAMENT_USED_G
from custom_components.anycubic_cloud.filament import (
    _same_material,
    _shares_from_pins,
    attribute_job_to_slots,
    map_paints_to_slots,
    pin_paints_to_slots,
)

# The reels on the #51 printer when the job ran, as its two units report them.
REELS = {
    0: [241, 240, 237],
    1: [225, 6, 0],
    2: [62, 85, 171],
    3: [61, 178, 78],
    4: [255, 115, 56],
    5: [33, 39, 33],
    6: [253, 219, 39],
    7: [248, 129, 146],
}
MATERIALS = dict.fromkeys(REELS, "PLA High Speed")
# The job, from its cloud record: the file's white and green are not the
# reels' white and green, and its black is the second unit's black exactly.
PAINTS = [
    {"filament_used": 0.66, "material_type": "PLA", "paint_color": [255, 255, 255], "paint_index": 0},
    {"filament_used": 0, "material_type": "PLA", "paint_color": [0, 156, 189], "paint_index": 1},
    {"filament_used": 14.96, "material_type": "PLA", "paint_color": [33, 39, 33], "paint_index": 2},
    {"filament_used": 5.97, "material_type": "PLA", "paint_color": [0, 128, 0], "paint_index": 3},
]
USED_MM = 9075
BLACK_SHARE = 14.96 / (0.66 + 14.96 + 5.97)


def _charge(fed_mm=None, paints=PAINTS, reels=REELS, materials=MATERIALS):
    return attribute_job_to_slots(
        supplies_usage_mm=USED_MM,
        paint_infos=paints,
        slot_materials=materials,
        slot_colours=reels,
        fed_mm=fed_mm,
    )


def _share(per_slot: dict[int, float], slot: int) -> float:
    whole = attribute_job_to_slots(supplies_usage_mm=USED_MM, paint_infos=None, slot_materials=MATERIALS, loaded_slot=slot)[
        slot
    ]
    return per_slot.get(slot, 0.0) / whole


class TestTheSlicerNamesThePlasticTheAceNamesTheProduct:
    @pytest.mark.parametrize(
        ("job", "reel"),
        [
            ("PLA", "PLA High Speed"),
            ("PLA", "PLA Silk"),
            ("PLA", "PLA+"),
            ("PLA", "pla matte"),
            (";PLA", "PLA"),
            ("PETG", "PETG-CF"),
            ("PLA High Speed", "PLA"),
            ("PLA", None),
            (None, "PLA"),
        ],
    )
    def test_one_plastic_is_one_plastic(self, job, reel) -> None:
        assert _same_material(job, reel)

    @pytest.mark.parametrize(
        ("job", "reel"),
        [("PLA", "PETG"), ("PLA", "PLAX"), ("ABS", "ASA"), ("PA", "PLA"), ("TPU", "PLA High Speed")],
    )
    def test_another_plastic_is_still_another(self, job, reel) -> None:
        assert not _same_material(job, reel)

    def test_a_job_in_the_reels_own_colours_finds_its_slots(self) -> None:
        """Every colour exact: nothing but the product name stood in the way."""
        paints = [
            {"filament_used": 10.0, "material_type": "PLA", "paint_color": REELS[5], "paint_index": 0},
            {"filament_used": 30.0, "material_type": "PLA", "paint_color": REELS[2], "paint_index": 1},
        ]

        assert map_paints_to_slots(paints, REELS, MATERIALS) == {0: 5, 1: 2}


class TestAColourOnExactlyOneReel:
    def test_the_black_is_the_second_units(self) -> None:
        assert pin_paints_to_slots(PAINTS, REELS, MATERIALS) == {2: 5}

    def test_a_material_the_job_used_none_of_is_not_placed(self) -> None:
        paints = [dict(PAINTS[2], filament_used=0)]

        assert pin_paints_to_slots(paints, REELS, MATERIALS) == {}

    def test_two_reels_of_one_colour_settle_nothing(self) -> None:
        reels = dict(REELS)
        reels[1] = [33, 39, 33]

        assert pin_paints_to_slots(PAINTS, reels, MATERIALS) == {}

    def test_two_materials_on_one_reel_settle_neither(self) -> None:
        paints = [
            {"filament_used": 5.0, "material_type": "PLA", "paint_color": [33, 39, 33], "paint_index": 0},
            {"filament_used": 5.0, "material_type": "PLA", "paint_color": [33, 39, 33], "paint_index": 1},
            {"filament_used": 5.0, "material_type": "PLA", "paint_color": [225, 6, 0], "paint_index": 2},
        ]

        assert pin_paints_to_slots(paints, REELS, MATERIALS) == {2: 1}

    def test_the_same_colour_in_another_plastic_is_not_the_reel(self) -> None:
        materials = dict(MATERIALS)
        materials[5] = "PETG"

        assert pin_paints_to_slots(PAINTS, REELS, materials) == {}

    @pytest.mark.parametrize(
        ("paints", "reels"),
        [(None, REELS), ([], REELS), (PAINTS, None), (PAINTS, {}), (["x", {"paint_index": "0"}], REELS)],
    )
    def test_nothing_to_go_on_is_nothing(self, paints, reels) -> None:
        assert pin_paints_to_slots(paints, reels, MATERIALS) == {}


class TestSplittingAJobBetweenTheReelsItIsSureOf:
    """What is left once the certain colours have gone to their reels."""

    def test_every_colour_certain_leaves_nothing_over(self) -> None:
        shares = _shares_from_pins({0: 0.25, 4: 0.75}, {0: 2, 4: 5}, {1: 1.0}, {1, 2, 5})

        assert shares == {2: 0.25, 5: 0.75}

    def test_the_rest_follows_what_was_seen_on_the_other_slots(self) -> None:
        shares = _shares_from_pins({0: 0.2, 1: 0.5, 2: 0.3}, {0: 5}, {2: 300.0, 3: 100.0, 5: 999.0}, set())

        # 0.8 is left, seen three parts to one; the pinned slot's own
        # measurement is not counted twice.
        assert shares == pytest.approx({5: 0.2, 2: 0.6, 3: 0.2})

    def test_a_pinned_reel_also_seen_feeding_is_charged_once(self) -> None:
        shares = _shares_from_pins({0: 0.4, 1: 0.6}, {0: 3}, {3: 50.0}, {1})

        # Nothing else was seen, so the other colour falls back to its number.
        assert shares == pytest.approx({3: 0.4, 1: 0.6})

    def test_nothing_seen_falls_back_to_the_slicers_number_where_a_reel_is(self) -> None:
        shares = _shares_from_pins({0: 0.5, 1: 0.3, 6: 0.2}, {0: 4}, {}, {1, 4})

        # Paint 6 has no reel at slot 6: it is left uncharged, not invented.
        assert shares == pytest.approx({4: 0.5, 1: 0.3})

    def test_the_slicers_number_never_lands_on_a_reel_already_taken(self) -> None:
        shares = _shares_from_pins({0: 0.5, 1: 0.5}, {0: 1}, {}, {0, 1})

        assert shares == pytest.approx({1: 0.5})

    def test_a_pin_for_a_colour_with_no_share_charges_nothing(self) -> None:
        shares = _shares_from_pins({1: 1.0}, {7: 3}, {}, {1})

        assert shares == pytest.approx({1: 1.0})


class TestThe51JobIsChargedWhereItWasFed:
    def test_seen_feeding_from_the_first_unit_only_the_black_still_goes_to_slot_six(self) -> None:
        """What happened: the second unit's feed was never seen."""
        per_slot = _charge(fed_mm={"2": 300.0, "3": 2700.0})

        assert set(per_slot) == {2, 3, 5}
        assert _share(per_slot, 5) == pytest.approx(BLACK_SHARE, rel=0.001)
        # The white and the green, by what was seen of each.
        rest = 1 - BLACK_SHARE
        assert _share(per_slot, 2) == pytest.approx(rest * 0.1, rel=0.001)
        assert _share(per_slot, 3) == pytest.approx(rest * 0.9, rel=0.001)

    def test_every_gram_is_charged_once(self) -> None:
        per_slot = _charge(fed_mm={"2": 300.0, "3": 2700.0})

        assert sum(_share(per_slot, slot) for slot in per_slot) == pytest.approx(1.0)

    def test_seen_feeding_from_all_three_the_feed_is_the_split(self) -> None:
        """Measured beats estimated: purge and all."""
        per_slot = _charge(fed_mm={"2": 1000.0, "3": 3000.0, "5": 6000.0})

        assert set(per_slot) == {2, 3, 5}
        assert _share(per_slot, 5) == pytest.approx(0.6, rel=0.001)
        assert _share(per_slot, 3) == pytest.approx(0.3, rel=0.001)

    def test_seen_feeding_from_one_slot_the_black_still_goes_to_slot_six(self) -> None:
        per_slot = _charge(fed_mm={"3": 500.0})

        assert set(per_slot) == {3, 5}
        assert _share(per_slot, 5) == pytest.approx(BLACK_SHARE, rel=0.001)
        assert _share(per_slot, 3) == pytest.approx(1 - BLACK_SHARE, rel=0.001)

    def test_seen_feeding_from_slot_six_alone_the_rest_falls_to_the_slicers_order(self) -> None:
        """White is material 1 and green material 4: slots with reels, both free."""
        per_slot = _charge(fed_mm={"5": 500.0})

        assert set(per_slot) == {0, 3, 5}
        assert _share(per_slot, 5) == pytest.approx(BLACK_SHARE, rel=0.001)

    def test_never_seen_feeding_at_all_the_black_still_goes_to_slot_six(self) -> None:
        per_slot = _charge()

        assert set(per_slot) == {0, 3, 5}
        assert _share(per_slot, 5) == pytest.approx(BLACK_SHARE, rel=0.001)
        # Not slot 3, where the slicer's order alone put it.
        assert 2 not in per_slot

    def test_the_slicers_order_never_lands_on_a_slot_with_no_reel(self) -> None:
        reels = {slot: colour for slot, colour in REELS.items() if slot != 0}

        per_slot = _charge(reels=reels)

        assert set(per_slot) == {3, 5}

    def test_the_slicers_order_never_lands_on_a_reel_another_colour_is_on(self) -> None:
        """Black as the first material: slot 1 is not where it came from."""
        paints = [
            {"filament_used": 10.0, "material_type": "PLA", "paint_color": [9, 9, 9], "paint_index": 5},
            {"filament_used": 10.0, "material_type": "PLA", "paint_color": [33, 39, 33], "paint_index": 0},
        ]

        per_slot = _charge(paints=paints)

        assert set(per_slot) == {5}
        assert _share(per_slot, 5) == pytest.approx(0.5, rel=0.001)

    def test_with_no_colour_placed_the_feed_decides_as_before(self) -> None:
        paints = [dict(paint, paint_color=[1, 2, 3 + paint["paint_index"]]) for paint in PAINTS]

        per_slot = _charge(fed_mm={"2": 1000.0, "5": 3000.0}, paints=paints)

        assert set(per_slot) == {2, 5}
        assert _share(per_slot, 5) == pytest.approx(0.75, rel=0.001)


def _project(job_id, paint_infos=None):
    project = MagicMock()
    project.id = job_id
    project.slice_material_info_list = paint_infos
    return project


class TestTheWholeJobThroughTheCoordinator:
    async def test_a_colour_reaches_the_second_unit_though_only_the_first_was_seen(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api_two_ace
        kind = type(printer)
        # The test printer's second unit holds the #51 reels. Its yellow, slot
        # 7, is on no other reel; its black is also in the first unit here.
        paints = [
            {"filament_used": 5.0, "material_type": "PLA", "paint_color": [1, 2, 3], "paint_index": 0},
            {"filament_used": 15.0, "material_type": "PLA", "paint_color": [253, 219, 39], "paint_index": 2},
        ]
        project = _project(5151, paints)

        # Only the first unit is ever seen with a slot loaded.
        for primary, used in ((0, 0), (0, 1000), (0, 2000)):
            with (
                patch.object(kind, "latest_project", PropertyMock(return_value=project)),
                patch.object(kind, "latest_project_print_in_progress", PropertyMock(return_value=True)),
                patch.object(kind, "latest_project_supplies_usage", PropertyMock(return_value=used)),
                patch.object(kind, "primary_multi_color_box_loaded_slot", PropertyMock(return_value=primary)),
                patch.object(kind, "secondary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
            ):
                await c._async_update_filament()

        with (
            patch.object(kind, "latest_project", PropertyMock(return_value=project)),
            patch.object(kind, "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(kind, "latest_project_supplies_usage", PropertyMock(return_value=8000)),
            patch.object(kind, "primary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
            patch.object(kind, "secondary_multi_color_box_loaded_slot", PropertyMock(return_value=None)),
        ):
            await c._async_update_filament()

        slot_one = c._filament_slot_state(PRINTER_ID, 0)[ATTR_FILAMENT_USED_G]
        slot_seven = c._filament_slot_state(PRINTER_ID, 6)[ATTR_FILAMENT_USED_G]
        assert slot_seven > 0
        assert slot_seven / slot_one == pytest.approx(3.0, rel=0.05)
        # Material 3 by the slicer's order would have been slot 3.
        assert c._filament_slot_state(PRINTER_ID, 2)[ATTR_FILAMENT_USED_G] == 0.0


class TestEveryAceUnitIsReadEachRefresh:
    """The printer's own record names one unit; the printer list names them all."""

    async def _refresh(self, c) -> None:
        c._last_state_update = None
        await c.get_anycubic_updates()

    async def test_a_printer_with_two_units_is_read_from_the_printer_list(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        api, printer = mock_api_two_ace
        await setup_entry(hass, mock_entry)
        api.refresh_multi_color_boxes.reset_mock()

        await self._refresh(mock_entry.runtime_data)

        api.refresh_multi_color_boxes.assert_awaited_once()
        assert api.refresh_multi_color_boxes.await_args.args[0] == [printer]

    async def test_a_printer_with_one_unit_costs_no_extra_request(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        api, _ = mock_api
        api.refresh_multi_color_boxes = AsyncMock(return_value=0)
        await setup_entry(hass, mock_entry)

        await self._refresh(mock_entry.runtime_data)

        api.refresh_multi_color_boxes.assert_not_awaited()

    async def test_the_printer_list_failing_does_not_fail_the_refresh(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        api, _ = mock_api_two_ace
        await setup_entry(hass, mock_entry)
        api.refresh_multi_color_boxes = AsyncMock(side_effect=RuntimeError("no list today"))

        assert await mock_entry.runtime_data.get_anycubic_updates() in (True, False)
        await self._refresh(mock_entry.runtime_data)

        api.refresh_multi_color_boxes.assert_awaited()
        assert mock_entry.runtime_data._cloud_update_failed is False

    async def test_an_older_library_without_the_question_is_not_asked(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        """A MagicMock answers every attribute; only a real True counts."""
        api, printer = mock_api_two_ace
        await setup_entry(hass, mock_entry)
        api.refresh_multi_color_boxes.reset_mock()

        with patch.object(type(printer), "declares_several_ace_units", PropertyMock(return_value=MagicMock())):
            await self._refresh(mock_entry.runtime_data)

        api.refresh_multi_color_boxes.assert_not_awaited()


# A later #51 job from 2.9.13-beta.2, signed in through the browser so with no
# MQTT: five materials listed 8 to 12, none of them a reel's colour exactly,
# and too little seen while it ran to split it. Its grams went to slots 8-12.
PAINTS_PAST_THE_SLOTS = [
    {"filament_used": 7.3, "material_type": "PLA", "paint_color": [251, 250, 246], "paint_index": 8},
    {"filament_used": 6.74, "material_type": "PLA", "paint_color": [246, 131, 26], "paint_index": 9},
    {"filament_used": 6.78, "material_type": "PLA", "paint_color": [133, 205, 230], "paint_index": 10},
    {"filament_used": 15.44, "material_type": "PLA", "paint_color": [0, 159, 215], "paint_index": 11},
    {"filament_used": 1.71, "material_type": "PLA", "paint_color": [176, 232, 239], "paint_index": 12},
]


class TestTheSlicerNumberingIsOnlyASlotWhereThereIsAReel:
    def test_materials_numbered_past_the_slots_charge_no_slot(self) -> None:
        assert _charge(paints=PAINTS_PAST_THE_SLOTS) == {}

    def test_one_slot_seen_does_not_take_the_whole_job(self) -> None:
        """A multi-colour job seen drawing from one slot is not that slot's alone."""
        per_slot = attribute_job_to_slots(
            supplies_usage_mm=USED_MM,
            paint_infos=PAINTS_PAST_THE_SLOTS,
            slot_materials=MATERIALS,
            loaded_slot=4,
            slot_colours=REELS,
            fed_mm={"4": 120.0},
        )

        assert per_slot == {}

    def test_a_number_that_is_a_slot_with_a_reel_still_stands_in(self) -> None:
        """The old reading by position is kept where it lands on a reel."""
        paints = [
            {"filament_used": 3.0, "material_type": "PLA", "paint_color": [1, 2, 3], "paint_index": 1},
            {"filament_used": 1.0, "material_type": "PLA", "paint_color": [4, 5, 6], "paint_index": 9},
        ]

        per_slot = _charge(paints=paints)

        assert set(per_slot) == {1}
        assert _share(per_slot, 1) == pytest.approx(0.75)

    def test_an_empty_slot_takes_nothing(self) -> None:
        paints = [
            {"filament_used": 2.0, "material_type": "PLA", "paint_color": [1, 2, 3], "paint_index": 0},
            {"filament_used": 2.0, "material_type": "PLA", "paint_color": [4, 5, 6], "paint_index": 1},
        ]
        reels = {index: colour for index, colour in REELS.items() if index != 1}

        per_slot = _charge(paints=paints, reels=reels)

        assert set(per_slot) == {0}
        assert _share(per_slot, 0) == pytest.approx(0.5)
