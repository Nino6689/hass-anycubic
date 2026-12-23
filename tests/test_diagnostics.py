"""Tests for the diagnostics download.

Diagnostics get pasted into public issue reports, so the important property
is not that it produces output -- it's that nothing identifying survives.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

import pytest
from helpers import PRINTER_ID
from helpers import setup_entry as _setup
from homeassistant.core import HomeAssistant

from custom_components.anycubic_cloud.diagnostics import (
    TaggedRedacter,
    async_get_config_entry_diagnostics,
    json_dict_or_value,
    parse_all_json_data,
    redact_secrets,
    trim_user_info,
)

SECRET = "super-secret-value"


class TestTaggedRedacter:
    """Ids are replaced consistently so a report is still readable."""

    def test_same_value_gets_the_same_tag(self) -> None:
        redacter = TaggedRedacter()
        out = redacter.redact_data({"id": SECRET, "nested": {"user_id": SECRET}}, {"id", "user_id"})

        assert out["id"] == out["nested"]["user_id"], "one value should map to one tag, so relationships stay traceable"
        assert SECRET not in json.dumps(out)

    def test_different_values_get_different_tags(self) -> None:
        redacter = TaggedRedacter()
        out = redacter.redact_data({"id": "one", "user_id": "two"}, {"id", "user_id"})

        assert out["id"] != out["user_id"]

    def test_redacts_inside_lists(self) -> None:
        redacter = TaggedRedacter()
        out = redacter.redact_data({"printers": [{"id": SECRET}]}, {"id"})

        assert SECRET not in json.dumps(out)

    def test_leaves_untargeted_keys_alone(self) -> None:
        redacter = TaggedRedacter()
        out = redacter.redact_data({"id": SECRET, "name": "Kobra S1"}, {"id"})

        assert out["name"] == "Kobra S1"

    @pytest.mark.parametrize("empty", [None, ""])
    def test_empty_values_are_not_tagged(self, empty) -> None:
        """Tagging an absent id would imply data that isn't there."""
        redacter = TaggedRedacter()
        out = redacter.redact_data({"id": empty}, {"id"})

        assert out["id"] == empty

    def test_scalars_pass_through(self) -> None:
        assert TaggedRedacter().redact_data("plain", {"id"}) == "plain"


class TestJsonUnpacking:
    """The cloud returns JSON inside JSON; unpacking makes reports readable."""

    def test_json_string_is_expanded_and_marked(self) -> None:
        out = json_dict_or_value('{"a": 1}')

        assert out["a"] == 1
        assert out["__JSON_STRING_PARSED__"] is True

    @pytest.mark.parametrize("value", ["not json", "[1, 2]", "12"])
    def test_non_object_strings_are_left_as_is(self, value: str) -> None:
        assert json_dict_or_value(value) == value

    def test_nested_structures_are_walked(self) -> None:
        out = parse_all_json_data({"outer": [{"inner": '{"b": 2}'}]})

        assert out["outer"][0]["inner"]["b"] == 2

    @pytest.mark.parametrize("value", [1, None, True])
    def test_non_strings_pass_through(self, value) -> None:
        assert parse_all_json_data(value) == value


class TestDiagnosticsOutput:
    """The real download, against the fixture printer."""

    @pytest.fixture
    def api_with_raw_data(self, mock_api):
        api, printer = mock_api
        api.get_user_info = AsyncMock(return_value={"data": {"id": 999, "user_email": "nino@example.com"}})
        api.list_my_printers = AsyncMock(return_value={"data": [{"id": PRINTER_ID, "machine_mac": "AA:BB:CC:DD:EE:FF"}]})
        api.list_all_projects = AsyncMock(return_value={"data": []})
        api.printer_info_for_id = AsyncMock(return_value={"data": {"id": PRINTER_ID, "key": "printer-key"}})
        return api, printer

    async def test_identifying_data_is_removed(self, hass: HomeAssistant, mock_entry, api_with_raw_data) -> None:
        api, printer = api_with_raw_data
        # Setup needs the printer object; diagnostics needs the raw dict.
        api.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        api.printer_info_for_id = AsyncMock(return_value={"data": {"id": PRINTER_ID, "key": "printer-key"}})

        result = await async_get_config_entry_diagnostics(hass, mock_entry)
        dumped = json.dumps(result)

        assert "nino@example.com" not in dumped
        assert "AA:BB:CC:DD:EE:FF" not in dumped
        assert "printer-key" not in dumped

    async def test_token_never_appears(self, hass: HomeAssistant, mock_entry, api_with_raw_data) -> None:
        """The token is account access; it must not reach a bug report."""
        api, printer = api_with_raw_data
        api.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        api.printer_info_for_id = AsyncMock(return_value={"data": {}})

        result = await async_get_config_entry_diagnostics(hass, mock_entry)

        assert mock_entry.data["user_token"] not in json.dumps(result)


