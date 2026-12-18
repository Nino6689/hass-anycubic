"""Tests for coordinator behaviour that users feel when things go wrong.

Covers the outage-logging contract, late-arriving printers, stale device
cleanup and the token-expiry repair — all things that are hard to notice
by hand because they only happen on the unhappy path.
"""

from __future__ import annotations

import asyncio
import base64
import json
import ssl
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant

from custom_components.anycubic_cloud.const import (
    CONF_PRINTER_ID_LIST,
    CONF_USER_TOKEN,
    DOMAIN,
    TOKEN_EXPIRY_WARN_DAYS,
)
from custom_components.anycubic_cloud.coordinator import (
    AnycubicCloudDataUpdateCoordinator,
)


def _jwt_expiring_in(days: float) -> str:
    """A structurally valid JWT whose exp claim is `days` from now."""
    payload = base64.urlsafe_b64encode(json.dumps({"exp": int(time.time() + days * 86400)}).encode()).decode().rstrip("=")
    return f"eyJhbGciOiJSUzI1NiJ9.{payload}.signature"


def _coordinator(hass: HomeAssistant, token: str | None = None) -> AnycubicCloudDataUpdateCoordinator:
    """Build a coordinator without running Home Assistant's setup."""
    entry = MagicMock()
    entry.entry_id = "test_entry"
    entry.title = "Anycubic"
    entry.options = {}
    entry.data = {
        CONF_USER_TOKEN: token or _jwt_expiring_in(90),
        CONF_PRINTER_ID_LIST: [1],
    }
    return AnycubicCloudDataUpdateCoordinator(hass, entry)


class TestOutageLogging:
    """The rule is: log the transition, not every failed poll."""

    def test_logs_once_then_stays_quiet(self, hass: HomeAssistant, caplog) -> None:
        coordinator = _coordinator(hass)

        for _ in range(5):
            coordinator._note_connection_lost(Exception("cloud down"))

        warnings = [r for r in caplog.records if r.levelname == "WARNING" and "Lost connection" in r.message]
        assert len(warnings) == 1, "an outage should be logged once, not on every poll"
        assert coordinator._failed_updates == 5, "failures must still be counted"

    def test_logs_recovery_after_an_outage(self, hass: HomeAssistant) -> None:
        coordinator = _coordinator(hass)
        coordinator._note_connection_lost(Exception("cloud down"))
        assert coordinator._connection_lost_logged is True

        # A later success resets the flag so the next outage is logged again.
        coordinator._connection_lost_logged = False
        coordinator._note_connection_lost(Exception("cloud down again"))
        assert coordinator._connection_lost_logged is True


class TestTokenExpiryRepair:
    """Tokens are 90-day JWTs and cannot be refreshed, so warn in advance."""

    @pytest.mark.parametrize(
        ("days_left", "expect_issue"),
        [(90, False), (TOKEN_EXPIRY_WARN_DAYS + 1, False), (TOKEN_EXPIRY_WARN_DAYS - 1, True), (-1, True)],
    )
    def test_issue_raised_only_near_expiry(self, hass: HomeAssistant, days_left: float, expect_issue: bool) -> None:
        coordinator = _coordinator(hass, token=_jwt_expiring_in(days_left))

        with (
            patch("custom_components.anycubic_cloud.coordinator.ir.async_create_issue") as create,
            patch("custom_components.anycubic_cloud.coordinator.ir.async_delete_issue") as delete,
        ):
            coordinator._check_token_expiry()

        assert create.called is expect_issue
        assert delete.called is not expect_issue

    def test_opaque_token_is_ignored(self, hass: HomeAssistant) -> None:
        """Web tokens carry no expiry, so there is nothing to warn about."""
        coordinator = _coordinator(hass, token="a" * 238)

        with (
            patch("custom_components.anycubic_cloud.coordinator.ir.async_create_issue") as create,
            patch("custom_components.anycubic_cloud.coordinator.ir.async_delete_issue") as delete,
        ):
            coordinator._check_token_expiry()

        assert not create.called
        assert not delete.called


