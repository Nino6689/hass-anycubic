"""The device registry as it is from Home Assistant 2026.8, and as it was (#54).

2026.12 logs four things this integration did as deprecated: unpacking a
device info, naming an ACE's printer by identifier, looking a device up by
MAC across every config entry, and detaching a device from an entry. Each
has a replacement the oldest supported release does not have, so each asks
which registry it is talking to.

The suite runs on whichever Home Assistant is installed. The other shape is
modelled here by hand, so both are held either way.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from helpers import PRINTER_ID, setup_entry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.anycubic_cloud import helpers
from custom_components.anycubic_cloud.const import DOMAIN
from custom_components.anycubic_cloud.helpers import (
    build_ace_device_info,
    build_printer_device_info,
    device_info_fields,
    mac_is_on_a_device_of,
    remove_device_from_entry,
)

MAC = "aa:bb:cc:dd:ee:ff"
DATA = {
    "user_info": {"id": 999},
    "printers": {
        PRINTER_ID: {
            "states": {
                "id": PRINTER_ID,
                "name": "Kobra",
                "machine_name": "Anycubic Kobra 4",
                "machine_mac": MAC,
                "fw_version": "1.2.1.3",
                "multi_color_box_fw_version": "1.1.37",
                "secondary_multi_color_box_fw_version": "1.1.37",
            },
            "attributes": {},
        }
    },
}


def _field(info, name):
    """A device info's field, whether it is a dict or a dataclass."""
    return device_info_fields(info).get(name)


class TestADeviceInfosFields:
    def test_a_dict_is_its_own_fields(self) -> None:
        assert device_info_fields({"name": "Kobra", "model": "K4"}) == {"name": "Kobra", "model": "K4"}

    def test_a_dataclass_gives_only_what_was_set(self) -> None:
        """Not unpacked: that is the first of the deprecations."""
        info = MagicMock()
        info.as_dict = MagicMock(return_value={"name": "Kobra"})
        info.keys = MagicMock(side_effect=AssertionError("unpacked as a mapping"))

        assert device_info_fields(info) == {"name": "Kobra"}

    def test_the_printers_info_goes_to_the_registry_by_name(self, hass: HomeAssistant) -> None:
        entry = MockConfigEntry(domain=DOMAIN)
        entry.add_to_hass(hass)

        device = dr.async_get(hass).async_get_or_create(
            config_entry_id=entry.entry_id,
            **device_info_fields(build_printer_device_info(DATA, PRINTER_ID)),
        )

        assert device.name == "Kobra"
        assert (DOMAIN, f"999-{PRINTER_ID}") in device.identifiers
        assert (dr.CONNECTION_NETWORK_MAC, MAC) in device.connections


class _DataclassDeviceInfo:
    """A device info of 2026.8 on: fields by ``as_dict``, and not a mapping."""

    def __init__(self, fields: dict) -> None:
        self._fields = fields

    def as_dict(self) -> dict:
        return dict(self._fields)


class TestThePrinterIsRegisteredFromADataclass:
    async def test_the_coordinator_never_unpacks_it(self, hass: HomeAssistant, mock_entry, mock_api) -> None:
        """Unpacking one is the deprecation; this stand-in cannot be unpacked."""
        from custom_components.anycubic_cloud import coordinator as coordinator_module

        real = coordinator_module.build_printer_device_info

        def as_a_dataclass(*args, **kwargs):
            return _DataclassDeviceInfo(helpers.device_info_fields(real(*args, **kwargs)))

        with patch.object(coordinator_module, "build_printer_device_info", side_effect=as_a_dataclass):
            await setup_entry(hass, mock_entry)

        printer_device_id = mock_entry.runtime_data.device_id_for_printer(PRINTER_ID)
        assert printer_device_id is not None
        assert dr.async_get(hass).async_get(printer_device_id).manufacturer == "Anycubic"