JWT = "eyJhbGciOiJSUzI1NiJ9.eyJlbWFpbCI6Im5pbm9AZXhhbXBsZS5jb20ifQ.c2lnbmF0dXJl"


class TestRedactSecrets:
    """The last pass catches credentials whatever key they turn up under."""

    @pytest.mark.parametrize("key", ["casdoor_user_token", "some_new_Token", "app_secret", "password", "user_activation_key"])
    def test_secret_keys_are_redacted(self, key: str) -> None:
        assert redact_secrets({"a": [{key: SECRET}]}) == {"a": [{key: "**REDACTED**"}]}

    def test_a_jwt_is_redacted_under_any_key(self) -> None:
        assert redact_secrets({"note": JWT, "list": [JWT]}) == {"note": "**REDACTED**", "list": ["**REDACTED**"]}

    @pytest.mark.parametrize("value", ["eyJ-not-a-jwt", "a.b.c", "1.2.3.4", None, 7])
    def test_ordinary_values_pass_through(self, value) -> None:
        assert redact_secrets({"v": value}) == {"v": value}

    def test_empty_secret_fields_stay_empty(self) -> None:
        """An absent token is useful to see; it is not a leak."""
        assert redact_secrets({"user_token": "", "auth_token": None}) == {"user_token": "", "auth_token": None}


class TestReportedLeaks:
    """Everything #33 found in a real download."""

    @pytest.fixture
    def api_with_leaky_data(self, mock_api):
        api, printer = mock_api
        api.get_user_info = AsyncMock(
            return_value={
                "data": {
                    "id": 999,
                    "casdoor_user_token": JWT,
                    "user_activation_key": "activation-secret",
                    "tourist_device_id": "tourist-device",
                    "user_url": "https://avatar.example/nino.png",
                }
            }
        )
        api.list_my_printers = AsyncMock(return_value={"data": [{"id": PRINTER_ID, "description": "4b4f42524158534e"}]})
        api.list_all_projects = AsyncMock(
            return_value={
                "data": [
                    {
                        "id": 77,
                        "name": "Secret prototype",
                        "gcode_name": "secret_prototype.gcode",
                        "display_filename": "Secret prototype.3mf",
                        "img": "https://images.example/secret.png",
                        "print_status": 2,
                    }
                ]
            }
        )
        api.project_info_for_id = AsyncMock(return_value={"data": {"id": 77, "filename": "secret_prototype.gcode"}})
        return api, printer

    async def test_nothing_from_the_report_survives(self, hass: HomeAssistant, mock_entry, api_with_leaky_data) -> None:
        api, printer = api_with_leaky_data
        api.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        api.printer_info_for_id = AsyncMock(return_value={"data": {"base": {"description": "4b4f42524158534e"}}})

        result = await async_get_config_entry_diagnostics(hass, mock_entry)
        dumped = json.dumps(result)

        for leaked in (
            JWT,
            "activation-secret",
            "tourist-device",
            "avatar.example",
            "4b4f42524158534e",
            "Secret prototype",
            "secret_prototype",
            "images.example",
            str(PRINTER_ID),
        ):
            assert leaked not in dumped, leaked
        # The history itself stays: its status is what status bugs are debugged from.
        assert result["projects_info"]["data"][0]["print_status"] == 2

    async def test_capabilities_tag_the_printer_like_every_other_block(
        self, hass: HomeAssistant, mock_entry, api_with_leaky_data
    ) -> None:
        api, printer = api_with_leaky_data
        api.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        api.printer_info_for_id = AsyncMock(return_value={"data": {"id": PRINTER_ID}})

        result = await async_get_config_entry_diagnostics(hass, mock_entry)

        tag = result["capabilities"][0]["printer_id"]
        assert tag.startswith("**REDACTED_")
        assert result["printer_info"]["data"][0]["id"] == tag


