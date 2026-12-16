"""The filament ledger (COMPAT §6, BEHAVIOUR §3).

The stored document keeps the 2.x shape exactly, so a ledger written by 2.x
loads and keeps working, and one written here can be read by 2.x:

    {printers: {"<printer id>": {slots: {"0".."7": {...}}, last_job_id,
     totals: {...}, nozzle: {...}, axis_step, drying_settings?,
     feeding_slot?}},
     spools: {"<signature>": {...}},
     jobs: {"<job name>": [grams, ...]}}

Slots are keyed by their index across units, box * 4 + slot: "0".."3" are
the first ACE, "4".."7" the second (Beta 7, D36).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.helpers.storage import Store

from .const import (
    AXIS_STEPS,
    DEFAULT_AXIS_STEP,
    DEFAULT_SPOOL_WEIGHT_G,
    FORECAST_ANCHOR_MIN_PROGRESS,
    FORECAST_MIN_SPAN,
    JOB_HISTORY_SAMPLES,
    SLOT_INDEXES,
    STORE_FILAMENT,
    STORE_FILAMENT_MINOR_VERSION,
    STORE_VERSION,
)
from .filament import (
    cost,
    grams_from_length,
    history_key,
    is_abrasive,
    nozzle_wear_percent,
    remaining_grams,
    remaining_percent,
    rgb_to_hex,
    split_signature,
    spool_signature,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .model import Printer

_LOGGER = logging.getLogger(__name__)

# Delay before a changed ledger is written to disk.
_SAVE_DELAY = 5.0

type Json = dict[str, Any]


def _float(value: object, default: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return default
    return float(value)


def _float_or_none(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def _dict(parent: Json, key: str) -> Json:
    """``parent[key]`` as a dict, created (or replaced if malformed) on demand."""
    value = parent.get(key)
    if not isinstance(value, dict):
        value = parent[key] = {}
    return value


@dataclass(frozen=True, slots=True)
class Forecast:
    """Run-out forecast for the running job (BEHAVIOUR §3.6)."""

    required: float
    source: str
    shortfall: float
    runs_out_at: float
    insufficient: bool
    cost: float | None


@dataclass(slots=True)
class _Anchor:
    job_id: int | None
    length: float | None = None
    progress: float | None = None


@dataclass(slots=True)
class _RunningJob:
    """What was last seen of a job while it ran (G1, Beta 3 D16)."""

    job_id: int | None
    """The job's number when it names one (above 0); ``None`` for a LAN
    print numbered ``-1`` or unnumbered (D15)."""
    name: str | None
    length: float | None
    shares: dict[int, float] = field(default_factory=dict)
    """The cloud job's split between colours, when it has several."""
    slot_map: dict[int, int] | None = None
    """``{paint_index: slot}`` by colour and material, when the job's
    materials matched the ACE's slots one to one while it ran (Beta 6, D29)."""
    pins: dict[int, int] = field(default_factory=dict)
    """``{paint_index: slot}`` of the materials that sat on exactly one reel
    while it ran (Beta 8, D38)."""
    breakdown: tuple[tuple[object, ...], ...] = ()
    """Each material's index, colour, name and grams: the breakdown the
    mapping and pins were found for."""
    fed: dict[int, float] = field(default_factory=dict)
    """Millimetres each slot (0-based) fed while the length rose (Beta 4, D24)."""
    slot: int | None = None
    """The last loaded slot seen during the run."""
    last_fed: int | None = None
    """The slot the last rise was booked to."""
    unknown_fed: float = 0.0
    """Millimetres fed while two units each reported a slot (D36)."""

    def same_job(self, job_id: int | None) -> bool:
        """Whether a job still in progress is this one.

        Two numbers that differ are two jobs. Without a number on either
        side the run goes on: a new print only starts after this one was
        seen ending (the printer runs one job at a time).
        """
        return self.job_id is None or job_id is None or self.job_id == job_id

    def see(self, length: float | None) -> None:
        if length is not None and (self.length is None or length >= self.length):
            self.length = length

    def feed(self, length: float | None, loaded: tuple[int, ...]) -> None:
        """Book a rise in the length to the slot loaded as it is reported.

        The ledger runs on every report, and the length and the loaded slot
        arrive in different reports, so a slot reported without a rise -
        the idle slot a Kobra 4 reports as it retracts at the end of a
        print - books nothing (Beta 4, D24). Without a slot now, the last
        one seen is kept. While two units each report a loaded slot, which
        one feeds is not known: that stretch is booked to no slot (D36).
        """
        if len(loaded) > 1:
            if length is not None and length > (self.length or 0.0):
                self.unknown_fed += length - (self.length or 0.0)
            self.see(length)
            self.slot = None
            return
        slot = loaded[0] if loaded else None
        rise = 0.0 if length is None else length - (self.length or 0.0)
        target = slot if slot is not None else self.slot
        if rise > 0 and target is not None:
            self.fed[target] = self.fed.get(target, 0.0) + rise
            self.last_fed = target
        self.see(length)
        if slot is not None:
            self.slot = slot

    @property
    def fed_slot(self) -> int | None:
        """The slot that fed most of the run, if any rise was seen."""
        if not self.fed:
            return None
        return max(self.fed, key=lambda index: self.fed[index])


