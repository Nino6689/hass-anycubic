"""Tests for the filament-remaining estimate.

The numbers in TestAgainstRealJobs are taken from real prints on a Kobra S1 +
ACE Pro, so they pin the conversion against hardware rather than against my own
arithmetic.
"""

from __future__ import annotations

import pytest

from custom_components.anycubic_cloud.filament import (
    DEFAULT_DENSITY_G_CM3,
    DEFAULT_SPOOL_WEIGHT_G,
    attribute_job_to_slots,
    cost_of,
    density_for_material,
    history_estimate,
    is_abrasive,
    job_grams_required,
    map_paints_to_slots,
    mm_to_grams,
    normalise_job_name,
    remaining_grams,
    remaining_percent,
    runout_forecast,
    slot_shares,
    spool_signature,
)


def mm_for_grams(grams: float, material: str) -> float:
    """Inverse of mm_to_grams, so a test can state the weight it means."""
    return grams / mm_to_grams(1.0, material)


class TestDensity:
    @pytest.mark.parametrize(
        ("material", "expected"),
        [("PLA", 1.24), ("PETG", 1.27), ("petg", 1.27), ("  ABS ", 1.04)],
    )
    def test_known_materials(self, material, expected) -> None:
        assert density_for_material(material) == expected

    @pytest.mark.parametrize("unknown", [None, "", "UNOBTAINIUM"])
    def test_unknown_material_falls_back(self, unknown) -> None:
        """An unfamiliar filament should still give a usable figure."""
        assert density_for_material(unknown) == DEFAULT_DENSITY_G_CM3


class TestAgainstRealJobs:
    """Real prints: the printer's reported length vs the slicer's grams."""

    # (length in metres, grams the slicer reported, material)
    REAL_JOBS = [
        (20.51, 61.16, "PLA"),
        (31.69, 94.51, "PLA"),
        (47.68, 145.64, "PETG"),
        (27.86, 85.11, "PETG"),
        (1.86, 5.68, "PETG"),
    ]

    @pytest.mark.parametrize(("metres", "grams", "material"), REAL_JOBS)
    def test_conversion_matches_the_printer(self, metres, grams, material) -> None:
        computed = mm_to_grams(metres * 1000, material)

        assert computed == pytest.approx(grams, rel=0.005), (
            f"{material}: {metres} m should weigh ~{grams} g, got {computed:.2f} g"
        )

    def test_a_real_completed_job_end_to_end(self) -> None:
        """31.69 m sliced, 31783 mm actually extruded -- 0.3% purge overhead."""
        grams = attribute_job_to_slots(
            supplies_usage_mm=31783,
            paint_infos=[{"paint_index": 1, "filament_used": 94.51, "material_type": "PLA"}],
            slot_materials={1: "PLA"},
        )

        assert set(grams) == {1}
        # Slightly above the slice figure, because purge is included.
        assert grams[1] == pytest.approx(94.51, rel=0.02)
        assert grams[1] > 94.51

    def test_a_cancelled_job_charges_only_what_it_used(self) -> None:
        """Stopped at 13%: 2468 mm extruded against a 20.51 m estimate."""
        grams = attribute_job_to_slots(
            supplies_usage_mm=2468,
            paint_infos=[{"paint_index": 1, "filament_used": 61.16, "material_type": "PLA"}],
            slot_materials={1: "PLA"},
        )

        assert grams[1] == pytest.approx(61.16 * 0.12, rel=0.1), "a cancelled print must not be charged the full estimate"


class TestConversion:
    @pytest.mark.parametrize("nothing", [None, 0, -5])
    def test_no_length_is_no_weight(self, nothing) -> None:
        assert mm_to_grams(nothing, "PLA") == 0.0

    def test_denser_filament_weighs_more(self) -> None:
        assert mm_to_grams(1000, "PETG") > mm_to_grams(1000, "PLA")


class TestSlotShares:
    def test_single_colour_is_all_one_slot(self) -> None:
        shares = slot_shares([{"paint_index": 2, "filament_used": 50.0}])

        assert shares == {2: 1.0}

    def test_multi_colour_splits_proportionally(self) -> None:
        shares = slot_shares(
            [
                {"paint_index": 0, "filament_used": 75.0},
                {"paint_index": 1, "filament_used": 25.0},
            ]
        )

        assert shares == {0: 0.75, 1: 0.25}
        assert sum(shares.values()) == pytest.approx(1.0)

    def test_repeated_slots_are_combined(self) -> None:
        shares = slot_shares(
            [
                {"paint_index": 0, "filament_used": 30.0},
                {"paint_index": 0, "filament_used": 10.0},
                {"paint_index": 1, "filament_used": 60.0},
            ]
        )

        assert shares[0] == pytest.approx(0.4)

    @pytest.mark.parametrize(
        "junk",
        [None, [], [{}], [{"paint_index": "x", "filament_used": 5}], [{"paint_index": 0, "filament_used": 0}]],
    )
    def test_unusable_input_yields_nothing(self, junk) -> None:
        assert slot_shares(junk) == {}


class TestAttribution:
    def test_purge_waste_is_shared_across_slots(self) -> None:
        """Actual extrusion exceeds the slice figure; the excess is spread."""
        grams = attribute_job_to_slots(
            supplies_usage_mm=10000,
            paint_infos=[
                {"paint_index": 0, "filament_used": 50.0},
                {"paint_index": 1, "filament_used": 50.0},
            ],
            slot_materials={0: "PLA", 1: "PLA"},
        )

        assert grams[0] == pytest.approx(grams[1])
        assert sum(grams.values()) == pytest.approx(mm_to_grams(10000, "PLA"))

    def test_each_slot_uses_its_own_material_density(self) -> None:
        grams = attribute_job_to_slots(
            supplies_usage_mm=10000,
            paint_infos=[
                {"paint_index": 0, "filament_used": 50.0},
                {"paint_index": 1, "filament_used": 50.0},
            ],
            slot_materials={0: "PLA", 1: "PETG"},
        )

        assert grams[1] > grams[0], "PETG is denser, so the same length weighs more"

    def test_a_job_with_no_breakdown_charges_the_loaded_slot(self) -> None:
        """Prints sliced outside the cloud carry no per-slot information."""
        grams = attribute_job_to_slots(
            supplies_usage_mm=10000,
            paint_infos=None,
            slot_materials={3: "PLA"},
            loaded_slot=3,
        )

        assert set(grams) == {3}

    def test_nothing_is_charged_when_the_slot_is_unknown(self) -> None:
        """Guessing would quietly corrupt somebody's spool figure."""
        assert attribute_job_to_slots(10000, None, {}, loaded_slot=None) == {}
        assert attribute_job_to_slots(10000, None, {}, loaded_slot=-1) == {}

    @pytest.mark.parametrize("nothing", [None, 0])
    def test_a_job_that_used_nothing_is_ignored(self, nothing) -> None:
        assert attribute_job_to_slots(nothing, [{"paint_index": 0, "filament_used": 5}]) == {}


class TestSpoolSignature:
    def test_same_spool_gives_the_same_signature(self) -> None:
        slot = {"material_type": "PLA", "color_hex": "#212721", "sku": ""}

        assert spool_signature(slot) == spool_signature(dict(slot))

    @pytest.mark.parametrize(
        "change",
        [{"color_hex": "#FF0000"}, {"material_type": "PETG"}, {"sku": "AHPEBW-102"}],
    )
    def test_a_swapped_spool_is_detected(self, change) -> None:
        before = {"material_type": "PLA", "color_hex": "#212721", "sku": ""}
        after = {**before, **change}

        assert spool_signature(before) != spool_signature(after)

    @pytest.mark.parametrize("empty", [None, {}, {"material_type": "", "color_hex": "", "sku": ""}])
    def test_an_empty_slot_has_no_signature(self, empty) -> None:
        assert spool_signature(empty) is None


class TestRemaining:
    def test_typical_case(self) -> None:
        assert remaining_grams(1000, 250) == 750.0
        assert remaining_percent(1000, 250) == 75.0

    def test_never_reports_below_empty(self) -> None:
        """Over-running the estimate shouldn't show a negative spool."""
        assert remaining_grams(1000, 1200) == 0.0
        assert remaining_percent(1000, 1200) == 0.0

    def test_a_full_spool(self) -> None:
        assert remaining_grams(DEFAULT_SPOOL_WEIGHT_G, 0) == DEFAULT_SPOOL_WEIGHT_G
        assert remaining_percent(DEFAULT_SPOOL_WEIGHT_G, 0) == 100.0

    def test_an_unset_spool_weight_has_no_percentage(self) -> None:
        # A reel set to zero grams is empty, which is a fact rather than an
        # absence of one -- 0% says more than "unknown".
        assert remaining_percent(0, 100) == 0.0