class TestAnAceNamesItsPrinter:
    def test_by_id_where_home_assistant_takes_one(self, monkeypatch) -> None:
        monkeypatch.setattr(helpers, "VIA_DEVICE_ID_SUPPORTED", True)

        info = build_ace_device_info(DATA, PRINTER_ID, via_device_id="printer-device")

        assert _field(info, "via_device_id") == "printer-device"
        # Both at once is an error from 2026.8.
        assert _field(info, "via_device") is None

    def test_by_identifier_on_an_older_home_assistant(self, monkeypatch) -> None:
        monkeypatch.setattr(helpers, "VIA_DEVICE_ID_SUPPORTED", False)

        info = build_ace_device_info(DATA, PRINTER_ID, via_device_id="printer-device")

        assert _field(info, "via_device") == (DOMAIN, f"999-{PRINTER_ID}")
        assert _field(info, "via_device_id") is None

    @pytest.mark.parametrize("unknown", [None, ""])
    def test_by_identifier_while_the_printers_device_is_not_known(self, monkeypatch, unknown) -> None:
        monkeypatch.setattr(helpers, "VIA_DEVICE_ID_SUPPORTED", True)

        info = build_ace_device_info(DATA, PRINTER_ID, via_device_id=unknown)

        assert _field(info, "via_device") == (DOMAIN, f"999-{PRINTER_ID}")
        assert _field(info, "via_device_id") is None

    def test_the_second_unit_names_the_same_printer(self, monkeypatch) -> None:
        monkeypatch.setattr(helpers, "VIA_DEVICE_ID_SUPPORTED", True)

        info = build_ace_device_info(DATA, PRINTER_ID, secondary=True, via_device_id="printer-device")

        assert _field(info, "via_device_id") == "printer-device"
        assert _field(info, "identifiers") == {(DOMAIN, f"999-{PRINTER_ID}-ace1")}

    def test_the_flag_follows_the_installed_home_assistant(self) -> None:
        assert helpers.VIA_DEVICE_ID_SUPPORTED is ("via_device_id" in getattr(dr.DeviceInfo, "__annotations__", {}))

    async def test_the_printers_device_id_is_known_once_it_is_registered(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        await setup_entry(hass, mock_entry)
        coordinator = mock_entry.runtime_data
        registry = dr.async_get(hass)
        printer_device = next(
            device
            for device in dr.async_entries_for_config_entry(registry, mock_entry.entry_id)
            if device.via_device_id is None
        )

        assert coordinator.device_id_for_printer(PRINTER_ID) == printer_device.id
        assert coordinator.device_id_for_printer(str(PRINTER_ID)) == printer_device.id
        assert coordinator.device_id_for_printer(1) is None

    async def test_both_units_hang_off_the_printer(self, hass: HomeAssistant, mock_entry, mock_api_two_ace) -> None:
        await setup_entry(hass, mock_entry)
        registry = dr.async_get(hass)
        devices = dr.async_entries_for_config_entry(registry, mock_entry.entry_id)
        printer_id = mock_entry.runtime_data.device_id_for_printer(PRINTER_ID)

        accessories = [device for device in devices if device.id != printer_id]

        assert len(accessories) == 2
        assert {device.via_device_id for device in accessories} == {printer_id}

    async def test_every_ace_entity_passes_the_printers_device_id_on(
        self, hass: HomeAssistant, mock_entry, mock_api_two_ace
    ) -> None:
        """Without it an ACE falls back to the identifier, which is deprecated."""
        from custom_components.anycubic_cloud import entity as entity_module

        asked: list[tuple[bool, str | None]] = []
        real = entity_module.build_ace_device_info

        def recording(*args, **kwargs):
            asked.append((bool(kwargs.get("secondary")), kwargs.get("via_device_id")))
            return real(*args, **kwargs)

        with patch.object(entity_module, "build_ace_device_info", side_effect=recording):
            await setup_entry(hass, mock_entry)

        printer_device_id = mock_entry.runtime_data.device_id_for_printer(PRINTER_ID)
        assert printer_device_id is not None
        assert {secondary for secondary, _ in asked} == {False, True}
        assert {device_id for _, device_id in asked} == {printer_device_id}

    def test_no_printers_registered_is_no_device(self, hass: HomeAssistant) -> None:
        from test_coordinator import _coordinator

        coordinator = _coordinator(hass)
        coordinator._printer_device_map = None

        assert coordinator.device_id_for_printer(PRINTER_ID) is None


class _RegistryByEntry:
    """A registry of 2026.8 on: a connection is unique within one entry."""

    def __init__(self, owners: dict[str, str]) -> None:
        self._owners = owners
        self.asked: list[tuple[tuple[str, str], str]] = []

    def async_get_device_by_connection(self, connection, config_entry_id):
        self.asked.append((connection, config_entry_id))
        return object() if self._owners.get(config_entry_id) == connection[1] else None

    def async_get_device(self, **_):
        raise AssertionError("the deprecated lookup was used")


class TestAPrinterAlreadySetUpIsKnownByItsMac:
    def test_the_newer_registry_is_asked_entry_by_entry(self) -> None:
        registry = _RegistryByEntry({"cloud": MAC})

        assert mac_is_on_a_device_of(registry, MAC, ["lan", "cloud"]) is True
        assert registry.asked[0] == ((dr.CONNECTION_NETWORK_MAC, MAC), "lan")

    def test_a_mac_on_nobodys_device_is_new(self) -> None:
        assert mac_is_on_a_device_of(_RegistryByEntry({"cloud": "11:22:33:44:55:66"}), MAC, ["cloud"]) is False

    def test_a_mac_on_another_integrations_device_is_new(self) -> None:
        """Only this integration's entries are asked about."""
        assert mac_is_on_a_device_of(_RegistryByEntry({"someone-else": MAC}), MAC, ["cloud"]) is False

    def test_no_entries_is_new(self) -> None:
        assert mac_is_on_a_device_of(_RegistryByEntry({}), MAC, []) is False

    def test_the_installed_registry_finds_it(self, hass: HomeAssistant) -> None:
        ours = MockConfigEntry(domain=DOMAIN)
        ours.add_to_hass(hass)
        other = MockConfigEntry(domain=DOMAIN)
        other.add_to_hass(hass)
        registry = dr.async_get(hass)
        registry.async_get_or_create(
            config_entry_id=ours.entry_id,
            connections={(dr.CONNECTION_NETWORK_MAC, MAC)},
        )

        assert mac_is_on_a_device_of(registry, MAC, [ours.entry_id]) is True
        assert mac_is_on_a_device_of(registry, MAC, [other.entry_id]) is False
        assert mac_is_on_a_device_of(registry, "11:22:33:44:55:66", [ours.entry_id]) is False

    def test_an_older_registry_is_asked_the_old_way(self) -> None:
        registry = MagicMock(spec=["async_get_device"])
        registry.async_get_device.return_value = SimpleNamespace(config_entries={"cloud"})

        assert mac_is_on_a_device_of(registry, MAC, ["lan", "cloud"]) is True
        assert mac_is_on_a_device_of(registry, MAC, ["lan"]) is False
        registry.async_get_device.assert_called_with(connections={(dr.CONNECTION_NETWORK_MAC, MAC)})

    def test_an_older_registry_with_no_such_device(self) -> None:
        registry = MagicMock(spec=["async_get_device"])
        registry.async_get_device.return_value = None

        assert mac_is_on_a_device_of(registry, MAC, ["cloud"]) is False


class TestADeviceTheEntryNoLongerHas:
    def test_one_owned_by_a_single_entry_is_removed(self) -> None:
        registry = MagicMock()
        registry.async_get.return_value = SimpleNamespace(id="dev", config_entry_id="entry")

        remove_device_from_entry(registry, "dev", "entry")

        registry.async_remove_device.assert_called_once_with("dev")
        registry.async_update_device.assert_not_called()

    def test_one_that_may_be_shared_is_only_detached(self) -> None:
        registry = MagicMock()
        registry.async_get.return_value = SimpleNamespace(id="dev", config_entries={"entry", "other"})

        remove_device_from_entry(registry, "dev", "entry")

        registry.async_update_device.assert_called_once_with("dev", remove_config_entry_id="entry")
        registry.async_remove_device.assert_not_called()

    def test_one_already_gone_is_left_alone(self) -> None:
        """An accessory can go with its printer before its own turn comes."""
        registry = MagicMock()
        registry.async_get.return_value = None

        remove_device_from_entry(registry, "dev", "entry")

        registry.async_remove_device.assert_not_called()
        registry.async_update_device.assert_not_called()

    def test_the_installed_registry_lets_it_go(self, hass: HomeAssistant) -> None:
        entry = MockConfigEntry(domain=DOMAIN)
        entry.add_to_hass(hass)
        registry = dr.async_get(hass)
        device = registry.async_get_or_create(config_entry_id=entry.entry_id, identifiers={(DOMAIN, "999-1")})

        remove_device_from_entry(registry, device.id, entry.entry_id)

        assert registry.async_get(device.id) is None
        assert dr.async_entries_for_config_entry(registry, entry.entry_id) == []