class TestTheFilamentEstimateIsInTheDownload:
    """What a job charged to the wrong reel can be explained from (#51).

    Which unit said it had a slot loaded, whose word that was, and how much
    the job was seen drawing from each slot: none of it is in the cloud's
    records, and the first two-unit report came down to guessing without it.
    """

    @pytest.fixture
    def api(self, mock_api_two_ace):
        api, printer = mock_api_two_ace
        api.get_user_info = AsyncMock(return_value={"data": {"id": 999}})
        api.list_my_printers = AsyncMock(return_value={"data": [{"id": PRINTER_ID}]})
        api.list_all_projects = AsyncMock(return_value={"data": []})
        return api, printer

    async def _download(self, hass, entry, api, printer) -> dict:
        api.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, entry)
        api.printer_info_for_id = AsyncMock(return_value={"data": {"id": PRINTER_ID}})
        return await async_get_config_entry_diagnostics(hass, entry)

    async def test_each_units_loaded_slot_and_whose_word_it_is(self, hass: HomeAssistant, mock_entry, api) -> None:
        mock, printer = api
        printer.multi_color_box[1].set_slot_loaded(2)

        result = await self._download(hass, mock_entry, mock, printer)

        block = result["filament"][0]
        assert block["ace_units"][1] == {"loaded_slot": 2, "loaded_slot_from_printer": True}
        assert block["ace_units"][0]["loaded_slot_from_printer"] is False
        assert block["feeding_slot_now"] in (None, 6)
        assert block["mqtt_connected"] is False

    async def test_what_the_running_job_was_seen_drawing(self, hass: HomeAssistant, mock_entry, api) -> None:
        mock, printer = api
        mock.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        state = coordinator._filament.setdefault("printers", {}).setdefault(str(PRINTER_ID), {})
        state["feeding_slot"] = 5
        state["feeding_mm"] = {"5": 1200.0, "2": 300.0}
        state["charged_job_ids"] = [101, 102, 103]
        coordinator._filament_slot_state(PRINTER_ID, 5)["filament_used_g"] = 14.9
        mock.printer_info_for_id = AsyncMock(return_value={"data": {"id": PRINTER_ID}})

        result = await async_get_config_entry_diagnostics(hass, mock_entry)

        block = result["filament"][0]
        assert block["job_feeding_slot"] == 5
        assert block["job_feeding_mm"] == {"5": 1200.0, "2": 300.0}
        assert block["slots"]["5"]["filament_used_g"] == 14.9
        # Jobs are counted, never named.
        assert block["jobs_charged"] == 3
        assert "101" not in json.dumps(result["filament"])

    async def test_the_printer_is_tagged_like_every_other_block(self, hass: HomeAssistant, mock_entry, api) -> None:
        mock, printer = api

        result = await self._download(hass, mock_entry, mock, printer)

        assert result["filament"][0]["printer_id"] == result["capabilities"][0]["printer_id"]
        assert str(PRINTER_ID) not in json.dumps(result["filament"])

    async def test_it_is_there_when_the_cloud_is_not(self, hass: HomeAssistant, mock_entry, api) -> None:
        mock, printer = api
        mock.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        mock.get_user_info = AsyncMock(side_effect=RuntimeError("printer has gone local"))

        result = await async_get_config_entry_diagnostics(hass, mock_entry)

        assert "cloud_unavailable" in result
        assert result["filament"][0]["ace_units"]

    async def test_a_store_that_cannot_be_read_costs_only_its_own_block(self, hass: HomeAssistant, mock_entry, api) -> None:
        mock, printer = api
        mock.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        mock.printer_info_for_id = AsyncMock(return_value={"data": {"id": PRINTER_ID}})

        with patch.object(type(mock_entry.runtime_data), "filament_diagnostics", side_effect=KeyError("slots")):
            result = await async_get_config_entry_diagnostics(hass, mock_entry)

        assert result["filament"] == [{"detail": "filament state could not be read: KeyError"}]
        assert result["capabilities"]

    async def test_a_slot_that_is_not_a_record_is_passed_over(self, hass: HomeAssistant, mock_entry, api) -> None:
        mock, printer = api
        mock.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        mock_entry.runtime_data._filament = {
            "printers": {str(PRINTER_ID): {"slots": {"0": "x", "1": {"filament_used_g": 3.5}, "2": None}}}
        }

        block = mock_entry.runtime_data.filament_diagnostics()[0]

        assert list(block["slots"]) == ["1"]
        assert block["slots"]["1"]["filament_used_g"] == 3.5

    @pytest.mark.parametrize("ledger", [None, "x", {"printers": None}, {"printers": {str(PRINTER_ID): "x"}}])
    async def test_an_odd_store_reads_as_an_empty_one(self, hass: HomeAssistant, mock_entry, api, ledger) -> None:
        mock, printer = api
        mock.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, mock_entry)
        mock_entry.runtime_data._filament = ledger

        block = mock_entry.runtime_data.filament_diagnostics()[0]

        assert block["slots"] == {}
        assert block["job_feeding_mm"] == {}
        assert block["jobs_charged"] == 0