@dataclass(frozen=True, slots=True)
class SpoolEntry:
    """One remembered reel, for the inventory sensors (BEHAVIOUR §3.10)."""

    material: str | None
    color_hex: str | None
    sku: str | None
    remaining_g: float
    remaining_percent: float
    spool_price_per_kg: float | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "material": self.material,
            "color_hex": self.color_hex,
            "sku": self.sku,
            "remaining_g": self.remaining_g,
            "remaining_percent": self.remaining_percent,
            "spool_price_per_kg": self.spool_price_per_kg,
        }


def _breakdown(printer: Printer) -> tuple[tuple[object, ...], ...]:
    """What identifies a job's per-material breakdown (D29, D38)."""
    return tuple(
        (
            info.paint_index,
            tuple(info.paint_color) if info.paint_color is not None else None,
            info.material_type,
            info.filament_used,
        )
        for info in printer.job_paints
    )


def _split_unmapped(printer: Printer, running: _RunningJob) -> dict[int, float]:
    """A multi-colour job whose colours did not all map (Beta 8, D38).

    In this order:

    1. The run's per-slot feed (D24) was seen on two or more slots and every
       pinned slot is among them: split by that feed (D36).
    2. Otherwise, with materials pinned to a slot: each pinned material at
       the slicer's share; the rest between the *other* slots seen feeding,
       in proportion to their feed; with none, each remaining material to
       the slot at its ``paint_index`` if that slot has a reel and no pinned
       material took it, else to no slot.
    3. Otherwise each colour index is taken as the slot (§3.5, V2).

    The shares returned never sum to more than 1.
    """
    shares = running.shares
    fed = {index: mm for index, mm in running.fed.items() if mm > 0}
    pinned_slots = set(running.pins.values())
    if len(fed) > 1 and pinned_slots <= fed.keys():
        total = sum(fed.values())
        _LOGGER.debug("Charging a multi-colour job by what each slot fed")
        return {index: mm / total for index, mm in fed.items()}
    if running.pins:
        split: dict[int, float] = {}
        for paint_index, slot in running.pins.items():
            split[slot] = split.get(slot, 0.0) + shares.get(paint_index, 0.0)
        rest = {
            index: share for index, share in shares.items() if index not in running.pins
        }
        others = {index: mm for index, mm in fed.items() if index not in pinned_slots}
        if others:
            remaining = sum(rest.values())
            total = sum(others.values())
            for index, mm in others.items():
                split[index] = split.get(index, 0.0) + remaining * mm / total
        else:
            for paint_index, share in rest.items():
                if paint_index in pinned_slots or printer.slot_is_empty(
                    printer.slot_at(paint_index)
                ):
                    continue  # charged to no slot
                split[paint_index] = split.get(paint_index, 0.0) + share
        _LOGGER.debug("Charging a multi-colour job by its pinned colours")
        return split
    return {index: share for index, share in shares.items() if 0 <= index < 4}


def _loaded_slot(printer: Printer) -> int | None:
    """The slot index across units that feeds, if exactly one unit says (D36)."""
    return printer.ace_feeding_slot