class TestDynamicDevices:
    """A printer that wasn't loadable at startup should appear later."""

    async def test_new_printer_is_picked_up(self, hass: HomeAssistant) -> None:
        coordinator = _coordinator(hass)
        printer = MagicMock()
        printer.name = "Kobra S1"

        api = MagicMock()
        api.printer_info_for_id = AsyncMock(return_value=printer)
        coordinator._anycubic_api = api
        coordinator._printer_device_map = {"existing": 1}

        await coordinator._async_add_new_printers()

        assert 1 in coordinator._anycubic_printers
        # Cleared so devices and entities are registered on the next refresh.
        assert coordinator._printer_device_map is None

    async def test_already_loaded_printer_is_not_refetched(self, hass: HomeAssistant) -> None:
        coordinator = _coordinator(hass)
        coordinator._anycubic_printers = {1: MagicMock()}

        api = MagicMock()
        api.printer_info_for_id = AsyncMock()
        coordinator._anycubic_api = api

        await coordinator._async_add_new_printers()

        api.printer_info_for_id.assert_not_called()

    async def test_failure_to_load_is_retried_not_fatal(self, hass: HomeAssistant) -> None:
        """An offline printer must not break the refresh; it retries later."""
        coordinator = _coordinator(hass)

        api = MagicMock()
        api.printer_info_for_id = AsyncMock(side_effect=Exception("printer offline"))
        coordinator._anycubic_api = api

        await coordinator._async_add_new_printers()

        assert coordinator._anycubic_printers == {}


def _registry_of_shared_devices() -> MagicMock:
    """A device registry as it was before Home Assistant 2026.8.

    A device there has no single owning entry, so one this entry no longer
    has is detached from it rather than removed. The registry of 2026.8 on
    is covered in test_device_registry_compat.
    """
    dev_reg = MagicMock()
    dev_reg.async_get = MagicMock(side_effect=lambda device_id: SimpleNamespace(id=device_id))
    return dev_reg


class TestStaleDevices:
    """Deselected printers shouldn't leave orphaned devices behind."""

    def test_removes_only_devices_that_are_gone(self, hass: HomeAssistant) -> None:
        coordinator = _coordinator(hass)
        coordinator._printer_device_map = {"printer_dev": 1}

        current = MagicMock(id="printer_dev", via_device_id=None, name="Kobra S1")
        accessory = MagicMock(id="ace_dev", via_device_id="printer_dev", name="ACE Pro")
        orphan = MagicMock(id="old_dev", via_device_id=None, name="Old Printer")

        dev_reg = _registry_of_shared_devices()
        with patch(
            "custom_components.anycubic_cloud.coordinator.dr.async_entries_for_config_entry",
            return_value=[current, accessory, orphan],
        ):
            coordinator._remove_stale_devices(dev_reg)

        removed = [call.args[0] for call in dev_reg.async_update_device.call_args_list]
        assert removed == ["old_dev"], "only the orphaned printer should be removed"

    def test_accessory_of_a_removed_printer_is_dropped(self, hass: HomeAssistant) -> None:
        coordinator = _coordinator(hass)
        coordinator._printer_device_map = {}

        accessory = MagicMock(id="ace_dev", via_device_id="gone_printer", name="ACE Pro")

        dev_reg = _registry_of_shared_devices()
        with patch(
            "custom_components.anycubic_cloud.coordinator.dr.async_entries_for_config_entry",
            return_value=[accessory],
        ):
            coordinator._remove_stale_devices(dev_reg)

        assert dev_reg.async_update_device.called


async def test_domain_constant_is_stable() -> None:
    """Entity ids and storage keys hang off this; changing it would migrate badly."""
    assert DOMAIN == "anycubic_cloud"