# An account record shaped like a real one, with values distinctive enough to search for.
FULL_ACCOUNT = {
    "id": 999,
    "user_id": 999,
    "user_type": 2,
    "sex": 1,
    "birthday": "1971-02-03",
    "last_login_time": 1797875011,
    "score": 4242,
    "coin": 5151,
    "balance": "61.61",
    "create_time": 1751135425,
    "create_day_time": 1751126400,
    "user_status": 1,
    "user_nickname": "nickname-zz",
    "user_email": "nino@example.com",
    "last_login_ip": "198.51.100.7",
    "message_key": "message-key-zz",
    "mobile": "+447700900123",
    "avatar": "https://avatar.example/zz.png",
    "country": "country-zz",
    "city": "city-zz",
    "login_type": 0,
    "task_count": 7373,
    "register_type": 3,
    "register_source": 1,
    "casdoor_user_token": JWT,
    "last_print_time": 1791722423,
    "uploadsize_status": {"used": "25.24MB", "total": "2GB", "used_bytes": 26470815, "total_bytes": 2147483648},
    "country_type": "country",
    "new_message": 8282,
    "total": {"post_count": 0, "like": 0, "favorite": 0},
    "ip_country": "ip-country-zz",
}
KEPT = {
    "user_status": 1,
    "user_type": 2,
    "login_type": 0,
    "register_type": 3,
    "register_source": 1,
    "uploadsize_status": {"used": "25.24MB", "total": "2GB", "used_bytes": 26470815, "total_bytes": 2147483648},
}


class TestTheAccountIsTrimmed:
    """Only the account fields worth debugging reach a download."""

    async def _download(self, hass: HomeAssistant, entry, mock_api, account) -> dict:
        api, printer = mock_api
        api.get_user_info = AsyncMock(return_value={"code": 1, "msg": "ok", "data": account})
        api.list_my_printers = AsyncMock(return_value={"data": [{"id": PRINTER_ID}]})
        api.list_all_projects = AsyncMock(return_value={"data": []})
        api.printer_info_for_id = AsyncMock(return_value=printer)
        await _setup(hass, entry)
        api.printer_info_for_id = AsyncMock(return_value={"data": {"id": PRINTER_ID}})
        return await async_get_config_entry_diagnostics(hass, entry)

    async def test_a_full_record_keeps_six_fields(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        result = await self._download(hass, mock_entry, mock_api, dict(FULL_ACCOUNT))

        assert result["user_info"] == {"code": 1, "msg": "ok", "data": KEPT}
        dumped = json.dumps(result)
        for key in set(FULL_ACCOUNT) - set(KEPT) - {"id", "user_id", "total"}:
            assert f'"{key}"' not in dumped, key
        for value in (
            "1971-02-03",
            "1797875011",
            "4242",
            "5151",
            "61.61",
            "1751135425",
            "nickname-zz",
            "nino@example.com",
            "198.51.100.7",
            "message-key-zz",
            "+447700900123",
            "avatar.example",
            "country-zz",
            "city-zz",
            "7373",
            "8282",
            "ip-country-zz",
            JWT,
        ):
            assert value not in dumped, value

    async def test_a_field_the_cloud_adds_later_is_left_out(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        result = await self._download(hass, mock_entry, mock_api, {"user_status": 1, "real_name": "Real Name Zz"})

        assert result["user_info"]["data"] == {"user_status": 1}
        assert "real_name" not in json.dumps(result)
        assert "Real Name Zz" not in json.dumps(result)

    @pytest.mark.parametrize(
        ("user_info", "expected"),
        [
            ({"code": 1, "data": {"user_type": 2, "sex": 1}}, {"code": 1, "data": {"user_type": 2}}),
            ({"code": 1, "data": {}}, {"code": 1, "data": {}}),
            ({"code": 0, "msg": "fail", "data": None}, {"code": 0, "msg": "fail", "data": None}),
            ({"code": 1, "t": 1797875011}, {"code": 1}),
            ({"code": 1, "data": "unexpected text"}, {"code": 1, "data": "**REDACTED**"}),
            (None, None),
        ],
    )
    def test_trim_user_info(self, user_info, expected) -> None:
        assert trim_user_info(user_info) == expected