def _is_stray(index: str, slot: object) -> bool:
    """A slot entry 2.x up to 2.9.12 left by splitting a job by
    ``paint_index`` past slot 4: no reel was ever tracked in it (Beta 7, D36)."""
    if not isinstance(slot, dict) or not index.isdigit() or int(index) < 4:
        return False
    return (
        not slot.get("spool_signature")
        and "spool_price_per_kg" not in slot
        and slot.get("spool_weight_g") == DEFAULT_SPOOL_WEIGHT_G
    )


def drop_stray_slots(data: Json) -> int:
    """Drop 2.x's stray second-unit slot entries from a stored ledger (D36).

    Returns how many were dropped. Every other entry is kept, including one
    written for a real reel in the second unit.
    """
    dropped = 0
    printers = data.get("printers")
    for entry in printers.values() if isinstance(printers, dict) else ():
        slots = entry.get("slots") if isinstance(entry, dict) else None
        if not isinstance(slots, dict):
            continue
        for index in [key for key, slot in slots.items() if _is_stray(key, slot)]:
            del slots[index]
            dropped += 1
    return dropped


class _FilamentStore(Store[Json]):
    """The ledger's store; minor version 2 marks D36's one-time clean-up."""

    async def _async_migrate_func(
        self, old_major_version: int, old_minor_version: int, old_data: Json
    ) -> Json:
        if old_major_version != STORE_VERSION:
            raise NotImplementedError
        if (
            old_minor_version < STORE_FILAMENT_MINOR_VERSION
            and isinstance(old_data, dict)
            and (dropped := drop_stray_slots(old_data))
        ):
            _LOGGER.info(
                "Dropped %s slot entries no reel was ever in (left by 2.x)", dropped
            )
        return old_data