class TestUpdateFailures:
    """What a poll does when the cloud misbehaves."""

    @pytest.fixture
    def loaded(self, hass: HomeAssistant, mock_entry, mock_api):
        async def _build():
            from helpers import setup_entry

            await setup_entry(hass, mock_entry)
            return mock_entry.runtime_data, mock_api[0], mock_api[1]

        return _build

    async def test_a_cloud_error_marks_the_update_failed(self, loaded) -> None:
        from anycubic_cloud_api import AnycubicAPIError
        from homeassistant.helpers.update_coordinator import UpdateFailed

        coordinator, api, _ = await loaded()
        api.check_api_tokens = AsyncMock(side_effect=AnycubicAPIError("cloud down"))
        coordinator._last_state_update = None

        with pytest.raises(UpdateFailed):
            await coordinator.get_anycubic_updates()

        assert coordinator._failed_updates == 1

    async def test_a_parsing_error_marks_the_update_failed(self, loaded) -> None:
        from anycubic_cloud_api import AnycubicAPIParsingError
        from homeassistant.helpers.update_coordinator import UpdateFailed

        coordinator, api, _ = await loaded()
        api.check_api_tokens = AsyncMock(side_effect=AnycubicAPIParsingError("bad payload"))

        with pytest.raises(UpdateFailed):
            await coordinator.get_anycubic_updates()

    async def test_an_unexpected_error_marks_the_update_failed(self, loaded) -> None:
        from homeassistant.helpers.update_coordinator import UpdateFailed

        coordinator, api, _ = await loaded()
        api.check_api_tokens = AsyncMock(side_effect=Exception("something odd"))

        with pytest.raises(UpdateFailed):
            await coordinator.get_anycubic_updates()

    async def test_a_rejected_token_asks_for_reauth_rather_than_retrying(self, loaded) -> None:
        """Retrying a dead token forever would never surface the real problem."""
        from homeassistant.exceptions import ConfigEntryAuthFailed

        coordinator, api, _ = await loaded()
        api.check_api_tokens = AsyncMock(return_value=False)

        with pytest.raises(ConfigEntryAuthFailed):
            await coordinator.get_anycubic_updates()

    async def test_repeated_failures_back_off(self, loaded) -> None:
        """Hammering a cloud that's already failing helps nobody."""
        from custom_components.anycubic_cloud.const import MAX_FAILED_UPDATES

        coordinator, _, _ = await loaded()
        coordinator._failed_updates = MAX_FAILED_UPDATES

        assert await coordinator.get_anycubic_updates() is False
        assert coordinator._failed_updates == 0, "the counter resets after backing off"

    async def test_a_successful_poll_clears_the_failure_count(self, loaded) -> None:
        coordinator, _, _ = await loaded()
        coordinator._failed_updates = 2

        assert await coordinator.get_anycubic_updates() is True
        assert coordinator._failed_updates == 0

    async def test_recovery_is_logged_once(self, loaded, caplog) -> None:
        coordinator, _, _ = await loaded()
        coordinator._connection_lost_logged = True

        await coordinator.get_anycubic_updates()

        assert "Reconnected" in caplog.text
        assert coordinator._connection_lost_logged is False


class TestLocalFileList:
    """Requesting the printer's file list over MQTT."""

    @pytest.fixture
    def loaded(self, hass: HomeAssistant, mock_entry, mock_api):
        async def _build():
            from helpers import setup_entry

            await setup_entry(hass, mock_entry)
            return mock_entry.runtime_data, mock_api[0], mock_api[1]

        return _build

    async def test_an_empty_reply_triggers_a_retry(self, loaded) -> None:
        """An empty list usually means the MQTT reply was lost, not that
        the printer has no files."""
        coordinator, api, printer = await loaded()
        api.mqtt_wait_for_connect = AsyncMock(return_value=True)

        with (
            patch("asyncio.sleep", AsyncMock()),
            patch.object(type(printer), "local_file_list_object", property(lambda _s: None)),
            patch.object(type(coordinator), "refresh_anycubic_mqtt_connection", AsyncMock()) as refresh,
            patch.object(type(printer), "request_local_file_list", AsyncMock()) as request,
        ):
            await coordinator._async_check_local_file_list_changed(None, printer)

        refresh.assert_awaited_once()
        request.assert_awaited_once()

    async def test_an_offline_printer_is_not_retried(self, loaded) -> None:
        coordinator, _, printer = await loaded()

        with (
            patch("asyncio.sleep", AsyncMock()),
            patch.object(type(printer), "printer_online", property(lambda _s: False)),
            patch.object(type(coordinator), "refresh_anycubic_mqtt_connection", AsyncMock()) as refresh,
        ):
            await coordinator._async_check_local_file_list_changed(None, printer)

        refresh.assert_not_awaited()

    async def test_a_check_already_running_is_not_duplicated(self, loaded) -> None:
        coordinator, _, printer = await loaded()

        async with coordinator._mqtt_file_list_check_lock:
            with patch.object(type(coordinator), "refresh_anycubic_mqtt_connection", AsyncMock()) as refresh:
                await coordinator._async_check_local_file_list_changed(None, printer)

        refresh.assert_not_awaited()

    async def test_a_populated_reply_needs_no_retry(self, loaded) -> None:
        coordinator, _, printer = await loaded()

        with (
            patch("asyncio.sleep", AsyncMock()),
            patch.object(
                type(printer),
                "local_file_list_object",
                property(lambda _s: [{"name": "model.gcode"}]),
            ),
            patch.object(type(coordinator), "refresh_anycubic_mqtt_connection", AsyncMock()) as refresh,
        ):
            await coordinator._async_check_local_file_list_changed(None, printer)

        refresh.assert_not_awaited()


