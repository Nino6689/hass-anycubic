"""Base entity, device info and the pending-entity rule (BEHAVIOUR §1.7)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
import dataclasses
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, FEEDER_MODEL, FEEDER_NAME_SUFFIX, MANUFACTURER
from .coordinator import AnycubicCoordinator, AnycubicRuntime
from .identity import ace_identifier, printer_identifier
from .model import MATERIAL_FILAMENT, MATERIAL_RESIN

if TYPE_CHECKING:
    from homeassistant.helpers.entity import Entity
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from .model import Printer


# Entities 2.x put on an ACE that belong to the printer (Beta 4, D23). Their
# unique ids stay; the registry entry moves to the printer's device.
MOVED_TO_PRINTER: tuple[tuple[str, str], ...] = (("sensor", "box_fan_level"),)


# A TypedDict up to Home Assistant 2026.11, a dataclass from 2026.12 (D40):
# typed loosely so one source serves both.
_DEVICE_INFO: Any = DeviceInfo


def device_info_fields(kind: Any = _DEVICE_INFO) -> frozenset[str]:
    """The fields a device info takes on the running Home Assistant (D40).

    A dataclass's fields from 2026.12, whose TypedDict key attributes are
    reported as deprecated when read; the TypedDict's keys before that.
    """
    if dataclasses.is_dataclass(kind):
        return frozenset(field.name for field in dataclasses.fields(kind))
    return frozenset(kind.__required_keys__ | kind.__optional_keys__)


# Current Home Assistant links a device to its parent by the parent's registry
# id and reports the older ``via_device`` identifier form as deprecated; the
# oldest supported versions have only the identifier form.
VIA_DEVICE_ID = "via_device_id" in device_info_fields()


class Kind(StrEnum):
    """When a descriptor's entity exists (COMPAT §3 "Type")."""

    PRINTER = "printer"
    FDM = "fdm"
    LCD = "lcd"
    ACE1 = "ace1"
    ACE2 = "ace2"


class Device(StrEnum):
    """Which device an entity sits on."""

    PRINTER = "printer"
    ACE1 = "ace1"
    ACE2 = "ace2"


@dataclass(frozen=True, kw_only=True)
class AnycubicEntityDescription(EntityDescription):
    """Common description fields. ``translation_key`` is always the key."""

    kind: Kind = Kind.PRINTER
    device: Device = Device.PRINTER
    preset: int | None = None
    """Drying preset number for the preset buttons (``dry1``/``dry2``)."""
    cloud_only: bool = False
    """Created only on entries with an Anycubic account (DECISIONS round 2,
    Q8: never on LAN-only entries)."""
    lan_only: bool = False
    """Created only for printers with a LAN Mode address (Beta 3, D18)."""
    ready_fn: Callable[[Printer], bool] | None = None
    """Kept pending until this holds, e.g. a sensor created on its first
    non-zero reading (Beta 4, D21-D23)."""
    entry_ready_fn: Callable[[AnycubicCoordinator], bool] | None = None
    """As ``ready_fn``, for what the entry rather than the printer knows,
    e.g. the electricity of a job (Beta 6, D31)."""


def device_fields(coordinator: AnycubicCoordinator, device: Device) -> dict[str, Any]:
    """Device registry fields of the printer or one of its ACE units (COMPAT §2).

    A plain mapping, so the same fields build a device info and register a
    device without treating a device info as a mapping (D40).
    """
    printer = coordinator.printer
    entry = coordinator.config_entry
    identity = printer.identity
    printer_id = identity.printer_id
    if device is Device.PRINTER:
        fields: dict[str, Any] = {
            "identifiers": {printer_identifier(entry, printer_id)},
            "manufacturer": MANUFACTURER,
            "model": identity.model_name,
            "name": identity.name,
            "sw_version": printer.firmware_version,
            "serial_number": str(printer_id),
        }
        if identity.connection_mac:
            fields["connections"] = {(CONNECTION_NETWORK_MAC, identity.connection_mac)}
        return fields
    box = 0 if device is Device.ACE1 else 1
    model = printer.ace_model(box)
    if printer.names_feeder_box:
        # Kobra X: the first box is its own feeder, also when it is the only
        # one, and the ACE behind it is named by its model alone (Beta 6,
        # D30; Beta 15, D48). The identifiers stay.
        if box == 0:
            model = FEEDER_MODEL
            name = f"{identity.name} {FEEDER_NAME_SUFFIX}"
        else:
            name = f"{identity.name} {model}"
    elif box == 0:
        name = f"{identity.name} {model}"
    else:
        name = f"{identity.name} {model} 2"
    fields = {
        "identifiers": {ace_identifier(entry, printer_id, box)},
        "manufacturer": MANUFACTURER,
        "model": model,
        "name": name,
    }
    if not VIA_DEVICE_ID:
        fields["via_device"] = printer_identifier(entry, printer_id)
    elif coordinator.printer_device_id is not None:
        fields["via_device_id"] = coordinator.printer_device_id
    return fields