class TestTrackingThroughTheCoordinator:
    """The estimate as a user experiences it: entities, persistence, resets."""

    async def test_slots_start_at_a_full_spool(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        states = mock_entry.runtime_data.data["printers"][PRINTER_ID]["states"]

        assert states["ace_slot_1_filament_remaining"] == DEFAULT_SPOOL_WEIGHT_G
        assert states["ace_slot_1_filament_remaining_percent"] == 100.0

    async def test_a_finished_job_is_charged_to_the_spool(self, hass, mock_entry, mock_api) -> None:
        """31783 mm of PLA is about 94 g off the reel."""
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        project = MagicMock()
        project.id = 555
        project.slice_material_info_list = [{"paint_index": 0, "filament_used": 94.51, "material_type": "PETG"}]

        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=31783)),
        ):
            await coordinator._async_update_filament()

        used = coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"]

        assert used == pytest.approx(96.9, rel=0.05), f"expected ~97 g of PETG, got {used}"

    async def test_the_same_job_is_not_counted_twice(self, hass, mock_entry, mock_api) -> None:
        """Polling repeatedly must not keep draining the spool."""
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        project = MagicMock()
        project.id = 777
        project.slice_material_info_list = [{"paint_index": 0, "filament_used": 50.0}]

        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=10000)),
        ):
            await coordinator._async_update_filament()
            first = coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"]
            await coordinator._async_update_filament()
            await coordinator._async_update_filament()
            second = coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"]

        assert first == second > 0

    async def test_a_job_still_running_is_not_charged(self, hass, mock_entry, mock_api) -> None:
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        project = MagicMock()
        project.id = 888
        project.slice_material_info_list = [{"paint_index": 0, "filament_used": 50.0}]

        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=10000)),
        ):
            await coordinator._async_update_filament()

        assert coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] == 0.0

    async def test_a_swapped_spool_resets_the_count(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        state = coordinator._filament_slot_state(PRINTER_ID, 0)
        state["filament_used_g"] = 400.0

        # Pretend a different reel went into slot 1.
        state["spool_signature"] = "PLA|#000000|"
        coordinator._check_spool_changes(printer)

        assert state["filament_used_g"] == 0.0

    async def test_an_unchanged_spool_keeps_its_count(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        coordinator._check_spool_changes(printer)  # records signatures
        coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 250.0
        coordinator._check_spool_changes(printer)  # same spools

        assert coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] == 250.0

    async def test_setting_a_spool_weight_changes_what_is_left(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 100.0

        await coordinator.async_set_spool_weight(PRINTER_ID, 0, 750)

        assert coordinator.get_spool_weight(PRINTER_ID, 0) == 750
        states = coordinator.data["printers"][PRINTER_ID]["states"]
        assert states["ace_slot_1_filament_remaining"] == 650.0

    async def test_resetting_a_spool_refills_it(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 300.0

        await coordinator.async_reset_spool(PRINTER_ID, 0)

        states = coordinator.data["printers"][PRINTER_ID]["states"]
        assert states["ace_slot_1_filament_remaining"] == DEFAULT_SPOOL_WEIGHT_G

    async def test_the_estimate_survives_a_restart(self, hass, mock_entry, mock_api) -> None:
        """Consumption is persisted, not held only in memory."""
        from helpers import PRINTER_ID, setup_entry

        from custom_components.anycubic_cloud.helpers import async_filament_store

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 123.0
        await coordinator._async_save_filament()

        stored = await async_filament_store(hass, mock_entry.entry_id).async_load()

        assert stored["printers"][str(PRINTER_ID)]["slots"]["0"]["filament_used_g"] == 123.0

    async def test_a_broken_job_record_never_breaks_the_refresh(self, hass, mock_entry, mock_api) -> None:
        """An estimate is not worth losing printer status over."""
        from unittest.mock import PropertyMock, patch

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        with patch.object(
            type(printer),
            "latest_project",
            PropertyMock(side_effect=Exception("malformed project")),
        ):
            await coordinator._async_update_filament()  # must not raise


class TestRemeberingReels:
    """Taking a part-used reel out and putting it back should not lose count.

    A reel is identified by colour, material and SKU -- Anycubic's own tagged
    filament carries a SKU, and third-party reels are still distinguishable by
    colour and material.
    """

    def _slot(self, material="PLA", colour="#212721", sku=""):
        return {"material_type": material, "color_hex": colour, "sku": sku}

    def _printer_with(self, mock_api, slots):
        from unittest.mock import PropertyMock, patch

        _, printer = mock_api
        return patch.object(
            type(printer),
            "primary_multi_color_box_spool_info_object",
            PropertyMock(return_value=slots),
        )

    async def test_a_reinserted_reel_keeps_its_history(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        original = self._slot(sku="AHPEBW-102")
        replacement = self._slot(material="PETG", colour="#FFFFFF", sku="OTHER-1")

        with self._printer_with(mock_api, [original]):
            c._check_spool_changes(mock_api[1])
            c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 400.0
            c._check_spool_changes(mock_api[1])  # bank it

        with self._printer_with(mock_api, [replacement]):
            c._check_spool_changes(mock_api[1])
            assert c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] == 0.0

        with self._printer_with(mock_api, [original]):
            c._check_spool_changes(mock_api[1])

        assert c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] == 400.0, (
            "putting the original reel back should restore what it had used"
        )

    async def test_a_reel_moved_to_another_slot_takes_its_history(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        reel = self._slot(sku="AHPEBW-102")
        other = self._slot(material="PETG", colour="#AFAFAF")

        with self._printer_with(mock_api, [reel, other]):
            c._check_spool_changes(mock_api[1])
            c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 250.0
            c._check_spool_changes(mock_api[1])

        # Same reel, now in slot 2.
        with self._printer_with(mock_api, [other, reel]):
            c._check_spool_changes(mock_api[1])

        assert c._filament_slot_state(PRINTER_ID, 1)["filament_used_g"] == 250.0

    async def test_a_reels_own_weight_travels_with_it(self, hass, mock_entry, mock_api) -> None:
        """A 750 g reel should stay a 750 g reel when it comes back."""
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        reel = self._slot(sku="SMALL-750")
        other = self._slot(material="PETG", colour="#AFAFAF")

        with self._printer_with(mock_api, [reel]):
            c._check_spool_changes(mock_api[1])
            await c.async_set_spool_weight(PRINTER_ID, 0, 750)

        with self._printer_with(mock_api, [other]):
            c._check_spool_changes(mock_api[1])

        with self._printer_with(mock_api, [reel]):
            c._check_spool_changes(mock_api[1])

        assert c.get_spool_weight(PRINTER_ID, 0) == 750

    async def test_a_genuinely_new_reel_starts_full(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data

        with self._printer_with(mock_api, [self._slot()]):
            c._check_spool_changes(mock_api[1])
            c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 300.0
            c._check_spool_changes(mock_api[1])

        with self._printer_with(mock_api, [self._slot(colour="#FF0000")]):
            c._check_spool_changes(mock_api[1])

        assert c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] == 0.0

    async def test_reset_forgets_the_reel_too(self, hass, mock_entry, mock_api) -> None:
        """Otherwise reinserting it would drag the old figure back in."""
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        reel = self._slot(sku="AHPEBW-102")
        other = self._slot(material="PETG", colour="#AFAFAF")

        with self._printer_with(mock_api, [reel]):
            c._check_spool_changes(mock_api[1])
            c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 500.0
            c._check_spool_changes(mock_api[1])
            await c.async_reset_spool(PRINTER_ID, 0)

        with self._printer_with(mock_api, [other]):
            c._check_spool_changes(mock_api[1])
        with self._printer_with(mock_api, [reel]):
            c._check_spool_changes(mock_api[1])

        assert c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] == 0.0

    async def test_two_reels_swapping_slots_both_keep_their_history(self, hass, mock_entry, mock_api) -> None:
        """Order of slots must not decide whose history survives."""
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        a = self._slot(material="PLA", colour="#AAAAAA")
        b = self._slot(material="PETG", colour="#BBBBBB")

        with self._printer_with(mock_api, [a, b]):
            c._check_spool_changes(mock_api[1])
            c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 100.0
            c._filament_slot_state(PRINTER_ID, 1)["filament_used_g"] = 700.0

        # The two reels change places.
        with self._printer_with(mock_api, [b, a]):
            c._check_spool_changes(mock_api[1])

        assert c._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] == 700.0
        assert c._filament_slot_state(PRINTER_ID, 1)["filament_used_g"] == 100.0


class TestPrintsStartedAtThePrinter:
    """Jobs started at the printer's own screen carry no per-slot breakdown,
    and loaded_slot reverts to -1 the moment the job ends. Without capturing it
    mid-print, those jobs are unattributable and silently charge nothing —
    which is most real printing.
    """

    def _project(self, job_id, paint_infos=None):
        from unittest.mock import MagicMock

        project = MagicMock()
        project.id = job_id
        project.slice_material_info_list = paint_infos
        return project

    async def test_a_screen_started_job_is_charged_via_the_feeding_slot(self, hass, mock_entry, mock_api) -> None:
        from unittest.mock import PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api

        # Mid-print: slot 3 is feeding, and there is no breakdown to rely on.
        with (
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=2)),
        ):
            await c._async_update_filament()

        # Job finished: loaded_slot has already reverted to -1.
        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=self._project(999))),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=10000)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=-1)),
        ):
            await c._async_update_filament()

        used = c._filament_slot_state(PRINTER_ID, 2)["filament_used_g"]
        assert used > 0, "a screen-started job must still come off the spool"

    async def test_the_remembered_slot_does_not_leak_into_the_next_job(self, hass, mock_entry, mock_api) -> None:
        """Otherwise every later job would be charged to that same spool."""
        from unittest.mock import PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api

        with (
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=2)),
        ):
            await c._async_update_filament()

        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=self._project(1001))),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=10000)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=-1)),
        ):
            await c._async_update_filament()
            first = c._filament_slot_state(PRINTER_ID, 2)["filament_used_g"]

            # A second, unrelated job with nothing to attribute it to.
            with patch.object(type(printer), "latest_project", PropertyMock(return_value=self._project(1002))):
                await c._async_update_filament()

        assert c._filament_slot_state(PRINTER_ID, 2)["filament_used_g"] == first

    async def test_an_in_progress_job_is_not_charged_early(self, hass, mock_entry, mock_api) -> None:
        from unittest.mock import PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api

        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=self._project(2000))),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=10000)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=2)),
        ):
            await c._async_update_filament()

        assert c._filament_slot_state(PRINTER_ID, 2)["filament_used_g"] == 0.0