class TestMqttFailureIsVisible:
    """A connect that raises must say so, and must not disable MQTT forever.

    The executor future was stored and never inspected, so a TLS handshake
    failure, a refused port or a cert the local OpenSSL declines to load all
    vanished without trace -- and because the failed future stayed non-None,
    the "start MQTT" guard never fired again. One failure disabled MQTT for
    the life of the entry, with the manual switch and the refresh button both
    silently doing nothing. That was reported from the field (issue #13) as
    "no MQTT-related messages appear in the logs at all".
    """

    @pytest.fixture
    def loaded(self, hass: HomeAssistant, mock_entry, mock_api):
        async def _build():
            from helpers import setup_entry

            await setup_entry(hass, mock_entry)
            return mock_entry.runtime_data, mock_api[0]

        return _build

    async def test_the_failure_is_logged_with_the_address(self, loaded, caplog) -> None:
        coordinator, api = await loaded()
        api.endpoints.mqtt_host = "mqtt.anycubicloud.com"
        api.endpoints.mqtt_port = 8883

        failed: asyncio.Future = asyncio.get_running_loop().create_future()
        failed.set_exception(ssl.SSLError("handshake failure"))
        coordinator._mqtt_task = failed
        coordinator._mqtt_task_finished(failed)

        assert coordinator._mqtt_last_error is not None
        # The address belongs in the message: a wrong host or port is
        # otherwise indistinguishable from the service being down.
        assert "mqtt.anycubicloud.com:8883" in coordinator._mqtt_last_error
        assert "SSLError" in coordinator._mqtt_last_error
        assert "Anycubic MQTT connection failed" in caplog.text

    async def test_a_failure_does_not_disable_mqtt_forever(self, loaded) -> None:
        coordinator, api = await loaded()
        failed: asyncio.Future = asyncio.get_running_loop().create_future()
        failed.set_exception(OSError("connection refused"))
        coordinator._mqtt_task = failed

        coordinator._mqtt_task_finished(failed)

        # Cleared, so the "start MQTT" guard can fire again. Left set, the
        # integration would never retry for the life of the entry.
        assert coordinator._mqtt_task is None

    async def test_the_error_reaches_diagnostics(self, loaded) -> None:
        coordinator, api = await loaded()
        failed: asyncio.Future = asyncio.get_running_loop().create_future()
        failed.set_exception(ssl.SSLError("bad handshake"))
        coordinator._mqtt_task = failed
        coordinator._mqtt_task_finished(failed)

        # Alongside mqtt_connection_active, which is coordinator-wide and
        # already lives in the per-printer dict.
        printer = next(iter(coordinator.printers.values()))
        built = coordinator._build_printer_dict(printer)
        assert "SSLError" in str(built["states"]["mqtt_last_error"])
        # And on the sensor itself, so "off" carries its own reason.
        assert "SSLError" in str(built["attributes"]["mqtt_connection_active"]["last_error"])

    async def test_refresh_works_when_mqtt_never_started(self, loaded) -> None:
        """The button is pressed precisely when MQTT is not running, and it
        used to return early in exactly that case."""
        coordinator, api = await loaded()
        api.mqtt_is_started = False
        coordinator._mqtt_last_refresh = None
        coordinator._mqtt_task = MagicMock()

        with patch.object(type(coordinator), "_check_anycubic_mqtt_connection", AsyncMock()) as check:
            await coordinator.refresh_anycubic_mqtt_connection()

        check.assert_awaited_once()
        assert coordinator._mqtt_task is None