class FilamentLedger:
    """Load, update and save one config entry's ledger."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self._store: Store[Json] = _FilamentStore(
            hass,
            STORE_VERSION,
            f"{STORE_FILAMENT}.{entry_id}",
            minor_version=STORE_FILAMENT_MINOR_VERSION,
        )
        self._data: Json = {"printers": {}, "spools": {}, "jobs": {}}
        # In memory only (BEHAVIOUR §3.6, G1): the job each source (LAN,
        # cloud) shows running, and the job numbers charged since setup.
        self._anchors: dict[int, _Anchor] = {}
        self._running: dict[tuple[int, str], _RunningJob] = {}
        self._charged: dict[int, set[int]] = {}
        self._loaded = False

    # -- persistence --------------------------------------------------------

    async def async_load(self) -> None:
        stored = await self._store.async_load()
        if isinstance(stored, dict):
            self._data = stored
        for key in ("printers", "spools", "jobs"):
            _dict(self._data, key)
        self._loaded = True

    def _save(self) -> None:
        # Never write before the stored ledger was read: that would replace
        # the user's history with an empty one.
        if self._loaded:
            self._store.async_delay_save(lambda: self._data, _SAVE_DELAY)

    async def async_flush(self) -> None:
        """Write any pending change now (on unload)."""
        if self._loaded:
            await self._store.async_save(self._data)

    @property
    def data(self) -> Json:
        """The stored document (diagnostics and tests)."""
        return self._data

    # -- structure helpers --------------------------------------------------

    def _printer(self, printer_id: int) -> Json:
        return _dict(_dict(self._data, "printers"), str(printer_id))

    def _peek_printer(self, printer_id: int) -> Json:
        printers = self._data.get("printers")
        if not isinstance(printers, dict):
            return {}
        value = printers.get(str(printer_id))
        return value if isinstance(value, dict) else {}

    def _slot(self, printer_id: int, index: int) -> Json:
        slot = _dict(_dict(self._printer(printer_id), "slots"), str(index))
        slot.setdefault("spool_weight_g", DEFAULT_SPOOL_WEIGHT_G)
        slot.setdefault("filament_used_g", 0.0)
        slot.setdefault("spool_signature", "")
        return slot

    def _peek_slot(self, printer_id: int, index: int) -> Json:
        slots = self._peek_printer(printer_id).get("slots")
        if not isinstance(slots, dict):
            return {}
        value = slots.get(str(index))
        return value if isinstance(value, dict) else {}

    @property
    def _spools(self) -> Json:
        return _dict(self._data, "spools")

    @property
    def _jobs(self) -> Json:
        return _dict(self._data, "jobs")

    # -- the update (BEHAVIOUR §3.1) ----------------------------------------

    def update(self, printer: Printer) -> None:
        """Run one ledger update. Never raises: a failure is only logged."""
        try:
            changed = self._track_reels(printer)
            changed |= self._charge_finished_job(printer)
            changed |= self._capture_feeding_slot(printer)
        except Exception:
            _LOGGER.exception("Filament ledger update failed")
            return
        if changed:
            self._save()

    @staticmethod
    def _slot_signature(printer: Printer, index: int) -> str | None:
        slot = printer.slot_at(index)
        if slot is None:
            return None
        return spool_signature(slot.material, rgb_to_hex(slot.color), slot.sku)

    def _track_reels(self, printer: Printer) -> bool:
        """Bank every slot's figures, then resolve changed reels (§3.3), in
        both units (Beta 7, D36)."""
        pid = printer.printer_id
        reported = {
            index: signature
            for index in SLOT_INDEXES
            if (signature := self._slot_signature(printer, index)) is not None
        }
        if not reported:
            return False
        changed = False
        # 1. Bank first, under the signature each slot previously held, so two
        #    reels that swapped places each find their own history.
        for index in reported:
            stored = self._peek_slot(pid, index)
            previous = stored.get("spool_signature")
            if not previous:
                continue
            reel = _dict(self._spools, previous)
            banked = {
                "filament_used_g": _float(stored.get("filament_used_g")),
                "spool_weight_g": _float(
                    stored.get("spool_weight_g"), DEFAULT_SPOOL_WEIGHT_G
                ),
            }
            if "spool_price_per_kg" in stored:
                banked["spool_price_per_kg"] = _float(stored["spool_price_per_kg"])
            for key, value in banked.items():
                if reel.get(key) != value:
                    reel[key] = value
                    changed = True
        # 2. Resolve slots whose reel changed.
        for index, signature in reported.items():
            slot = self._slot(pid, index)
            previous = slot.get("spool_signature") or ""
            if signature == previous:
                continue
            known: object = self._spools.get(signature)
            if isinstance(known, dict):
                slot["filament_used_g"] = _float(known.get("filament_used_g"))
                slot["spool_weight_g"] = _float(
                    known.get("spool_weight_g"), DEFAULT_SPOOL_WEIGHT_G
                )
                slot["spool_price_per_kg"] = _float(known.get("spool_price_per_kg"))
            elif previous:
                slot["filament_used_g"] = 0.0
                slot["spool_weight_g"] = DEFAULT_SPOOL_WEIGHT_G
                slot["spool_price_per_kg"] = 0.0
            # else: first sighting of this slot, keep its figures.
            slot["spool_signature"] = signature
            changed = True
        return changed

    def _capture_feeding_slot(self, printer: Printer) -> bool:
        """Remember which slot feeds a running job (§3.1 step 2): the one
        the length last rose on, else the loaded one (D24)."""
        if not printer.job_in_progress:
            return False
        running = self._running.get((printer.printer_id, printer.source))
        loaded = _loaded_slot(printer)
        if running is not None and running.last_fed is not None:
            loaded = running.last_fed
        if loaded is None or loaded < 0:
            return False
        entry = self._printer(printer.printer_id)
        if entry.get("feeding_slot") == loaded:
            return False
        entry["feeding_slot"] = loaded
        return True

    def _charge_finished_job(self, printer: Printer) -> bool:
        """Charge a job when it ends (§3.5, G1, Beta 3 D16).

        While a job runs its number, name and extruded length are remembered,
        per source: what LAN shows and what the cloud shows are followed
        apart, so a fallback from one to the other never reads as the end of
        a job. When the source stops showing it in progress - complete,
        cancelled, or its block gone (LAN clears the job when the printer
        goes idle) - it is charged once with the last length seen.

        - A job number is not needed: every LAN print on a Kobra 4 is ``-1``
          (D15), and the same file printed twice is two runs, because the
          first was seen ending before the second started.
        - Only jobs seen running are charged, so a job that finished before
          setup (or before a restart) is never charged (DECISIONS V3), and
          neither is the cloud's last job when the printer comes back from
          LAN Mode.
        - A numbered job is charged once whichever source shows it: the
          stored ``last_job_id`` and the numbers charged since setup are
          checked, and a run the other source follows under the same number
          ends with it rather than being charged again.
        """
        pid = printer.printer_id
        source = printer.source
        key = (pid, source)
        job = printer.job
        job_id = job.job_id if job is not None else None
        if printer.job_in_progress:
            running = self._running.get(key)
            if running is None or not running.same_job(job_id):
                running = self._running[key] = _RunningJob(
                    job_id, printer.job_name, None
                )
            elif job_id is not None and running.job_id is None:
                running.job_id = job_id  # the number arrived later (G9)
            if shares := printer.job_paint_shares:
                breakdown = _breakdown(printer)
                if breakdown != running.breakdown:
                    # Another breakdown, even under the same indexes: match
                    # afresh.
                    running.breakdown = breakdown
                    running.slot_map = None
                    running.pins = {}
                running.shares = shares
                if (slot_map := printer.job_slot_map) is not None:
                    running.slot_map = slot_map
                if pins := printer.job_slot_pins:
                    running.pins = pins
            running.feed(printer.job_filament_used, printer.ace_loaded_slots)
            running.name = printer.job_name or running.name
            return False
        running = self._running.pop(key, None)
        if running is None:
            return False
        if running.job_id is None and job_id is not None:
            # The number first seen on the end record names the run, before
            # the merge and the charge look for it (D35, point 4).
            running.job_id = job_id
        self._merge_other_source(pid, running)
        # What this run fed is forgotten with it: never the next one's (D24).
        forgot = self._printer(pid).pop("feeding_slot", None) is not None
        length = running.length
        if job is not None and running.same_job(job_id):
            final = printer.job_filament_used
            if final is not None and (length is None or final > length):
                # A rise first reported on the end record went through the
                # slot that fed last, never one reported after it (D24, D36).
                if running.last_fed is not None:
                    rise = final - (length or 0.0)
                    running.fed[running.last_fed] += rise
                length = final
        if not length or length <= 0:
            return forgot
        # The slot that fed the run while the length rose, never one reported
        # after its last rise; the slot loaded now only for a run not seen
        # feeding at all - feed seen while two units each reported a slot
        # stays unattributed (Beta 4, D24; Beta 7, D36).
        slot_index = running.fed_slot
        if slot_index is None and not running.unknown_fed:
            slot_index = _loaded_slot(printer)
        return self._charge(printer, running, length, slot_index) or forgot

    def _merge_other_source(self, pid: int, running: _RunningJob) -> None:
        """The same numbered job followed by the other source ends with it.

        Its longest length and the slots it fed are kept, so a run cut short
        by a fallback is charged in full, and only once; and a run without a
        colour breakdown of its own takes the other's, with its slot mapping
        (D29), so the job is still split by colour (D35, point 3).
        """
        if running.job_id is None:
            return
        for other_key, other in list(self._running.items()):
            if other_key[0] == pid and other.job_id == running.job_id:
                del self._running[other_key]
                running.see(other.length)
                for index, fed in other.fed.items():
                    running.fed[index] = max(running.fed.get(index, 0.0), fed)
                running.unknown_fed = max(running.unknown_fed, other.unknown_fed)
                if not running.shares and other.shares:
                    running.shares = other.shares
                    running.slot_map = other.slot_map
                    running.pins = other.pins
                    running.breakdown = other.breakdown

    def _charge(
        self,
        printer: Printer,
        running: _RunningJob,
        length: float,
        slot_index: int | None,
    ) -> bool:
        job_id, job_name, shares = running.job_id, running.name, running.shares
        entry = self._printer(printer.printer_id)
        # 1. Double-charge protection; the id is stored whatever happens next.
        #    A job without a number was seen running and ending exactly once.
        if job_id is not None:
            charged = self._charged.setdefault(printer.printer_id, set())
            if entry.get("last_job_id") == job_id or job_id in charged:
                return False
            charged.add(job_id)
            entry["last_job_id"] = job_id
        # 2-3. Several colours: each to the slot holding its colour and
        #    material when every one matches a slot of its own (Beta 6, D29);
        #    otherwise as `_split_unmapped` says (Beta 7, D36; Beta 8, D38).
        #    One or none: all of it to the feeding slot - the slicer's index
        #    is not a slot number; without one it cannot be attributed.
        split: dict[int, float]
        slot_map = running.slot_map
        if (
            shares
            and len(shares) > 1
            and slot_map is not None
            and slot_map.keys() == shares.keys()
        ):
            split = {}
            for index, share in shares.items():
                target = slot_map[index]
                split[target] = split.get(target, 0.0) + share
            _LOGGER.debug("Charging a multi-colour job by slot colour")
        elif shares and len(shares) > 1:
            split = _split_unmapped(printer, running)
        elif slot_index is not None:
            split = {slot_index: 1.0}
        else:
            _LOGGER.debug("A job ended with no known feeding slot")
            return True
        totals = _dict(entry, "totals")
        materials = _dict(totals, "material_totals")
        nozzle = _dict(entry, "nozzle")
        job_grams = 0.0
        job_cost_sum = 0.0
        priced = False
        for index, share in split.items():
            slot_report = printer.slot_at(index)
            material = slot_report.material if slot_report is not None else None
            grams = grams_from_length(length * share, material)
            # 4-5. Book the grams on the slot.
            slot = self._slot(printer.printer_id, index)
            slot["filament_used_g"] = round(
                _float(slot.get("filament_used_g")) + grams, 2
            )
            # 6. Totals, cost and nozzle wear per slot.
            if material:
                materials[material] = round(_float(materials.get(material)) + grams, 2)
            slot_cost = cost(grams, _float(slot.get("spool_price_per_kg")))
            if slot_cost is not None:
                priced = True
                job_cost_sum += slot_cost
            nozzle["nozzle_total_g"] = round(
                _float(nozzle.get("nozzle_total_g")) + grams, 2
            )
            abrasive = _float(nozzle.get("nozzle_abrasive_g"))
            if is_abrasive(material):
                abrasive += grams
            nozzle["nozzle_abrasive_g"] = round(abrasive, 2)
            job_grams += grams
            _LOGGER.debug(
                "Charged a job: %.1f g of %s to slot %s", grams, material, index
            )
        job_cost = round(job_cost_sum, 2) if priced else None
        totals["last_job_grams"] = round(job_grams, 1)
        totals["last_job_cost"] = job_cost
        totals["cost_total"] = round(
            _float(totals.get("cost_total")) + (job_cost or 0.0), 2
        )
        if (key := history_key(job_name)) is not None:
            samples = [s for s in self._jobs.get(key, []) if isinstance(s, int | float)]
            samples.append(round(job_grams, 1))
            self._jobs[key] = samples[-JOB_HISTORY_SAMPLES:]
        return True

    # -- per-slot readings (BEHAVIOUR §2.8, §3.4) ----------------------------

    def _slot_figures(self, printer_id: int, index: int) -> tuple[float, float]:
        stored = self._peek_slot(printer_id, index)
        return (
            _float(stored.get("spool_weight_g"), DEFAULT_SPOOL_WEIGHT_G),
            _float(stored.get("filament_used_g")),
        )

    def slot_remaining(self, printer: Printer, slot_number: int) -> float | None:
        if printer.slot_is_empty(printer.slot_at(slot_number - 1)):
            return None
        return remaining_grams(*self._slot_figures(printer.printer_id, slot_number - 1))

    def slot_used(self, printer: Printer, slot_number: int) -> float | None:
        """Grams charged to the reel in slot N (1-8), 0.1 g; ``None`` for an
        empty slot, exactly when :meth:`slot_remaining` is (Beta 7, D33)."""
        if printer.slot_is_empty(printer.slot_at(slot_number - 1)):
            return None
        # The stored counter alone, so a changed spool weight never moves
        # this total-increasing reading.
        return round(self._slot_figures(printer.printer_id, slot_number - 1)[1], 1)

    def slot_remaining_percent(
        self, printer: Printer, slot_number: int
    ) -> float | None:
        if printer.slot_is_empty(printer.slot_at(slot_number - 1)):
            return None
        return remaining_percent(
            *self._slot_figures(printer.printer_id, slot_number - 1)
        )

    def slot_weight(self, printer_id: int, slot_number: int) -> float:
        return self._slot_figures(printer_id, slot_number - 1)[0]

    def slot_price(self, printer_id: int, slot_number: int) -> float:
        return _float(
            self._peek_slot(printer_id, slot_number - 1).get("spool_price_per_kg")
        )

    def set_slot_weight(self, printer_id: int, slot_number: int, weight: float) -> None:
        """Record a reel's starting weight, also on the remembered reel (§3.3)."""
        slot = self._slot(printer_id, slot_number - 1)
        slot["spool_weight_g"] = float(weight)
        if signature := slot.get("spool_signature"):
            reel = _dict(self._spools, signature)
            reel["spool_weight_g"] = float(weight)
            reel["filament_used_g"] = _float(slot.get("filament_used_g"))
        self._save()

    def set_slot_price(self, printer_id: int, slot_number: int, price: float) -> None:
        slot = self._slot(printer_id, slot_number - 1)
        slot["spool_price_per_kg"] = float(price)
        if signature := slot.get("spool_signature"):
            _dict(self._spools, signature)["spool_price_per_kg"] = float(price)
        self._save()

    def reset_slot(self, printer_id: int, slot_number: int) -> None:
        """Treat the slot as a brand-new reel and forget its history (§3.3)."""
        slot = self._slot(printer_id, slot_number - 1)
        slot["filament_used_g"] = 0.0
        if signature := slot.get("spool_signature"):
            self._spools.pop(signature, None)
        self._save()

    # -- totals, nozzle (BEHAVIOUR §2.10, §3.8, §3.9) -----------------------

    def _totals(self, printer_id: int) -> Json:
        totals = self._peek_printer(printer_id).get("totals")
        return totals if isinstance(totals, dict) else {}

    def _nozzle(self, printer_id: int) -> Json:
        nozzle = self._peek_printer(printer_id).get("nozzle")
        return nozzle if isinstance(nozzle, dict) else {}

    def last_job_cost(self, printer_id: int) -> float | None:
        return _float_or_none(self._totals(printer_id).get("last_job_cost"))

    def last_job_filament(self, printer_id: int) -> float | None:
        return _float_or_none(self._totals(printer_id).get("last_job_grams"))

    def cost_total(self, printer_id: int) -> float:
        return round(_float(self._totals(printer_id).get("cost_total")), 2)

    def material_totals(self, printer_id: int) -> dict[str, float]:
        materials = self._totals(printer_id).get("material_totals")
        if not isinstance(materials, dict):
            return {}
        return {str(k): _float(v) for k, v in materials.items()}

    def nozzle_total(self, printer_id: int) -> float:
        return round(_float(self._nozzle(printer_id).get("nozzle_total_g")), 1)

    def nozzle_abrasive(self, printer_id: int) -> float:
        return round(_float(self._nozzle(printer_id).get("nozzle_abrasive_g")), 1)

    def nozzle_wear(self, printer_id: int) -> float:
        return nozzle_wear_percent(
            _float(self._nozzle(printer_id).get("nozzle_abrasive_g"))
        )

    def reset_nozzle(self, printer_id: int) -> None:
        nozzle = _dict(self._printer(printer_id), "nozzle")
        nozzle["nozzle_total_g"] = 0.0
        nozzle["nozzle_abrasive_g"] = 0.0
        self._save()

    # -- spool inventory (BEHAVIOUR §3.10) ----------------------------------

    def spool_inventory(self) -> list[SpoolEntry]:
        spools = self._data.get("spools")
        entries: list[SpoolEntry] = []
        for signature, reel in (spools if isinstance(spools, dict) else {}).items():
            if not isinstance(reel, dict):
                continue
            material, color, sku = split_signature(str(signature))
            weight = _float(reel.get("spool_weight_g"), DEFAULT_SPOOL_WEIGHT_G)
            used = _float(reel.get("filament_used_g"))
            price = _float(reel.get("spool_price_per_kg"))
            entries.append(
                SpoolEntry(
                    material=material,
                    color_hex=color,
                    sku=sku,
                    remaining_g=remaining_grams(weight, used),
                    remaining_percent=remaining_percent(weight, used),
                    spool_price_per_kg=price if price > 0 else None,
                )
            )
        return sorted(entries, key=lambda entry: entry.remaining_g)

    def spool_inventory_remaining(self) -> float:
        return round(sum(entry.remaining_g for entry in self.spool_inventory()), 1)

    def spool_inventory_count(self) -> int:
        spools = self._data.get("spools")
        return len(spools) if isinstance(spools, dict) else 0

    # -- run-out forecast (BEHAVIOUR §3.6, §3.7) ----------------------------

    def history_estimate(self, job_name: str | None) -> float | None:
        key = history_key(job_name)
        if key is None:
            return None
        samples = self._data.get("jobs", {}).get(key)
        if not isinstance(samples, list):
            return None
        positive = [float(s) for s in samples if isinstance(s, int | float) and s > 0]
        if not positive:
            return None
        return round(sum(positive) / len(positive), 1)

    def feeding_slot(self, printer_id: int) -> int | None:
        feeding = self._peek_printer(printer_id).get("feeding_slot")
        return feeding if isinstance(feeding, int) and feeding >= 0 else None

    def _extrapolate(self, printer: Printer, material: str | None) -> float | None:
        """Two-observation rate method; never total ÷ progress (B18)."""
        pid = printer.printer_id
        job = printer.job
        job_id = job.job_id if job is not None else None
        length = printer.job_filament_used
        progress = float(job.progress) if job and job.progress is not None else None
        anchor = self._anchors.get(pid)
        if anchor is None or anchor.job_id != job_id:
            anchor = self._anchors[pid] = _Anchor(job_id)
        if length is None or length <= 0 or progress is None:
            return None
        if progress <= 0 or progress > 100:
            return None
        if anchor.length is None or anchor.progress is None:
            if progress >= FORECAST_ANCHOR_MIN_PROGRESS:
                anchor.length, anchor.progress = length, progress
            return None  # the observation that sets the anchor gives no answer
        if progress - anchor.progress < FORECAST_MIN_SPAN:
            return None
        since = grams_from_length(length - anchor.length, material)
        if since <= 0:
            return None
        rate = since / (progress - anchor.progress)
        return round(grams_from_length(length, material) + rate * (100 - progress), 1)

    def forecast(self, printer: Printer) -> Forecast | None:
        """The forecast for the running job, or ``None`` (§3.6)."""
        pid = printer.printer_id
        if not printer.job_in_progress:
            # The next job starts afresh, even under the same number (D15).
            self._anchors.pop(pid, None)
            return None
        slot_index = _loaded_slot(printer)
        if slot_index is None and not printer.ace_loaded_slots:
            # The remembered slot only when no unit reports one: while two
            # do, which reel feeds is not known (D36).
            slot_index = self.feeding_slot(pid)
        # Keep the anchor moving even when there is no slot to forecast for.
        slot_report = printer.slot_at(slot_index) if slot_index is not None else None
        material = slot_report.material if slot_report is not None else None
        extrapolated = self._extrapolate(printer, material)
        if slot_index is None:
            return None
        required = self.history_estimate(printer.job_name)
        source = "history"
        if required is None:
            required, source = extrapolated, "extrapolated"
        if required is None or required <= 0:
            return None
        remaining = remaining_grams(*self._slot_figures(pid, slot_index))
        shortfall = max(0.0, required - remaining)
        runs_out = 100.0 if shortfall <= 0 else min(100.0, remaining / required * 100)
        return Forecast(
            required=round(required, 1),
            source=source,
            shortfall=round(shortfall, 1),
            runs_out_at=round(runs_out, 1),
            insufficient=shortfall > 0,
            cost=cost(required, self.slot_price(pid, slot_index + 1)),
        )

    # -- settings kept in the ledger (BEHAVIOUR §3.11, §3.12) ---------------

    def axis_step(self, printer_id: int) -> int:
        step = self._peek_printer(printer_id).get("axis_step")
        return step if step in AXIS_STEPS else DEFAULT_AXIS_STEP

    def set_axis_step(self, printer_id: int, step: int) -> None:
        self._printer(printer_id)["axis_step"] = step
        self._save()

    def drying_setting(self, printer_id: int, name: str) -> float | None:
        settings = self._peek_printer(printer_id).get("drying_settings")
        if not isinstance(settings, dict):
            return None
        value = _float_or_none(settings.get(name))
        return value if value is not None and value > 0 else None

    def set_drying_setting(self, printer_id: int, name: str, value: float) -> None:
        _dict(self._printer(printer_id), "drying_settings")[name] = float(value)
        self._save()