class TestSingleMaterialAttribution:
    """`paint_index` numbers materials within a job, not ACE slots.

    Caught by watching a real print rather than by reading the code: a
    single-material job fed from slot 3 reported `paint_index: 0`, and the
    whole 51 g was charged to slot 1. Every single-material print was affected,
    for every user, whenever the feeding slot wasn't the first one.
    """

    # Captured verbatim from job 110832999 on a Kobra S1.
    JOB = [{"filament_used": 49.76, "material_type": "PLA", "paint_index": 0}]
    USAGE_MM = 16727

    def test_it_charges_the_slot_that_actually_fed_the_print(self):
        per_slot = attribute_job_to_slots(
            supplies_usage_mm=self.USAGE_MM,
            paint_infos=self.JOB,
            slot_materials={2: "PLA+"},
            loaded_slot=2,
        )

        assert list(per_slot) == [2]

    def test_it_no_longer_charges_slot_zero(self):
        """The exact regression: paint_index 0 read as ACE slot 1."""
        per_slot = attribute_job_to_slots(self.USAGE_MM, self.JOB, {2: "PLA+"}, loaded_slot=2)

        assert 0 not in per_slot

    def test_the_amount_matches_what_the_printer_reported(self):
        """16727 mm of PLA is ~50 g, and the slicer independently said 49.76."""
        per_slot = attribute_job_to_slots(self.USAGE_MM, self.JOB, {2: "PLA+"}, loaded_slot=2)

        assert per_slot[2] == pytest.approx(49.76, abs=1.5)

    def test_without_a_known_slot_it_still_falls_back_to_paint_index(self):
        """A guess beats losing the usage entirely."""
        per_slot = attribute_job_to_slots(self.USAGE_MM, self.JOB, {}, loaded_slot=None)

        assert list(per_slot) == [0]

    def test_multi_material_still_apportions_by_paint_index(self):
        """With several materials the proportions are the useful part."""
        infos = [
            {"filament_used": 30.0, "paint_index": 0},
            {"filament_used": 10.0, "paint_index": 2},
        ]

        per_slot = attribute_job_to_slots(10000, infos, {}, loaded_slot=1)

        assert set(per_slot) == {0, 2}
        assert per_slot[0] == pytest.approx(per_slot[2] * 3, rel=0.01)


class TestAttributionEdges:
    """The paths that only fire on odd data, kept covered so they stay correct."""

    def test_a_malformed_paint_entry_is_skipped(self):
        """A list with junk in it must not take the whole job down."""
        infos = ["not a dict", {"paint_index": 1, "filament_used": 10.0}]

        assert slot_shares(infos) == {1: 1.0}

    @pytest.mark.parametrize(
        "entry",
        [
            {"paint_index": "one", "filament_used": 10.0},
            {"paint_index": 1, "filament_used": "ten"},
            {"filament_used": 10.0},
            {"paint_index": 1},
        ],
    )
    def test_entries_missing_usable_numbers_are_skipped(self, entry):
        assert slot_shares([entry]) == {}

    def test_no_breakdown_and_no_loaded_slot_attributes_nothing(self):
        """Better to record nothing than to charge an arbitrary spool."""
        assert attribute_job_to_slots(16727, None, {}, loaded_slot=None) == {}

    def test_no_breakdown_but_a_known_slot_charges_that_slot(self):
        per_slot = attribute_job_to_slots(16727, None, {2: "PLA"}, loaded_slot=2)

        assert list(per_slot) == [2]


class TestPercentageIsAgainstAFullReel:
    """A part-used reel should not read as nearly full.

    Reported from real use: a spool entered at 334 g, down to 283 g, showed
    85%. Sitting beside a genuinely full slot at 100%, that invites exactly
    the wrong decision about which reel to start a long print on. It is 28%
    of a reel, and that is what it should say.
    """

    def test_a_part_used_reel_reads_against_a_full_one(self):
        assert remaining_percent(334, 51.4) == pytest.approx(28.3, abs=0.1)

    def test_a_part_used_reel_untouched_is_not_one_hundred(self):
        """Loading a 334 g reel does not make it a full spool."""
        assert remaining_percent(334, 0) == pytest.approx(33.4, abs=0.1)

    def test_a_full_kilo_still_reads_one_hundred(self):
        assert remaining_percent(1000, 0) == 100.0

    def test_a_larger_reel_is_measured_against_its_own_size(self):
        """A 5 kg spool is full at 5 kg, not 500%."""
        assert remaining_percent(5000, 0) == 100.0
        assert remaining_percent(5000, 1000) == 80.0

    def test_grams_are_unaffected(self):
        """Only the percentage changes meaning; the weight is still the weight."""
        assert remaining_grams(334, 51.4) == pytest.approx(282.6, abs=0.1)

    def test_it_never_exceeds_one_hundred(self):
        assert remaining_percent(1000, -50) == 100.0


class TestEmptySlotsReadAsEmpty:
    """The ACE keeps reporting the last reel it saw in a slot.

    Reported on #3: slots show "latest registered material" rather than what
    is actually loaded. Confirmed on a Kobra S1 holding a single reel in
    slot 3 -- the other three still showed PETG, PLA+ and PETG, with SKUs,
    while physically empty.

    `edit_status` is the only field that distinguishes them: 0 read from a
    tag, 1 entered by hand, 2 empty.
    """

    def test_the_constant_matches_what_the_printer_sends(self):
        from anycubic_cloud_api.data_models.printer_properties import (
            SPOOL_EDIT_STATUS_EMPTY,
        )

        assert SPOOL_EDIT_STATUS_EMPTY == 2

    def test_spool_present_is_false_only_when_empty(self):
        from anycubic_cloud_api.data_models.printer_properties import AnycubicSpoolInfo

        def spool(edit_status):
            return AnycubicSpoolInfo.from_json(
                {
                    "index": 0,
                    "sku": "X",
                    "type": "PLA",
                    "color": [1, 2, 3],
                    "status": 4,
                    "edit_status": edit_status,
                }
            )

        assert spool(0).spool_present is True, "read from a tag"
        assert spool(1).spool_present is True, "entered by hand"
        assert spool(2).spool_present is False, "empty"