class TestUnexpectedSetupErrorIsNotAnAuthFailure:
    """A healthy integration wearing a red "Reconfigure" badge.

    Any unclassified exception during setup -- a DNS blip, a timeout, a
    KeyError in a parser -- used to be re-raised as ConfigEntryAuthFailed.
    That opens a re-auth flow, and Home Assistant keeps showing it even after
    the very next retry succeeds and the entry loads: the entry reads
    `loaded`, the sensors update, and the Integrations page still nags for a
    token nobody needs. NotReady retries with backoff and clears itself.
    """

    async def test_an_unknown_error_becomes_not_ready(self, hass, mock_entry, mock_api) -> None:
        from homeassistant.config_entries import ConfigEntryState

        api, _printer = mock_api
        # Something the classifier has never heard of, thrown mid-setup from a
        # call with no handler of its own -- printer_info_for_id already maps
        # its failures to NotReady, so it would not reach the outer classifier.
        api.check_api_tokens = AsyncMock(side_effect=KeyError("machine_type"))

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)

        assert mock_entry.state is ConfigEntryState.SETUP_RETRY, mock_entry.state
        # And crucially: no re-auth flow was opened for it.
        flows = [
            f
            for f in hass.config_entries.flow.async_progress()
            if f["handler"] == "anycubic_cloud" and f["context"].get("source") == "reauth"
        ]
        assert flows == []


class TestRevokedStoredTokensDoNotBlockReauth:
    """Re-authentication that could never take effect.

    Setup layers the refreshed tokens out of storage on top of the one held on
    the config entry, so a restart keeps working after the cloud rotates them.
    But Anycubic revokes a session whenever the account signs in elsewhere --
    the slicer, the phone app -- and the stored pair is then dead. It was
    loaded again on every retry, including immediately after a successful
    re-auth, so a freshly pasted, provably good token was overwritten by the
    dead one before it was ever used. The entry stayed "Authentication failed"
    with working credentials inside it, and the only way out was deleting it
    and losing every entity id.
    """

    async def test_a_good_entry_token_rescues_a_dead_stored_one(self, hass, mock_entry, mock_api, hass_storage) -> None:
        from homeassistant.config_entries import ConfigEntryState

        from custom_components.anycubic_cloud.const import STORAGE_KEY, STORAGE_VERSION

        api, _printer = mock_api
        hass_storage[f"{STORAGE_KEY}.{mock_entry.entry_id}"] = {
            "version": STORAGE_VERSION,
            "data": {"auth_token": "revoked", "auth_access_token": "revoked-too"},
        }
        # Stored tokens refused; the entry's own token is still good. Written
        # as a counter rather than a side_effect list because the coordinator
        # goes on checking the tokens after setup, and a list runs out.
        calls = {"n": 0}

        async def _check():
            calls["n"] += 1
            return calls["n"] > 1

        api.check_api_tokens = AsyncMock(side_effect=_check)

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)

        assert mock_entry.state is ConfigEntryState.LOADED, mock_entry.state
        # The retry re-armed the client from the entry, not from storage.
        assert api.set_authentication.call_count == 2
        assert api.set_authentication.call_args.kwargs["auth_token"] == mock_entry.data[CONF_USER_TOKEN]

    async def test_a_bad_entry_token_still_fails(self, hass, mock_entry, mock_api, hass_storage) -> None:
        """The retry must not turn a genuinely dead account into a success."""
        from homeassistant.config_entries import ConfigEntryState

        from custom_components.anycubic_cloud.const import STORAGE_KEY, STORAGE_VERSION

        api, _printer = mock_api
        hass_storage[f"{STORAGE_KEY}.{mock_entry.entry_id}"] = {
            "version": STORAGE_VERSION,
            "data": {"auth_token": "revoked", "auth_access_token": "revoked-too"},
        }
        api.check_api_tokens = AsyncMock(return_value=False)

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)

        assert mock_entry.state is ConfigEntryState.SETUP_ERROR, mock_entry.state


class TestAceLoadedSlotNumbering:
    """The loaded-slot sensor carries the number printed on the ACE itself.

    The cloud payload counts slots from 0 (-1 when nothing is fed), while the
    box labels its slots from 1 -- so a print running from slot 1 used to show
    up as "0", and an idle box as "-1" rather than unavailable.
    """

    @pytest.mark.parametrize(
        ("wire_value", "expected"),
        [
            (0, 1),  # first slot feeding: wire says 0, the box says 1
            (2, 3),  # last slot feeding
            (-1, None),  # nothing loaded reads unavailable, not "-1"
            (None, None),  # no answer at all stays unknown
        ],
    )
    async def test_the_sensor_shows_the_human_facing_number(self, hass, mock_entry, mock_api, wire_value, expected) -> None:
        from unittest.mock import PropertyMock

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _api, printer = mock_api

        with (
            patch.object(
                type(printer),
                "primary_multi_color_box_loaded_slot",
                PropertyMock(return_value=wire_value),
            ),
            patch.object(coordinator, "_poll_printer_capabilities", AsyncMock()),
        ):
            states = coordinator._build_printer_dict(printer)["states"]

        assert states["ace_loaded_slot"] == expected