def device_info(coordinator: AnycubicCoordinator, device: Device) -> DeviceInfo:
    """The device info of the printer or one of its ACE units, built whole."""
    info: DeviceInfo = _DEVICE_INFO(**device_fields(coordinator, device))
    return info


@callback
def async_register_printer_device(coordinator: AnycubicCoordinator) -> None:
    """Register the printer's device, the parent its ACE units link to."""
    device = dr.async_get(coordinator.hass).async_get_or_create(
        config_entry_id=coordinator.config_entry.entry_id,
        **device_fields(coordinator, Device.PRINTER),
    )
    coordinator.printer_device_id = device.id
    entities = er.async_get(coordinator.hass)
    mac = coordinator.printer.identity.mac
    for platform, key in MOVED_TO_PRINTER:
        entity_id = entities.async_get_entity_id(platform, DOMAIN, f"{mac}-{key}")
        item = entities.async_get(entity_id) if entity_id is not None else None
        if item is not None and item.device_id != device.id:
            entities.async_update_entity(item.entity_id, device_id=device.id)


class AnycubicEntity(CoordinatorEntity[AnycubicCoordinator]):
    """An entity of one printer. Unique id ``<MAC>-<key>`` (COMPAT §3)."""

    _attr_has_entity_name = True
    entity_description: AnycubicEntityDescription

    def __init__(
        self,
        coordinator: AnycubicCoordinator,
        description: AnycubicEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        printer = coordinator.printer
        self._attr_unique_id = f"{printer.identity.mac}-{description.key}"
        # The frontend finds entities by translation key (FRONTEND §3.3). The
        # English names are COMPAT's "Name (en)" (DECISIONS round 2, Q9.1).
        self._attr_translation_key = description.key
        self._attr_device_info = device_info(coordinator, description.device)

    @property
    def printer(self) -> Printer:
        return self.coordinator.printer


def description_ready(
    coordinator: AnycubicCoordinator, description: AnycubicEntityDescription
) -> bool | None:
    """``True`` to create now, ``False`` to wait, ``None`` to drop for good."""
    if not coordinator.has_printer:
        return False
    if description.cloud_only and coordinator.runtime.cloud is None:
        return None
    if description.lan_only and coordinator.link is None:
        return None
    printer = coordinator.printer
    kind = description.kind
    if kind in (Kind.FDM, Kind.LCD):
        material = printer.identity.material_type
        if material is None:
            return False  # G14: kept pending until the material is known
        wanted = MATERIAL_FILAMENT if kind is Kind.FDM else MATERIAL_RESIN
        if material != wanted:
            return None
    if kind in (Kind.ACE1, Kind.ACE2):
        # B1 (#41): kept pending until the ACE reports, never dropped.
        needed = 1 if kind is Kind.ACE1 else 2
        if not printer.supports_ace or printer.ace_count < needed:
            return False
        if (
            description.preset is not None
            and coordinator.drying_preset(description.preset) is None
        ):
            return False
    if description.entry_ready_fn is not None and not description.entry_ready_fn(
        coordinator
    ):
        return False
    return description.ready_fn is None or description.ready_fn(printer)


def async_add_when_ready[D: AnycubicEntityDescription](
    runtime: AnycubicRuntime,
    descriptions: Iterable[D],
    factory: Callable[[AnycubicCoordinator, D], Entity],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add each printer's entities once their existence rule holds.

    Re-checked on every update of that printer (BEHAVIOUR §1.7).
    """
    wanted = tuple(descriptions)
    entry = runtime.entry

    @callback
    def _track(coordinator: AnycubicCoordinator) -> None:
        pending: list[D] = list(wanted)

        @callback
        def _check() -> None:
            ready: list[Entity] = []
            for description in list(pending):
                verdict = description_ready(coordinator, description)
                if verdict is False:
                    continue
                pending.remove(description)
                if verdict:
                    ready.append(factory(coordinator, description))
            if ready:
                async_add_entities(ready)

        _check()
        if pending:
            entry.async_on_unload(coordinator.async_add_listener(_check))

    for coordinator in list(runtime.coordinators.values()):
        _track(coordinator)


def attrs_or_none(value: dict[str, Any] | None) -> dict[str, Any] | None:
    return value if value else None