class TestRunOutForecast:
    """Will the loaded reel see this print out?

    The whole point is answering early. A warning at 90% progress is a
    postmortem; at 10% it is still a decision. But an early answer is only
    worth having if it is right -- see the fixed-cost test below.
    """

    def test_no_baseline_means_no_answer_yet(self) -> None:
        assert job_grams_required(500, 20, "PLA", None) is None

    def test_waits_for_enough_progress_after_the_baseline(self) -> None:
        """Too short a window and layer-to-layer variation swamps the rate."""
        assert job_grams_required(3000, 7, "PLA", (2000, 5)) is None

    def test_projects_from_the_rate_between_two_points(self) -> None:
        """Uniform use: 1 g per %, baseline at 10%, so 100 g in total."""
        mm_per_pct = mm_for_grams(1.0, "PLA")
        baseline = (mm_per_pct * 10, 10.0)

        grams = job_grams_required(mm_per_pct * 40, 40, "PLA", baseline)

        assert grams == pytest.approx(100, rel=0.01)

    def test_the_startup_purge_does_not_inflate_the_estimate(self) -> None:
        """The bug this whole approach exists to avoid.

        Real Kobra S1 job: 3.9 g of purge and priming, then 0.48 g per
        percent. Dividing total-used by progress reported 125 g at 5% for a
        print that actually took about 52 g. Measuring the rate between two
        observations cancels that fixed cost exactly.
        """
        purge_g, rate_g = 3.9, 0.48

        def used_mm_at(pct: float) -> float:
            return mm_for_grams(purge_g + rate_g * pct, "PLA")

        naive = mm_to_grams(used_mm_at(5), "PLA") / 0.05
        assert naive > 120, "the naive ratio really is this wrong early on"

        grams = job_grams_required(used_mm_at(20), 20, "PLA", (used_mm_at(5), 5.0))

        assert grams == pytest.approx(purge_g + rate_g * 100, rel=0.02)
        assert grams == pytest.approx(52, abs=2)

    def test_a_job_using_nothing_since_the_baseline_gives_no_answer(self) -> None:
        assert job_grams_required(2000, 40, "PLA", (2000, 10)) is None

    @pytest.mark.parametrize(
        ("used", "progress"),
        [(0, 50), (None, 50), (500, None), (500, 0), (500, 140)],
    )
    def test_nonsense_inputs_give_no_answer(self, used, progress) -> None:
        assert job_grams_required(used, progress, "PLA", (100, 5)) is None

    def test_a_job_that_fits_reports_no_shortfall(self) -> None:
        forecast = runout_forecast(120.0, 300.0)

        assert forecast is not None
        assert forecast["shortfall_g"] == 0.0
        assert forecast["runs_out_at_pct"] == 100.0

    def test_a_job_that_does_not_fit_says_where_it_stops(self) -> None:
        """250 g needed against 100 g left: dry at 40% through."""
        forecast = runout_forecast(250.0, 100.0)

        assert forecast is not None
        assert forecast["shortfall_g"] == 150.0
        assert forecast["runs_out_at_pct"] == 40.0

    def test_an_empty_spool_runs_out_immediately(self) -> None:
        forecast = runout_forecast(50.0, 0.0)

        assert forecast is not None
        assert forecast["runs_out_at_pct"] == 0.0

    @pytest.mark.parametrize(
        ("required", "remaining"),
        [(None, 100.0), (100.0, None), (0.0, 100.0)],
    )
    def test_missing_inputs_give_no_verdict(self, required, remaining) -> None:
        assert runout_forecast(required, remaining) is None

    def test_the_real_print_this_was_measured_on(self) -> None:
        """Two observations from one Kobra S1 job, 531 layers.

        5% -> 2099 mm, 46% -> 8694 mm. It finished around 52 g; the naive
        ratio said 125 g at the first point.
        """
        grams = job_grams_required(8694, 46, "PLA+", (2099, 5))

        assert grams == pytest.approx(52, abs=3)


class TestAbrasiveMaterials:
    """Nozzle wear is about what went through, not how long it ran."""

    @pytest.mark.parametrize(
        "material",
        ["PAHT-CF", "PLA-CF", "PETG-GF", "Glow PLA", "PLA Glitter", "WOOD PLA", "pa6-gf"],
    )
    def test_abrasive_filaments_are_flagged(self, material) -> None:
        assert is_abrasive(material) is True

    @pytest.mark.parametrize("material", ["PLA", "PLA+", "PETG", "ABS", "TPU", "ASA"])
    def test_ordinary_filaments_are_not(self, material) -> None:
        assert is_abrasive(material) is False

    @pytest.mark.parametrize("material", [None, "", "   "])
    def test_an_unknown_material_is_not_assumed_abrasive(self, material) -> None:
        assert is_abrasive(material) is False


class TestCost:
    def test_prices_a_job_from_the_reel_price(self) -> None:
        """94 g off a £22/kg reel is about £2.07."""
        assert cost_of(94.0, 22.0) == 2.07

    @pytest.mark.parametrize(
        ("grams", "price"),
        [(None, 22.0), (94.0, None), (94.0, 0.0), (0.0, 22.0), (-5.0, 22.0)],
    )
    def test_without_a_price_there_is_no_cost(self, grams, price) -> None:
        """Unpriced must read unknown, not free."""
        assert cost_of(grams, price) is None