class TestTheLastErrorReachesTheEntities:
    """Issue #21: a Kobra X owner wanted the code his printer shows on its own
    screen -- 11858 when slot 4 runs dry -- so he could automate on it.

    The first answer he got was that the printer's `code` is always 200 and a
    sensor built on it would read 200 forever. He corrected it: 200 is what it
    says while nothing is wrong. These pin the corrected behaviour at the point
    the entities actually read from.
    """

    async def test_a_healthy_printer_reports_no_error(self, hass, mock_entry, mock_api) -> None:
        from unittest.mock import PropertyMock

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _api, printer = mock_api

        with (
            patch.object(type(printer), "latest_error_code", PropertyMock(return_value=None)),
            patch.object(
                type(printer),
                "latest_error_description",
                PropertyMock(return_value=None),
            ),
            patch.object(coordinator, "_poll_printer_capabilities", AsyncMock()),
        ):
            states = coordinator._build_printer_dict(printer)["states"]

        assert states["last_error_code"] is None
        assert states["last_error"] is None

    async def test_a_fault_is_carried_with_anycubics_wording(self, hass, mock_entry, mock_api) -> None:
        from unittest.mock import PropertyMock

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _api, printer = mock_api

        with (
            patch.object(type(printer), "latest_error_code", PropertyMock(return_value=10107)),
            patch.object(
                type(printer),
                "latest_error_description",
                PropertyMock(return_value="Filament broken"),
            ),
            patch.object(coordinator, "_poll_printer_capabilities", AsyncMock()),
        ):
            states = coordinator._build_printer_dict(printer)["states"]

        assert states["last_error_code"] == 10107
        assert states["last_error"] == "Filament broken"

    async def test_a_code_anycubic_never_published_still_arrives(self, hass, mock_entry, mock_api) -> None:
        """11858 is the reporter's own code and is not on the wiki. It has to
        reach him as a number he can look up, not be swallowed."""
        from unittest.mock import PropertyMock

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _api, printer = mock_api

        with (
            patch.object(type(printer), "latest_error_code", PropertyMock(return_value=11858)),
            patch.object(
                type(printer),
                "latest_error_description",
                PropertyMock(return_value="Unknown error code 11858"),
            ),
            patch.object(coordinator, "_poll_printer_capabilities", AsyncMock()),
        ):
            states = coordinator._build_printer_dict(printer)["states"]

        assert states["last_error_code"] == 11858
        assert states["last_error"] == "Unknown error code 11858"


class TestAnUnreadablePayloadIsNotBlamedOnLanMode:
    """Issue #28, the half that sent the reporter looking in the wrong place.

    Firmware 2.0.1.9 began sending a field this integration could not read.
    The failure was reported as "The Anycubic cloud does not have this
    printer. If it is in LAN Mode, that is expected..." with the real
    TypeError in parentheses at the very end -- so a user whose printer was
    sitting in their account exactly where it should be went hunting through
    LAN Mode options for a fault that was never there.

    The LAN Mode wording is good advice about a real situation. It just has to
    be given for that situation and not for this one.
    """

    async def _reason_for(self, hass, mock_entry, mock_api, error) -> str:
        from unittest.mock import AsyncMock

        from helpers import setup_entry

        api, _printer = mock_api
        api.printer_info_for_id = AsyncMock(side_effect=error)

        await setup_entry(hass, mock_entry)

        return str(mock_entry.reason or "")

    @pytest.mark.parametrize(
        "error",
        [
            TypeError("int() argument must be a string, a bytes-like object or a real number, not 'NoneType'"),
            KeyError("external_shelves"),
            ValueError("bad payload"),
            AttributeError("'NoneType' object has no attribute 'get'"),
        ],
    )
    async def test_a_parse_fault_is_not_given_the_lan_mode_advice(self, hass, mock_entry, mock_api, error) -> None:
        """Checked by which message was used, not by grepping for a phrase.

        The new wording names LAN Mode in order to rule it out, so searching
        for those two words finds the honest message as well as the wrong
        one. What must not appear is the claim itself.
        """
        from custom_components.anycubic_cloud.coordinator import (
            PRINTER_NOT_IN_CLOUD,
            PRINTER_NOT_UNDERSTOOD,
        )

        reason = await self._reason_for(hass, mock_entry, mock_api, error)
        claim = PRINTER_NOT_IN_CLOUD.split("({})")[0].strip()

        assert claim not in reason, reason
        assert PRINTER_NOT_UNDERSTOOD.split("({})")[0].strip() in reason, reason

    async def test_the_reported_typeerror_says_it_is_ours_to_fix(self, hass, mock_entry, mock_api) -> None:
        """The user should not be told to check an account that is fine."""
        reason = await self._reason_for(
            hass,
            mock_entry,
            mock_api,
            TypeError("int() argument must be a string ... not 'NoneType'"),
        )

        assert "fault in the integration" in reason
        assert "credentials" in reason
        assert "report" in reason

    async def test_a_printer_the_cloud_really_lost_still_says_lan_mode(self, hass, mock_entry, mock_api) -> None:
        """The advice must survive for the case it was written for: LAN Mode
        makes the cloud report the printer as deleted."""
        from anycubic_cloud_api.exceptions.exceptions import AnycubicAPIError

        reason = await self._reason_for(
            hass,
            mock_entry,
            mock_api,
            AnycubicAPIError("printer not exist (1007)"),
        )

        from custom_components.anycubic_cloud.coordinator import PRINTER_NOT_IN_CLOUD

        assert PRINTER_NOT_IN_CLOUD.split("({})")[0].strip() in reason, reason