class TestCostAndWearThroughTheCoordinator:
    """Cost, nozzle wear and inventory all ride on the per-job attribution.

    They share the grams the spool estimate already works out, so the test
    that matters is that a finished job moves all of them consistently.
    """

    async def _finish_job(self, hass, mock_entry, mock_api, *, material, usage_mm, job_id):
        from unittest.mock import MagicMock, PropertyMock, patch

        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        project = MagicMock()
        project.id = job_id
        project.slice_material_info_list = [{"paint_index": 0, "filament_used": 50.0}]

        spools = [{"material_type": material, "color_hex": "#FF0000", "sku": "TEST-1"}]

        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=usage_mm)),
            patch.object(
                type(printer),
                "primary_multi_color_box_spool_info_object",
                PropertyMock(return_value=spools),
            ),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=0)),
        ):
            await coordinator._async_update_filament()

        return coordinator

    async def test_a_priced_reel_gives_the_job_a_cost(self, hass, mock_entry, mock_api) -> None:
        """Price is set on the reel that is loaded, then a job runs on it."""
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)

        # First job establishes which reel is in the slot; the price is then
        # set against it, exactly as a user would.
        coordinator = await self._finish_job(hass, mock_entry, mock_api, material="PLA", usage_mm=1, job_id=900)
        await coordinator.async_set_spool_price(PRINTER_ID, 0, 22.0)

        await self._finish_job(hass, mock_entry, mock_api, material="PLA", usage_mm=31783, job_id=901)

        totals = coordinator._printer_filament_state(PRINTER_ID)["totals"]

        # ~94 g of PLA at £22/kg
        assert totals["last_job_cost"] == pytest.approx(2.08, abs=0.1)
        assert totals["cost_total"] == pytest.approx(2.08, abs=0.1)

    async def test_an_unpriced_reel_reports_unknown_not_free(self, hass, mock_entry, mock_api) -> None:
        """Silently charging £0.00 would quietly corrupt a lifetime total."""
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)

        coordinator = await self._finish_job(hass, mock_entry, mock_api, material="PLA", usage_mm=31783, job_id=902)
        totals = coordinator._printer_filament_state(PRINTER_ID)["totals"]

        assert totals["last_job_cost"] is None
        assert totals.get("cost_total", 0.0) == 0.0

    async def test_abrasive_filament_counts_towards_nozzle_wear(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)

        coordinator = await self._finish_job(hass, mock_entry, mock_api, material="PAHT-CF", usage_mm=31783, job_id=903)
        nozzle = coordinator._printer_filament_state(PRINTER_ID)["nozzle"]

        assert nozzle["nozzle_abrasive_g"] > 0
        assert nozzle["nozzle_total_g"] == pytest.approx(nozzle["nozzle_abrasive_g"])

    async def test_plain_filament_does_not_count_as_wear(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)

        coordinator = await self._finish_job(hass, mock_entry, mock_api, material="PLA", usage_mm=31783, job_id=904)
        nozzle = coordinator._printer_filament_state(PRINTER_ID)["nozzle"]

        assert nozzle["nozzle_abrasive_g"] == 0.0
        assert nozzle["nozzle_total_g"] > 0

    async def test_a_new_nozzle_starts_the_count_again(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = await self._finish_job(hass, mock_entry, mock_api, material="PLA-CF", usage_mm=31783, job_id=905)

        await coordinator.async_reset_nozzle(PRINTER_ID)
        nozzle = coordinator._printer_filament_state(PRINTER_ID)["nozzle"]

        assert nozzle["nozzle_abrasive_g"] == 0.0
        assert nozzle["nozzle_total_g"] == 0.0

    async def test_material_totals_accumulate_separately(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)

        await self._finish_job(hass, mock_entry, mock_api, material="PLA", usage_mm=10000, job_id=906)
        coordinator = await self._finish_job(hass, mock_entry, mock_api, material="PETG", usage_mm=10000, job_id=907)

        by_material = coordinator._printer_filament_state(PRINTER_ID)["totals"]["material_totals"]

        assert set(by_material) == {"PLA", "PETG"}
        assert all(grams > 0 for grams in by_material.values())

    async def test_inventory_lists_reels_not_in_the_machine(self, hass, mock_entry, mock_api) -> None:
        """The spool history has always been kept; this is what shows it."""
        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._filament.setdefault("spools", {})["PETG|#0000FF|SKU-9"] = {
            "filament_used_g": 250.0,
            "spool_weight_g": 1000.0,
        }

        inventory = coordinator.spool_inventory()
        entry = next(s for s in inventory if s["sku"] == "SKU-9")

        assert entry["material"] == "PETG"
        assert entry["color_hex"] == "#0000FF"
        assert entry["remaining_g"] == 750.0

    async def test_a_reel_keeps_its_price_when_it_moves_slot(self, hass, mock_entry, mock_api) -> None:
        """Price belongs to the reel, like its weight already does."""
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data

        state = coordinator._filament_slot_state(PRINTER_ID, 0)
        state["spool_signature"] = "PLA|#FF0000|SKU-1"
        await coordinator.async_set_spool_price(PRINTER_ID, 0, 19.5)

        assert coordinator._filament["spools"]["PLA|#FF0000|SKU-1"]["spool_price_per_kg"] == 19.5


class TestForecastEntitiesDuringAPrint:
    """The forecast as it actually surfaces: entities, mid-print.

    Every case runs two updates, because that is how it genuinely works -- the
    first anchors a baseline, the second measures a rate against it. One
    observation can never produce a forecast, by design.
    """

    async def _observe(self, hass, mock_entry, mock_api, points, *, coordinator=None):
        """Feed a sequence of (used_mm, progress) and return the last states."""
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        if coordinator is None:
            await setup_entry(hass, mock_entry)
            coordinator = mock_entry.runtime_data

        _, printer = mock_api

        project = MagicMock()
        project.id = 1001
        project.slice_material_info_list = [{"paint_index": 0, "filament_used": 50.0}]
        spools = [{"material_type": "PLA", "color_hex": "#E10600", "sku": "RUN-1"}]

        states: dict = {}

        for used_mm, progress in points:
            with (
                patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
                patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
                patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=used_mm)),
                patch.object(
                    type(printer),
                    "latest_project_progress_percentage",
                    PropertyMock(return_value=progress),
                ),
                patch.object(
                    type(printer),
                    "primary_multi_color_box_spool_info_object",
                    PropertyMock(return_value=spools),
                ),
                patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=0)),
            ):
                # Built directly rather than through _async_update_data, which
                # re-fetches the printer and would discard these patches.
                data = coordinator._build_coordinator_data()

            states = data["printers"][PRINTER_ID]["states"]

        return coordinator, states

    async def test_one_observation_is_never_enough(self, hass, mock_entry, mock_api) -> None:
        """A single point can only give the purge-inflated ratio -- so don't."""
        _, states = await self._observe(hass, mock_entry, mock_api, [(2099, 5)])

        assert states["job_filament_required"] is None
        assert states["job_filament_insufficient"] is None

    async def test_a_comfortable_job_reports_no_problem(self, hass, mock_entry, mock_api) -> None:
        """The real print: ~52 g against a full 1 kg reel."""
        _, states = await self._observe(hass, mock_entry, mock_api, [(2099, 5), (8694, 46)])

        assert states["job_filament_required"] == pytest.approx(52, abs=5)
        assert states["job_filament_shortfall"] == 0.0
        assert states["job_filament_insufficient"] is False
        assert states["job_filament_runs_out_at"] == 100.0

    async def test_a_job_too_big_for_the_reel_raises_the_flag(self, hass, mock_entry, mock_api) -> None:
        """The case worth having, told while a spool swap is still possible."""
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        # Leave 20 g on the reel.
        coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 980.0

        _, states = await self._observe(hass, mock_entry, mock_api, [(2099, 5), (8694, 46)], coordinator=coordinator)

        assert states["job_filament_insufficient"] is True
        assert states["job_filament_shortfall"] > 0
        assert 0 < states["job_filament_runs_out_at"] < 100

    async def test_too_early_to_anchor_reports_nothing(self, hass, mock_entry, mock_api) -> None:
        """Below the floor the purge may still be running -- take no baseline."""
        _, states = await self._observe(hass, mock_entry, mock_api, [(300, 1), (600, 2)])

        assert states["job_filament_required"] is None

    async def test_nothing_printing_means_no_forecast(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        states = mock_entry.runtime_data.data["printers"][PRINTER_ID]["states"]

        assert states["job_filament_required"] is None
        assert states["job_filament_insufficient"] is None


class TestPriceAndNozzleEntities:
    """The controls a user actually touches.

    The price and weight numbers ship disabled by default -- most people never
    price their filament -- so they have to be enabled before they exist, the
    same as a user ticking the box.
    """

    async def _enable(self, hass, unique_suffix: str) -> str:
        from homeassistant.helpers import entity_registry as er

        registry = er.async_get(hass)
        entity_id = next(entry.entity_id for entry in registry.entities.values() if entry.unique_id.endswith(unique_suffix))
        registry.async_update_entity(entity_id, disabled_by=None)

        return entity_id

    async def test_setting_a_price_through_the_number_entity(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        entity_id = await self._enable(hass, "ace_slot_1_spool_price")

        await hass.config_entries.async_reload(mock_entry.entry_id)
        await hass.async_block_till_done()

        await hass.services.async_call("number", "set_value", {"entity_id": entity_id, "value": 24.99}, blocking=True)

        assert mock_entry.runtime_data.get_spool_price(PRINTER_ID, 0) == 24.99
        assert coordinator is not None

    async def test_the_price_entity_carries_the_local_currency(self, hass, mock_entry, mock_api) -> None:
        """Asking for a currency Home Assistant already knows would be silly."""
        from helpers import setup_entry

        hass.config.currency = "GBP"
        await setup_entry(hass, mock_entry)
        entity_id = await self._enable(hass, "ace_slot_1_spool_price")

        await hass.config_entries.async_reload(mock_entry.entry_id)
        await hass.async_block_till_done()

        state = hass.states.get(entity_id)

        assert state is not None
        assert state.attributes["unit_of_measurement"] == "GBP"

    async def test_the_weight_entity_still_sets_weight(self, hass, mock_entry, mock_api) -> None:
        """Price and weight share a class; neither may shadow the other."""
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        entity_id = await self._enable(hass, "ace_slot_1_spool_weight")

        await hass.config_entries.async_reload(mock_entry.entry_id)
        await hass.async_block_till_done()

        await hass.services.async_call("number", "set_value", {"entity_id": entity_id, "value": 334}, blocking=True)

        coordinator = mock_entry.runtime_data
        assert coordinator.get_spool_weight(PRINTER_ID, 0) == 334
        assert coordinator.get_spool_price(PRINTER_ID, 0) == 0.0

    async def test_the_nozzle_reset_button_clears_wear(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        entity_id = await self._enable(hass, "reset_nozzle_wear")

        await hass.config_entries.async_reload(mock_entry.entry_id)
        await hass.async_block_till_done()

        coordinator = mock_entry.runtime_data
        coordinator._printer_filament_state(PRINTER_ID)["nozzle"] = {
            "nozzle_total_g": 500.0,
            "nozzle_abrasive_g": 300.0,
        }

        await hass.services.async_call("button", "press", {"entity_id": entity_id}, blocking=True)

        nozzle = coordinator._printer_filament_state(PRINTER_ID)["nozzle"]
        assert nozzle["nozzle_abrasive_g"] == 0.0
        assert nozzle["nozzle_total_g"] == 0.0


class TestTheWarningNeverLiesByOmission:
    """A problem sensor reading "off" is a claim that there is no problem."""

    async def test_unknown_is_unavailable_not_off(self, hass, mock_entry, mock_api) -> None:
        """Before a forecast exists, the sensor must not say "you're fine".

        `bool(None)` is False, so the obvious implementation reports off --
        which a dashboard shows as reassuring and an automation gates on.
        """
        from helpers import setup_entry

        await setup_entry(hass, mock_entry)

        state = hass.states.get("binary_sensor.anycubic_kobra_s1_filament_insufficient_for_job")

        assert state is not None
        assert state.state == "unavailable"

    async def test_other_binary_sensors_keep_reading_off(self, hass, mock_entry, mock_api) -> None:
        """The opt-in must not change anything else.

        For most of these, off is the honest reading of a missing value -- a
        job that isn't paused is genuinely not paused.
        """
        from helpers import setup_entry

        await setup_entry(hass, mock_entry)

        state = hass.states.get("binary_sensor.anycubic_kobra_s1_job_paused")

        assert state is not None
        assert state.state != "unavailable"


class TestJobHistoryForecast:
    """What a model took last time beats extrapolating a rate.

    Measured against a real print: history said 49.8 g and the job charged
    49.9 g -- 0.2% out, available before the first layer. The rate-based
    forecast was 17% low at 39% progress on the same job.
    """

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("0803-2007-Nesting_Cup_plate(04)_PLA_0.24_1h15m", "Nesting_Cup_plate(04)_PLA_0.24_1h15m"),
            ("0731-1537-LATCH_BOX_LID", "LATCH_BOX_LID"),
            ("Kotbeutelspender_Spender_PLA", "Kotbeutelspender_Spender_PLA"),
        ],
    )
    def test_the_slice_timestamp_is_stripped(self, raw, expected) -> None:
        """The same model sliced twice gets two names; only the stamp differs."""
        assert normalise_job_name(raw) == expected

    @pytest.mark.parametrize("name", [None, "", "   "])
    def test_a_nameless_job_has_no_identity(self, name) -> None:
        assert normalise_job_name(name) is None

    def test_averages_what_the_model_actually_took(self) -> None:
        """The three real runs behind this feature."""
        assert history_estimate([50.34, 49.49, 49.49]) == pytest.approx(49.8, abs=0.1)

    @pytest.mark.parametrize("samples", [None, [], [0], [-5]])
    def test_no_usable_history_is_no_estimate(self, samples) -> None:
        assert history_estimate(samples) is None

    async def test_a_repeat_print_is_forecast_before_the_first_layer(self, hass, mock_entry, mock_api) -> None:
        """The whole point: an answer at 0%, not at 50%."""
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._filament.setdefault("jobs", {})["Cup_plate(04)_PLA"] = [
            50.34,
            49.49,
            49.49,
        ]

        project = MagicMock()
        project.id = 5150
        project.name = "0807-1130-Cup_plate(04)_PLA"
        project.slice_material_info_list = None
        spools = [{"material_type": "PLA", "color_hex": "#E10600", "sku": "H-1"}]

        _, printer = mock_api
        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=10)),
            patch.object(type(printer), "latest_project_progress_percentage", PropertyMock(return_value=0)),
            patch.object(
                type(printer),
                "primary_multi_color_box_spool_info_object",
                PropertyMock(return_value=spools),
            ),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=0)),
        ):
            data = coordinator._build_coordinator_data()

        states = data["printers"][PRINTER_ID]["states"]
        attrs = data["printers"][PRINTER_ID]["attributes"]

        assert states["job_filament_required"] == pytest.approx(49.8, abs=0.2)
        assert attrs["job_filament_required"]["source"] == "history"

    async def test_a_nearly_empty_reel_is_flagged_before_the_print_starts(self, hass, mock_entry, mock_api) -> None:
        """The real case: 33 g left, a 49.8 g job about to begin."""
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._filament.setdefault("jobs", {})["Cup_plate(04)_PLA"] = [49.8]
        coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 967.0

        project = MagicMock()
        project.id = 5151
        project.name = "0807-1200-Cup_plate(04)_PLA"
        project.slice_material_info_list = None
        spools = [{"material_type": "PLA", "color_hex": "#E10600", "sku": "H-1"}]

        _, printer = mock_api
        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=5)),
            patch.object(type(printer), "latest_project_progress_percentage", PropertyMock(return_value=0)),
            patch.object(
                type(printer),
                "primary_multi_color_box_spool_info_object",
                PropertyMock(return_value=spools),
            ),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=0)),
        ):
            data = coordinator._build_coordinator_data()

        states = data["printers"][PRINTER_ID]["states"]

        assert states["job_filament_insufficient"] is True
        assert states["job_filament_shortfall"] > 0

    async def test_a_new_model_still_falls_back_to_extrapolation(self, hass, mock_entry, mock_api) -> None:
        """Nothing printed before means no history -- that path must remain."""
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data

        project = MagicMock()
        project.id = 5152
        project.name = "0807-1300-Something_Never_Printed"
        project.slice_material_info_list = None
        spools = [{"material_type": "PLA", "color_hex": "#E10600", "sku": "H-1"}]

        _, printer = mock_api

        def _observe(used_mm, progress):
            with (
                patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
                patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
                patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=used_mm)),
                patch.object(
                    type(printer),
                    "latest_project_progress_percentage",
                    PropertyMock(return_value=progress),
                ),
                patch.object(
                    type(printer),
                    "primary_multi_color_box_spool_info_object",
                    PropertyMock(return_value=spools),
                ),
                patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=0)),
            ):
                return coordinator._build_coordinator_data()

        _observe(2099, 5)
        data = _observe(8694, 46)

        assert data["printers"][PRINTER_ID]["states"]["job_filament_required"] is not None
        assert data["printers"][PRINTER_ID]["attributes"]["job_filament_required"]["source"] == "extrapolated"

    async def test_a_finished_job_is_remembered_for_next_time(self, hass, mock_entry, mock_api) -> None:
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        project = MagicMock()
        project.id = 6001
        project.name = "0807-1400-Repeatable_Thing"
        project.slice_material_info_list = [{"paint_index": 0, "filament_used": 50.0}]
        spools = [{"material_type": "PLA", "color_hex": "#E10600", "sku": "H-1"}]

        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=31783)),
            patch.object(
                type(printer),
                "primary_multi_color_box_spool_info_object",
                PropertyMock(return_value=spools),
            ),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=0)),
        ):
            await coordinator._async_update_filament()

        assert coordinator._filament["jobs"]["Repeatable_Thing"] == [pytest.approx(94, abs=3)]
        assert PRINTER_ID


class TestLanJobsAreCharged:
    """G1: over LAN no job was ever charged, so remaining filament never went
    down. The estimate only ran on the cloud path, and the running job is
    cleared the moment a LAN printer goes idle -- the finished job survives
    only in the printer's last-job record."""

    FINISHED = {
        "task_id": 119231778,
        "supplies_usage_mm": 10000.0,
        "print_status": 2,
        "state": "finished",
        "filename": ".3mf_temp/0622-1002-Spectacular Wolt (1)_plate(01)_PLA_0.2_45s.gcode",
    }

    def _running(self, job_id):
        from unittest.mock import MagicMock

        project = MagicMock()
        project.id = job_id
        project.slice_material_info_list = None
        return project

    async def _watch_then_finish(self, hass, mock_entry, mock_api, seen_job_id):
        from unittest.mock import PropertyMock, patch

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        _, printer = mock_api

        # Printing over LAN: slot 2 feeds the job.
        with (
            patch.object(type(c), "lan_is_connected", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project", PropertyMock(return_value=self._running(seen_job_id))),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=1)),
        ):
            await c._async_update_filament()

        # Idle: the running job is gone; only the last-job record remains.
        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=None)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=-1)),
            patch.object(type(printer), "lan_last_job", PropertyMock(return_value=dict(self.FINISHED)), create=True),
        ):
            await c._async_update_filament()
            # A second refresh must not charge the same job again.
            await c._async_update_filament()

        return c

    async def test_a_finished_lan_job_comes_off_its_spool(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID

        c = await self._watch_then_finish(hass, mock_entry, mock_api, seen_job_id=119231778)

        used = c._filament_slot_state(PRINTER_ID, 1)["filament_used_g"]
        assert 29 < used < 31, used  # 10 m of 1.75 mm PLA is about 30 g

    async def test_a_job_never_seen_running_is_not_charged(self, hass, mock_entry, mock_api) -> None:
        """An upgrade or restart must not bill a print that finished earlier."""
        from helpers import PRINTER_ID

        c = await self._watch_then_finish(hass, mock_entry, mock_api, seen_job_id=555)

        assert c._filament_slot_state(PRINTER_ID, 1).get("filament_used_g", 0.0) == 0.0

    async def test_the_lan_refresh_runs_the_estimate(self, hass, mock_entry, mock_api) -> None:
        from unittest.mock import AsyncMock, MagicMock, patch

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        c = mock_entry.runtime_data
        client = MagicMock()
        client.is_connected = True
        c._lan_client = client

        with patch.object(c, "_async_update_filament", AsyncMock()) as estimate:
            assert await c.get_anycubic_updates() is True

        estimate.assert_awaited_once()

    async def test_the_job_keeps_its_history_name(self, hass, mock_entry, mock_api) -> None:
        """Keyed the same as prints recorded through the cloud."""
        c = await self._watch_then_finish(hass, mock_entry, mock_api, seen_job_id=119231778)

        assert "Spectacular Wolt (1)_plate(01)_PLA_0.2_45s" in c._filament.get("jobs", {})


class TestKobra4LanJobsHaveNoId:
    """#45: a Kobra 4 names every LAN print -1, sometimes as text. Charging by
    id took the first LAN print and refused every one after it, and the -1 it
    left behind made the cloud's newest job -- billed long before -- look new
    the moment the printer went back to the cloud, so it was billed again."""

    CLOUD_JOB = 131189709

    def _project(self, job_id, filename="pernafinal.gcode"):
        from unittest.mock import MagicMock

        project = MagicMock()
        project.id = job_id
        project.gcode_name = filename
        project.slice_material_info_list = None
        return project

    @staticmethod
    def _record(filename, usage_mm, task_id="-1"):
        return {
            "task_id": task_id,
            "supplies_usage_mm": usage_mm,
            "print_status": 2,
            "state": "finished",
            "filename": filename,
        }

    async def _lan_print(self, c, printer, filename, usage_mm, task_id=-1, record_id="-1"):
        """One LAN print, watched running and then seen finished."""
        from unittest.mock import PropertyMock, patch

        before = getattr(printer, "lan_last_job", None)
        with (
            patch.object(type(c), "lan_is_connected", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project", PropertyMock(return_value=self._project(task_id, filename))),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=1)),
            patch.object(type(printer), "lan_last_job", PropertyMock(return_value=before), create=True),
        ):
            await c._async_update_filament()

        record = self._record(filename, usage_mm, record_id)
        self._monkeypatch.setattr(type(printer), "lan_last_job", PropertyMock(return_value=record), raising=False)
        with (
            patch.object(type(c), "lan_is_connected", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project", PropertyMock(return_value=None)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=-1)),
        ):
            await c._async_update_filament()
            await c._async_update_filament()

    async def _cloud_finished(self, c, printer, job_id, usage_mm, seen_running=False):
        from unittest.mock import PropertyMock, patch

        project = self._project(job_id, "Zoro.gcode")
        if seen_running:
            with (
                patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
                patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
                patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=1)),
            ):
                await c._async_update_filament()
        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=usage_mm)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=1)),
        ):
            await c._async_update_filament()

    async def _setup(self, hass, mock_entry, mock_api, monkeypatch):
        from unittest.mock import PropertyMock

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        _, printer = mock_api
        # The printer is a real one: monkeypatch puts its class back afterwards.
        self._monkeypatch = monkeypatch
        monkeypatch.setattr(type(printer), "lan_last_job", PropertyMock(return_value=None), raising=False)
        return mock_entry.runtime_data, printer

    @staticmethod
    def _used(c):
        from helpers import PRINTER_ID

        return c._filament_slot_state(PRINTER_ID, 1).get("filament_used_g", 0.0)

    async def test_every_lan_print_is_charged_not_only_the_first(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)

        await self._lan_print(c, printer, "pernafinal.gcode", 10000.0)
        first = self._used(c)
        await self._lan_print(c, printer, "BaseFinalFinal.gcode", 5000.0)

        assert first > 0
        assert self._used(c) == pytest.approx(first * 1.5, rel=0.01)

    async def test_the_same_file_printed_twice_is_charged_twice(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        """Its finished record reads identically both times."""
        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)

        await self._lan_print(c, printer, "pernafinal.gcode", 10000.0)
        first = self._used(c)
        await self._lan_print(c, printer, "pernafinal.gcode", 10000.0)

        assert self._used(c) == pytest.approx(first * 2, rel=0.01)

    async def test_a_lan_print_never_seen_running_is_not_charged(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        from unittest.mock import PropertyMock, patch

        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)
        monkeypatch.setattr(type(printer), "lan_last_job", PropertyMock(return_value=self._record("old.gcode", 10000.0)))
        with (
            patch.object(type(c), "lan_is_connected", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project", PropertyMock(return_value=None)),
        ):
            await c._async_update_filament()

        assert self._used(c) == 0.0

    async def test_going_back_to_the_cloud_does_not_rebill_its_last_job(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)

        await self._cloud_finished(c, printer, self.CLOUD_JOB, 10000.0)
        after_cloud = self._used(c)
        await self._lan_print(c, printer, "pernafinal.gcode", 5000.0)
        await self._lan_print(c, printer, "BaseFinalFinal.gcode", 5000.0)
        after_lan = self._used(c)

        # Back in the cloud, which still reports the job it had last.
        await self._cloud_finished(c, printer, self.CLOUD_JOB, 10000.0)

        assert after_lan == pytest.approx(after_cloud * 2, rel=0.01)
        assert self._used(c) == after_lan

    async def test_a_memory_spoilt_by_2_9_7_does_not_rebill_an_old_job(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        from helpers import PRINTER_ID

        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)
        c._filament.setdefault("printers", {})[str(PRINTER_ID)] = {"last_job_id": -1}

        await self._cloud_finished(c, printer, self.CLOUD_JOB, 10000.0)
        assert self._used(c) == 0.0

        # The memory is sound again, so the next cloud job is charged as ever.
        await self._cloud_finished(c, printer, self.CLOUD_JOB + 1, 10000.0)
        assert self._used(c) > 0

    async def test_a_spoilt_memory_still_charges_a_job_watched_running(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        from helpers import PRINTER_ID

        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)
        c._filament.setdefault("printers", {})[str(PRINTER_ID)] = {"last_job_id": -1}

        await self._cloud_finished(c, printer, self.CLOUD_JOB, 10000.0, seen_running=True)

        assert self._used(c) > 0

    async def test_a_lan_job_the_cloud_reports_later_is_not_charged_twice(
        self, hass, mock_entry, mock_api, monkeypatch
    ) -> None:
        """A Kobra S1 does give LAN prints a real id."""
        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)

        await self._lan_print(c, printer, "wolt.gcode", 10000.0, task_id=614707220, record_id=614707220)
        once = self._used(c)
        await self._cloud_finished(c, printer, 614707220, 10000.0)

        assert once > 0
        assert self._used(c) == once

    async def test_the_charged_list_stays_short(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        from helpers import PRINTER_ID

        from custom_components.anycubic_cloud.const import CHARGED_JOB_IDS_KEPT

        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)
        for job_id in range(1, CHARGED_JOB_IDS_KEPT + 6):
            await self._cloud_finished(c, printer, job_id, 100.0)

        charged = c._filament["printers"][str(PRINTER_ID)]["charged_job_ids"]
        assert charged == list(range(6, CHARGED_JOB_IDS_KEPT + 6))