class TestAnIdlePrinterHasAJobState:
    """Issue #35: job_state read unavailable on a LAN printer that was on and
    idle, because there was no job to take a state from."""

    async def _states(self, hass, mock_entry, mock_api, status, online):
        from unittest.mock import PropertyMock

        from helpers import setup_entry

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _api, printer = mock_api

        with (
            patch.object(type(printer), "latest_project_print_status", PropertyMock(return_value=status)),
            patch.object(type(printer), "printer_online", PropertyMock(return_value=online)),
            patch.object(coordinator, "_poll_printer_capabilities", AsyncMock()),
        ):
            return coordinator._build_printer_dict(printer)["states"]

    async def test_no_job_on_a_reachable_printer_reads_idle(self, hass, mock_entry, mock_api) -> None:
        states = await self._states(hass, mock_entry, mock_api, None, True)

        assert states["job_state"] == "idle"

    async def test_a_job_keeps_its_own_state(self, hass, mock_entry, mock_api) -> None:
        states = await self._states(hass, mock_entry, mock_api, "printing", True)

        assert states["job_state"] == "printing"

    async def test_an_offline_printer_has_no_job_state(self, hass, mock_entry, mock_api) -> None:
        """Off is not idle: the sensor should go unavailable, not claim idle."""
        states = await self._states(hass, mock_entry, mock_api, None, False)

        assert states["job_state"] is None


class TestTheSecondAceKnowsItsModel:
    """#39: two identical ACE Pro units showed as "ACE Pro" and plain "ACE",
    because only the first unit's attributes carried its box info."""

    async def test_the_second_unit_carries_its_box_info(self, hass, mock_entry, mock_api) -> None:
        from unittest.mock import PropertyMock

        from helpers import PRINTER_ID, setup_entry

        from custom_components.anycubic_cloud.helpers import build_ace_device_info, device_info_fields

        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        _api, printer = mock_api
        from anycubic_cloud_api.data_models.printer_properties import (
            AnycubicMultiColorBox,
        )

        box = AnycubicMultiColorBox.from_json(
            {"id": 1, "status": 1, "model_id": 40001, "auto_feed": 0, "loaded_slot": -1, "temp": 25, "slots": []}
        )

        with (
            patch.object(type(printer), "secondary_multi_color_box", PropertyMock(return_value=box)),
            patch.object(coordinator, "_poll_printer_capabilities", AsyncMock()),
        ):
            printer_dict = coordinator._build_printer_dict(printer)

        assert printer_dict["attributes"]["secondary_ace_spools"]["box_info"]["model_id"] == 40001

        data = {"printers": {PRINTER_ID: printer_dict}, "user_info": {"id": 1}}
        assert device_info_fields(build_ace_device_info(data, PRINTER_ID, secondary=True))["model"] == "ACE Pro"