class TestTheSlotThatFedTheJob:
    """#40: a Kobra 4 retracts before the end of a print and reports its idle
    slot for ~15 s while the job still reads printing. Charging the slot loaded
    at the end put 3 of 4 LAN prints from slot 4 on slot 1."""

    FILENAME = "petg_test.gcode"

    async def _setup(self, hass, mock_entry, mock_api, monkeypatch):
        from unittest.mock import PropertyMock

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        _, printer = mock_api
        monkeypatch.setattr(type(printer), "lan_last_job", PropertyMock(return_value=None), raising=False)
        self._monkeypatch = monkeypatch
        return mock_entry.runtime_data, printer

    async def _running(self, c, printer, slot, used_mm):
        """One refresh of a running LAN print."""
        from unittest.mock import MagicMock, PropertyMock, patch

        project = MagicMock(id=-1, gcode_name=self.FILENAME, slice_material_info_list=None)
        with (
            patch.object(type(c), "lan_is_connected", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=used_mm)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=slot)),
        ):
            await c._async_update_filament()

    async def _finished(self, c, printer, used_mm, live_slot):
        """The printer reports the print over, with its idle slot loaded."""
        from unittest.mock import PropertyMock, patch

        record = TestKobra4LanJobsHaveNoId._record(self.FILENAME, used_mm)
        self._monkeypatch.setattr(type(printer), "lan_last_job", PropertyMock(return_value=record), raising=False)
        with (
            patch.object(type(c), "lan_is_connected", PropertyMock(return_value=True)),
            patch.object(type(printer), "latest_project", PropertyMock(return_value=None)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "primary_multi_color_box_loaded_slot", PropertyMock(return_value=live_slot)),
        ):
            await c._async_update_filament()

    @staticmethod
    def _used(c, slot):
        from helpers import PRINTER_ID

        return c._filament_slot_state(PRINTER_ID, slot).get("filament_used_g", 0.0)

    async def test_the_retract_before_the_end_does_not_move_the_charge(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)

        await self._running(c, printer, 3, 0.0)
        await self._running(c, printer, 3, 120.0)
        await self._running(c, printer, 3, 309.0)
        # Retracted: still printing, idle slot loaded, nothing going through.
        await self._running(c, printer, 0, 309.0)
        await self._running(c, printer, 0, 309.0)
        await self._finished(c, printer, 309.0, live_slot=0)

        assert self._used(c, 3) > 0
        assert self._used(c, 0) == 0.0

    async def test_the_slot_that_fed_most_is_charged(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)

        await self._running(c, printer, 1, 0.0)
        await self._running(c, printer, 1, 50.0)
        await self._running(c, printer, 2, 50.0)
        await self._running(c, printer, 2, 900.0)
        await self._finished(c, printer, 900.0, live_slot=1)

        assert self._used(c, 2) > 0
        assert self._used(c, 1) == 0.0

    async def test_a_new_job_starts_from_its_own_slot(self, hass, mock_entry, mock_api, monkeypatch) -> None:
        """What the last job fed must not decide the next one."""
        c, printer = await self._setup(hass, mock_entry, mock_api, monkeypatch)

        await self._running(c, printer, 2, 0.0)
        await self._running(c, printer, 2, 900.0)
        await self._finished(c, printer, 900.0, live_slot=0)
        first = self._used(c, 2)

        self.FILENAME = "second.gcode"
        await self._running(c, printer, 3, 0.0)
        await self._running(c, printer, 3, 100.0)
        await self._finished(c, printer, 100.0, live_slot=0)

        assert self._used(c, 2) == first
        assert self._used(c, 3) > 0


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (123, 123),
        ("131189709", 131189709),
        (-1, None),
        ("-1", None),
        (0, None),
        (None, None),
        ("", None),
        (True, None),
        ("x", None),
    ],
)
def test_only_a_real_job_id_names_a_job(raw, expected) -> None:
    from custom_components.anycubic_cloud.coordinator import _real_job_id

    assert _real_job_id(raw) == expected


class TestMultiColourJobsFindTheirSlots:
    """paint_index is the slicer's order, not the ACE slot (#47).

    An ACE 2 Pro on a Kobra S1 read 0 g in slot 3 while the screen showed
    plenty: multi-colour jobs had their grams charged by paint_index, which only
    matches the slot when the file's colours sit in slot order.
    """

    SLOTS = {0: [255, 0, 0], 1: [0, 0, 255], 2: [255, 255, 255], 3: [0, 0, 0]}
    MATERIALS = {0: "PLA", 1: "PLA", 2: "PLA", 3: "PETG"}

    def _paints(self, *entries: tuple[int, list[int], float, str]) -> list[dict]:
        return [
            {"paint_index": index, "paint_color": colour, "filament_used": used, "material_type": material}
            for index, colour, used, material in entries
        ]

    def test_each_material_goes_to_the_slot_holding_its_colour(self) -> None:
        # The file lists white then red; the reels sit in slots 3 and 1.
        paints = self._paints((0, [255, 255, 255], 30.0, "PLA"), (1, [255, 0, 0], 10.0, ";PLA"))

        grams = attribute_job_to_slots(
            supplies_usage_mm=13400,
            paint_infos=paints,
            slot_materials=self.MATERIALS,
            slot_colours=self.SLOTS,
        )

        assert set(grams) == {2, 0}
        assert grams[2] == pytest.approx(grams[0] * 3, rel=0.01)

    def test_no_colour_matching_keeps_the_old_reading(self) -> None:
        paints = self._paints((0, [1, 2, 3], 30.0, "PLA"), (1, [4, 5, 6], 10.0, "PLA"))

        grams = attribute_job_to_slots(
            supplies_usage_mm=13400, paint_infos=paints, slot_materials=self.MATERIALS, slot_colours=self.SLOTS
        )

        assert set(grams) == {0, 1}

    def test_a_colour_on_one_reel_is_charged_there_whatever_the_rest_did(self) -> None:
        """Red is in slot 1 and nowhere else, so that is where the red came from.

        Read by the slicer's order it went to slot 2, a blue reel, and the
        unmatched material was charged to the red one. That material now has
        nowhere honest to go, so it is left uncharged (#51).
        """
        paints = self._paints((0, [1, 2, 3], 30.0, "PLA"), (1, [255, 0, 0], 10.0, "PLA"))

        grams = attribute_job_to_slots(
            supplies_usage_mm=13400, paint_infos=paints, slot_materials=self.MATERIALS, slot_colours=self.SLOTS
        )

        assert set(grams) == {0}
        whole = attribute_job_to_slots(supplies_usage_mm=13400, paint_infos=None, loaded_slot=0)[0]
        assert grams[0] == pytest.approx(whole * 0.25, rel=0.01)

    def test_a_material_mismatch_is_not_a_match(self) -> None:
        # Black is in slot 4, but it's PETG and the job wants black PLA.
        assert (
            map_paints_to_slots(
                self._paints((0, [0, 0, 0], 5.0, "PLA"), (1, [255, 0, 0], 5.0, "PLA")),
                self.SLOTS,
                self.MATERIALS,
            )
            is None
        )

    def test_two_reels_of_one_colour_use_the_slicer_order_as_tiebreak(self) -> None:
        slots = {0: [255, 255, 255], 1: [255, 255, 255], 2: [255, 0, 0]}
        paints = self._paints((1, [255, 255, 255], 5.0, "PLA"), (0, [255, 0, 0], 5.0, "PLA"))

        assert map_paints_to_slots(paints, slots) == {1: 1, 0: 2}

    def test_ambiguous_or_colliding_matches_are_refused(self) -> None:
        slots = {0: [255, 255, 255], 1: [255, 255, 255]}
        # Same colour twice, neither paint_index among the candidates.
        assert map_paints_to_slots(self._paints((5, [255, 255, 255], 5.0, "PLA")), slots) is None
        # Two materials landing on one slot.
        one = {0: [9, 9, 9]}
        assert map_paints_to_slots(self._paints((0, [9, 9, 9], 5.0, "PLA"), (1, [9, 9, 9], 5.0, "PLA")), one) is None

    @pytest.mark.parametrize(
        ("paints", "slots"),
        [
            (None, SLOTS),
            ([{"paint_index": 0, "paint_color": [255, 0, 0], "filament_used": 1.0}], None),
            (["junk", {"paint_index": "x", "filament_used": 1.0}, {"paint_index": 1, "filament_used": 0}], SLOTS),
            ([{"paint_index": 0, "paint_color": [255], "filament_used": 1.0}], SLOTS),
            ([{"paint_index": 0, "paint_color": None, "filament_used": 1.0}], SLOTS),
        ],
    )
    def test_nothing_usable_maps_nothing(self, paints, slots) -> None:
        assert map_paints_to_slots(paints, slots) is None


class TestPerSlotUsageSensor:
    """The grams charged to each slot's reel, exposed for Spoolman (#31).

    The counter already drove `ace_slot_N_filament_remaining`; these pin that
    it is now an entity of its own, with the statistics Home Assistant needs
    to take a delta across a print.
    """

    def _descriptions(self):
        from custom_components.anycubic_cloud import sensor as sensor_module

        return {
            description.key: description
            for name in dir(sensor_module)
            if name.endswith("SENSOR_TYPES")
            for description in getattr(sensor_module, name)
        }

    def test_each_slot_has_a_grams_meter(self) -> None:
        from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
        from homeassistant.const import UnitOfMass

        descriptions = self._descriptions()

        for slot_num in range(1, 5):
            description = descriptions[f"ace_slot_{slot_num}_filament_used"]
            assert description.native_unit_of_measurement == UnitOfMass.GRAMS
            assert description.device_class == SensorDeviceClass.WEIGHT
            # Total-increasing: the step at a finished job is a delta, and the
            # drop at a new reel is read as a meter reset, not negative use.
            assert description.state_class == SensorStateClass.TOTAL_INCREASING
            assert description.not_measured is False
            assert description.entity_registry_enabled_default is False

    def test_it_is_named_in_every_language_shipped(self) -> None:
        import json
        from pathlib import Path

        root = Path("custom_components/anycubic_cloud")
        files = [root / "strings.json", *sorted((root / "translations").glob("*.json"))]

        for path in files:
            sensors = json.loads(path.read_text())["entity"]["sensor"]
            for slot_num in range(1, 5):
                key = f"ace_slot_{slot_num}_filament_used"
                assert key in sensors, f"{path.name} is missing {key}"
                assert sensors[key]["name"].strip(), f"{path.name}: {key} is blank"

    async def test_a_new_reel_starts_at_zero(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        states = mock_entry.runtime_data.data["printers"][PRINTER_ID]["states"]

        assert states["ace_slot_1_filament_used"] == 0.0

    async def test_a_finished_job_steps_it_up_by_what_came_off_the_reel(self, hass, mock_entry, mock_api) -> None:
        """The same 31783 mm job as above: ~97 g, and remaining falls by as much."""
        from unittest.mock import MagicMock, PropertyMock, patch

        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _, printer = mock_api

        project = MagicMock()
        project.id = 556
        project.slice_material_info_list = [{"paint_index": 0, "filament_used": 94.51, "material_type": "PETG"}]

        with (
            patch.object(type(printer), "latest_project", PropertyMock(return_value=project)),
            patch.object(type(printer), "latest_project_print_in_progress", PropertyMock(return_value=False)),
            patch.object(type(printer), "latest_project_supplies_usage", PropertyMock(return_value=31783)),
        ):
            await coordinator._async_update_filament()

        await coordinator.force_state_update()
        states = coordinator.data["printers"][PRINTER_ID]["states"]

        assert states["ace_slot_1_filament_used"] == pytest.approx(96.9, rel=0.05)
        assert states["ace_slot_1_filament_remaining"] == pytest.approx(
            DEFAULT_SPOOL_WEIGHT_G - states["ace_slot_1_filament_used"], abs=0.1
        )
        # The other slots fed nothing.
        assert states["ace_slot_2_filament_used"] == 0.0

    async def test_resetting_the_spool_starts_the_count_again(self, hass, mock_entry, mock_api) -> None:
        from helpers import PRINTER_ID, setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        coordinator._filament_slot_state(PRINTER_ID, 0)["filament_used_g"] = 123.456

        await coordinator.force_state_update()
        states = coordinator.data["printers"][PRINTER_ID]["states"]
        assert states["ace_slot_1_filament_used"] == 123.5

        await coordinator.async_reset_spool(PRINTER_ID, 0)
        states = coordinator.data["printers"][PRINTER_ID]["states"]
        assert states["ace_slot_1_filament_used"] == 0.0
