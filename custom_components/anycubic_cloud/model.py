"""The integration's view of one printer.

Over LAN everything is a reading of anycubic-lan's merged ``PrinterState``
plus the few facts it does not keep (the axis move state, whether an ``info``
report has arrived). Over the cloud the same ``PrinterState`` holds what the
cloud MQTT reports share with LAN (anycubic-cloud-client parses those bodies
with anycubic-lan), and :class:`CloudData` holds what only the cloud knows:
the HTTP printer record, the job list and job detail, file lists, firmware
and lifetime totals. The rules are BEHAVIOUR §1 and §2.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
import re
import time
from typing import TYPE_CHECKING, Any, Literal, NamedTuple

from anycubic_cloud_client import FirmwareProgress
from anycubic_lan import (
    AceBox,
    AceDrying,
    AceSlot,
    ExternalFilamentBoxReport,
    FeedSource,
    FilamentFeed,
    Job,
    MultiColorBoxReport,
    PrinterState,
    PrintReport,
    PrintStatus,
    Report,
    ReportCode,
)

from .const import (
    ACE_MODEL_DEFAULT,
    ACE_MODEL_NAMES,
    CAMERA_LIGHT_TYPE,
    CAMERA_PORT,
    DEFAULT_SPEED_MODES,
    FUNCTION_ID_MULTI_COLOR_BOX,
    FUNCTION_NAMES,
    HEAD_LIGHT_TYPE,
    MODEL_ID_KOBRA_X,
    SLOTS_PER_BOX,
)
from .error_codes import describe_error
from .filament import rgb_to_hex

if TYPE_CHECKING:
    from collections.abc import Sequence

    from anycubic_cloud_client import (
        AceSlotInfo,
        AceUnit,
        FirmwareInfo,
        Job as CloudJob,
        JobDetail,
        PaintInfo,
        PrinterDetail,
        PrinterFile,
        SliceParam,
    )

type Source = Literal["lan", "cloud"]

MATERIAL_FILAMENT = "Filament"
MATERIAL_RESIN = "Resin"

# Device status (BEHAVIOUR §1.1).
DEVICE_ONLINE = 1
DEVICE_OFFLINE = 2
# Work status (BEHAVIOUR §1.1).
WORK_FREE = 1
WORK_BUSY = 2

# Job status codes that mean "in progress" (BEHAVIOUR §1.3).
_IN_PROGRESS = frozenset({1, 4, 5, 6})
_OVER = frozenset({2, 3})
# Text phases that mean a job with an unlisted code is over (BEHAVIOUR §1.3).
_OVER_PHASES = frozenset(
    {
        "cancelled",
        "canceled",
        "complete",
        "completed",
        "failed",
        "finished",
        "free",
        "idle",
        "stopped",
    }
)
_JOB_STATE_TEXT: Mapping[int, str] = {
    1: "printing",
    2: "finished",
    3: "failed",
    4: "downloading",
    5: "checking",
    6: "preheating",
    7: "slicing",
    9: "levelling",
}
# How a LAN job that ended reads until the next one starts (Beta 2, D8):
# ``last_project.state`` words; ``stoped`` is the firmware's spelling.
_ENDED_CANCELLED = frozenset({"stoped", "stopped", "canceled", "cancelled"})

# ACE slot facts (BEHAVIOUR §1.9).
SLOT_EDIT_EMPTY = 2
SLOT_STATUS_LOADED = 5

# Axis move states (BEHAVIOUR §1.8).
AXIS_DONE = "done"
AXIS_FAILED = "failed"


def material_type_from_device_type(device_type: str | None) -> str | None:
    """``fdm`` → Filament; ``lcd``/``dlp``/``resin`` → Resin (BEHAVIOUR §1.7)."""
    if not device_type:
        return None
    lowered = device_type.lower()
    if lowered == "fdm":
        return MATERIAL_FILAMENT
    if lowered in ("lcd", "dlp", "resin"):
        return MATERIAL_RESIN
    return device_type


def ace_model_name(model_id: int | None) -> str:
    """Device model of an ACE unit (COMPAT §2; DECISIONS round 2, Q2.3).

    ``40001`` is the ACE Pro, ``40002`` the ACE 2 Pro (Beta 6, D30); any
    other or unknown id is the generic ACE.
    """
    if model_id is None:
        return ACE_MODEL_DEFAULT
    return ACE_MODEL_NAMES.get(model_id, ACE_MODEL_DEFAULT)


def box_and_slot_for_feed(
    feed: FilamentFeed,
    boxes: tuple[AceBox, ...],
    *,
    model_id: int,
    ace_fitted: bool,
) -> tuple[int, int] | None:
    """THE BOX MAPPING: which box (its position in ``boxes``) and 0-based slot
    a printer's feed report names; ``None`` leaves the loaded slot unchanged.

    This is the only place the numbering is decided (Beta 3, D10 and D13,
    correcting Beta 2's D4). ``channel_no`` counts from 1 *within its own
    box*, so the feed's slot is ``channel_no - 1``; which box it is:

    - On a Kobra X with more than one box, box 0 is the printer's own
      feeder: its feeding step names box 0, an ACE feeding step with
      ``unit_no`` U names box U, anything else names none (Beta 6, D30).
    - On a Kobra X with one box and an ACE that reported feeding
      (``ace_fitted``), nothing: a wrong slot is worse than a stale one (D10).
    - With one box, that box, whatever the report (D10, D13).
    - Otherwise every box is an ACE: an ACE feed's ``unit_no`` U selects the
      U-th ACE, and ``current_filament`` names its box from 0 (D13). The
      Kobra X's untagged channel report (D4) and its own feeder name no
      box, so with several boxes they say nothing.
    """
    if not boxes or feed.slot < 0:
        return None
    position: int | None
    if model_id == MODEL_ID_KOBRA_X and len(boxes) > 1:
        # Kobra X with an ACE: box 0 is its own feeder, the ACEs follow it,
        # and ``unit_no`` U names box U (Beta 6, D30). An untagged channel
        # report still names no box.
        if feed.source is FeedSource.PRINTER_FEEDER:
            position = 0
        elif feed.source is FeedSource.ACE and feed.unit_no is not None:
            position = feed.unit_no
        else:
            return None
    elif model_id == MODEL_ID_KOBRA_X and ace_fitted:
        return None
    elif len(boxes) == 1:
        position = 0
    elif feed.source is FeedSource.ACE:
        position = feed.unit_no - 1 if feed.unit_no is not None else None
    elif feed.source is FeedSource.CURRENT_FILAMENT:
        position = feed.box
    else:
        position = None
    if position is None or not 0 <= position < len(boxes):
        return None
    slots = boxes[position].slots
    if slots and feed.slot >= len(slots):
        return None
    return position, feed.slot


_FAMILY_END = re.compile(r"[ +\-_/]")


def material_family(material: str | None) -> str:
    """A material's family, for matching a job's material with a reel's
    (Beta 8, D38): the name up to its first space, ``+``, ``-``, ``_`` or
    ``/``, without case. ``PLA``, ``PLA High Speed``, ``PLA+`` and
    ``pla-cf`` are one family; ``PETG`` and ``PET`` are two.

    Surrounding spaces and a stray ``;`` do not count (Beta 6, D26, D29);
    ``""`` for a missing name, which matches any.
    """
    if not material:
        return ""
    name = material.replace(";", "").strip()
    return _FAMILY_END.split(name, maxsplit=1)[0].lower()


def _same_family(job_material: str | None, reel_material: str | None) -> bool:
    """A name missing on either side matches (D29); otherwise the families
    must be equal (D38)."""
    job, reel = material_family(job_material), material_family(reel_material)
    return not job or not reel or job == reel


def _rgb(color: object) -> tuple[int, ...] | None:
    if not isinstance(color, list | tuple) or len(color) < 3:
        return None
    channels = color[:3]
    if not all(isinstance(c, int) and not isinstance(c, bool) for c in channels):
        return None
    return tuple(channels)


def _wanted_paints(paints: Sequence[PaintInfo]) -> dict[int, PaintInfo]:
    """The job's materials with filament, by ``paint_index`` (first wins)."""
    wanted: dict[int, PaintInfo] = {}
    for info in paints:
        used = info.filament_used
        if used is None or used <= 0 or info.paint_index < 0:
            continue
        wanted.setdefault(info.paint_index, info)
    return wanted


def _colour_hits(
    info: PaintInfo, slots: Sequence[tuple[int, AceSlot]]
) -> list[int] | None:
    """The slots with a reel whose colour equals the material's exactly and
    whose material is of its family; ``None`` when the material has no
    colour."""
    color = _rgb(info.paint_color)
    if color is None:
        return None
    return [
        index
        for index, slot in slots
        if slot.edit_status != SLOT_EDIT_EMPTY
        and _rgb(slot.color) == color
        and _same_family(info.material_type, slot.material)
    ]


def paint_slot_map(
    paints: Sequence[PaintInfo], slots: Sequence[tuple[int, AceSlot]]
) -> dict[int, int] | None:
    """Which ACE slot holds each material of a multi-colour job (D29).

    ``paints`` is the job's breakdown, ``slots`` the units' ``(slot index
    across units, slot)`` pairs (Beta 7, D36). A material goes to the slot
    whose colour equals its ``paint_color`` exactly and whose material is
    of the same family as ``material_type`` (Beta 8, D38; an unnamed
    material on either side matches any); empty slots are not candidates.
    Between two such slots, the one at ``paint_index`` wins if it is one of
    them.

    Returns ``{paint_index: slot index}`` only when every material with
    filament maps to exactly one slot and no two share one; otherwise
    ``None`` (the caller falls back, D36 and D38).
    """
    wanted = _wanted_paints(paints)
    if not wanted:
        return None
    mapping: dict[int, int] = {}
    for paint_index, info in wanted.items():
        hits = _colour_hits(info, slots)
        if hits is None:
            return None
        if len(hits) > 1 and paint_index in hits:
            hits = [paint_index]
        if len(hits) != 1:
            return None
        mapping[paint_index] = hits[0]
    if len(set(mapping.values())) != len(mapping):
        return None
    return mapping


def paint_slot_pins(
    paints: Sequence[PaintInfo], slots: Sequence[tuple[int, AceSlot]]
) -> dict[int, int]:
    """The job's materials that are certain of their slot (Beta 8, D38).

    A material with filament whose colour and family match exactly one slot
    with a reel in it is *pinned* to that slot, ``{paint_index: slot
    index}``. Two materials pinned to one slot pin neither.
    """
    pins: dict[int, int] = {}
    for paint_index, info in _wanted_paints(paints).items():
        hits = _colour_hits(info, slots)
        if hits is not None and len(hits) == 1:
            pins[paint_index] = hits[0]
    taken = list(pins.values())
    return {index: slot for index, slot in pins.items() if taken.count(slot) == 1}


def place_of_id[F: int | None](
    ids: Sequence[int | None], box_id: int | None, fallback: F
) -> int | F:
    """THE BOX LOOKUP for what names a box by id (Beta 15, D48).

    A box is the place it has in the printer's box list: the first is the
    first ACE, the second the second. Its ``id`` is only a label, any value
    (``-1`` included), and serves only to find which known box a report or
    record names. ``ids`` are the known boxes' ids in list order: the place
    of the one box carrying ``box_id``; where no box carries it, or several
    do, or it is ``None``, ``fallback``, the place the report or record
    itself gives (which may be ``None``, or past the known boxes).
    """
    if box_id is not None:
        places = [place for place, known in enumerate(ids) if known == box_id]
        if len(places) == 1:
            return places[0]
    return fallback


def is_feeder_layout(model_id: int, box_count: int) -> bool:
    """A Kobra X with more than one box: box 0 is its built-in feeder and
    the ACEs come after it (Beta 6, D30)."""
    return model_id == MODEL_ID_KOBRA_X and box_count > 1


def print_speed_pct(action: str | None, state: str | None, data: object) -> int | None:
    """The speed % a ``print`` report carries, if any (round 2, Q2.2).

    Only ``start``/``update`` reports in state ``updated`` carry it, under
    ``data.settings.print_speed_pct``.
    """
    if action not in ("start", "update") or state != "updated":
        return None
    if not isinstance(data, Mapping):
        return None
    settings = data.get("settings")
    if not isinstance(settings, Mapping):
        return None
    value = settings.get("print_speed_pct")
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return round(value)


def _number(value: float | None) -> float | None:
    return float(value) if value is not None else None


def _whole(value: float | None) -> int | None:
    return round(value) if value is not None else None


@dataclass(slots=True)
class PrinterIdentity:
    """Who the printer is. Fixed for the life of a config entry's setup."""

    printer_id: int
    mac: str
    """Upper-case, hyphen-separated, as used in unique ids (COMPAT §3)."""
    name: str
    model_name: str
    model_id: int
    material_type: str | None
    host: str
    serial: str | None = None
    connection_mac: str | None = None
    """``aa:bb:cc:dd:ee:ff`` for the device registry connection, if known."""
    key: str | None = field(default=None, repr=False)
    """The cloud's printer key (cloud MQTT topics); never logged."""


ELAPSED_LIMIT_MARGIN = 3
"""Minutes added to a job record's age for rounding and for the server's and
Home Assistant's clocks differing (Beta 9, D42)."""


def wall_clock() -> float:
    """Now, in Unix seconds: the default clock of :class:`Printer`."""
    return time.time()


class PolledElapsed(NamedTuple):
    """A polled job record's elapsed minutes, as :func:`polled_elapsed` reads them."""

    minutes: float | None
    from_settings: bool
    """The figure is the printer's own, ``settings.print_time``."""
    unknown: bool = False
    """The record's top-level figure is longer than the job has existed
    (D42): the job's elapsed time is unknown."""


def elapsed_limit(job: CloudJob, now: float) -> int | None:
    """The most minutes a job record's top-level ``print_time`` may read
    (Beta 9, D42): the whole minutes from its ``create_time`` to its
    ``end_time`` (to ``now`` while it has no end, ``end_time`` absent or 0),
    plus :data:`ELAPSED_LIMIT_MARGIN`. ``None`` (no limit) for a record with
    no usable ``create_time``.
    """
    created = job.create_time
    if created is None or created <= 0:
        return None
    end = job.end_time
    until = end if end is not None and end > 0 else now
    return max(0, int((until - created) // 60)) + ELAPSED_LIMIT_MARGIN


def polled_elapsed(job: CloudJob, now: float) -> PolledElapsed:
    """THE ONE PLACE a polled job record's elapsed minutes are chosen.

    Beta 8, D39: the printer's last report as the cloud relays it,
    ``settings.print_time``, in preference to the record's own top-level
    ``print_time``. Beta 9, D42: the top-level figure is used only up to
    :func:`elapsed_limit`; above it the elapsed time is unknown.
    ``settings.print_time`` is never limited. ``now`` is Unix seconds.
    """
    settings = job.settings
    if settings is not None and settings.print_time is not None:
        return PolledElapsed(settings.print_time, True)
    figure = job.print_time
    limit = elapsed_limit(job, now)
    if figure is not None and limit is not None and figure > limit:
        return PolledElapsed(None, False, unknown=True)
    return PolledElapsed(figure, False)


def lan_job_from_cloud(job: CloudJob, detail: JobDetail | None) -> Job:
    """The cloud job-list record in the job shape the rest of the model reads.

    The job id is the task id pushed reports carry (PROTOCOL B §3.1); the
    layer counters, extruded length and text phase live in its ``settings``.
    """
    settings = job.settings
    return Job(
        task_id=job.id,
        filename=job.gcode_name,
        progress=job.progress,
        current_layer=settings.curr_layer if settings else None,
        total_layers=settings.total_layers if settings else None,
        print_time=None,  # chosen by the caller, polled_elapsed() (D39, D42)
        remain_time=job.remain_time,
        supplies_usage=settings.supplies_usage if settings else None,
        pause=bool(job.pause) if job.pause is not None else None,
        state=settings.state if settings else None,
        print_status=PrintStatus.from_raw(job.print_status),
        print_status_raw=job.print_status,
        speed_mode_raw=detail.print_speed_mode if detail is not None else None,
    )


_TERMINAL = (PrintStatus.COMPLETE, PrintStatus.CANCELLED)


def merge_cloud_job(previous: Job | None, new: Job, *, polled: bool) -> Job:
    """Merge a job from the cloud into the known one (BEHAVIOUR §1.3).

    A new task id replaces the job; the same one is updated field by field,
    so a status of 0 keeps the previous status. Once the job has reached
    complete or cancelled, a later poll of the same job does not move it
    back (``polled``); a pushed report can.
    """
    if previous is None or (
        new.task_id is not None
        and previous.task_id is not None
        and new.task_id != previous.task_id
    ):
        return new
    changes = {
        name: value
        for name in Job.__dataclass_fields__
        if (value := getattr(new, name)) is not None
    }
    if polled and previous.print_status in _TERMINAL:
        changes.pop("print_status", None)
        changes.pop("print_status_raw", None)
    return replace(previous, **changes)


def ace_box_from_cloud(unit: AceUnit) -> AceBox:
    """A cloud ACE unit in the box shape the rest of the model reads."""
    drying = unit.drying
    return AceBox(
        id=unit.id,
        status=unit.status,
        model_id=unit.model_id,
        auto_feed=unit.auto_feed,
        loaded_slot_raw=unit.loaded_slot_raw,
        temp=unit.temp,
        humidity=unit.humidity,
        drying=AceDrying(
            status=drying.status,
            target_temp=drying.target_temp,
            duration=drying.duration,
            remain_time=drying.remain_time,
        ),
        slots=tuple(
            AceSlot(
                index=slot.index,
                material=slot.material,
                color=slot.color,
                sku=slot.sku,
                status=slot.status,
                edit_status=slot.edit_status,
            )
            for slot in unit.slots
        ),
    )


@dataclass(slots=True)
class CloudData:
    """What only the cloud knows about a printer (BEHAVIOUR §2, PROTOCOL C §6.13).

    HTTP polls rewrite the record, the job and the ACE list; pushed reports
    update them between polls. The last writer wins.
    """

    detail: PrinterDetail | None = None
    device_status: int | None = None
    work_status: int | None = None
    job: CloudJob | None = None
    job_detail: JobDetail | None = None
    speed_modes: tuple[dict[str, Any], ...] = ()
    """``{description, mode}`` pairs; the list survives the job (§2.14)."""
    target_nozzle: float | None = None
    """The job's targets: job detail, updated by pushed reports (§2.2)."""
    target_hotbed: float | None = None
    download_progress: int | None = None
    failure_reason: str | None = None
    removed: bool = False
    """The cloud reports the printer deleted (code 1007; LAN Mode, B8)."""
    ace_units: tuple[AceUnit, ...] = ()
    file_lists: dict[str, tuple[PrinterFile, ...]] = field(default_factory=dict)
    firmware: FirmwareProgress = field(default_factory=FirmwareProgress)
    ace_firmware: dict[int, FirmwareProgress] = field(default_factory=dict)
    """Firmware progress per box, by its place in the box list (D48)."""
    faults: dict[str, ReportCode] = field(default_factory=dict)
    """Open fault codes per report kind, oldest first (DECISIONS V10)."""
    slice_param: SliceParam | None = None
    """The slice data a ``getSliceParam`` reply pushed (Beta 6, D26)."""
    slice_param_task: int | None = None
    """The task that reply named; ``None`` when it named none."""
    video_state: str | None = None
    """The printer's latest ``video`` report state (Beta 6, D28); reset
    when a camera-open order is sent."""

    def record_code(self, kind: str, code: int | None, message: str | None) -> None:
        """A non-OK code opens a fault; the next OK code of that kind clears it."""
        if code is None:
            return
        self.faults.pop(kind, None)
        if code not in (0, 200):
            self.faults[kind] = ReportCode(kind, code, message)

    def ace_unit(self, place: int) -> AceUnit | None:
        """The cloud's unit record at ``place`` in its own list; which record
        is a known box's is :meth:`Printer.cloud_unit` (D48)."""
        units = self.ace_units
        return units[place] if 0 <= place < len(units) else None

    def ace_progress(self, place: int) -> FirmwareProgress:
        """The firmware progress of the box at ``place`` (D48)."""
        progress = self.ace_firmware.get(place)
        if progress is None:
            progress = self.ace_firmware[place] = FirmwareProgress()
        return progress


@dataclass(slots=True)
class ExternalSpool:
    """The external filament holder (BEHAVIOUR §2.7)."""

    material: str | None
    color: list[int] | None
    loaded: bool


@dataclass(slots=True)
class Printer:
    """Live readings of one printer."""

    identity: PrinterIdentity
    state: PrinterState = field(default_factory=PrinterState)
    info_seen: bool = False
    axis_move_state: str | None = None
    print_speed_pct: int | None = None
    """From ``print`` reports' ``data.settings`` (PROTOCOL §7.2, round 2 Q2.2)."""
    remembered_light_types: frozenset[int] = frozenset()
    lan_job_seen: bool = False
    """A LAN job has been reported since setup (Beta 2, D8): only then does
    an ended ``last_project`` read as finished rather than idle."""
    source: Source = "lan"
    """Which connection the readings come from now (BEHAVIOUR §5.4)."""
    cloud: CloudData | None = None
    """Present on printers of an entry with an Anycubic account."""
    fed_slots: dict[int, int | None] = field(default_factory=dict)
    """Per box, by its place in the box list (D48): the slot the printer's
    last feed report named, ``None`` for a box that feeds nothing now (D10,
    D13).
    Wins over the box's own ``loaded_slot`` until that box reports a new
    one; a cloud refresh never changes it (D12)."""
    reported_loaded_slots: dict[int, int] = field(default_factory=dict)
    """Per box id: the ``loaded_slot`` the printer itself last reported in a
    box report (LAN or cloud MQTT), kept over a cloud refresh (D12). Keyed
    by id because it matches a polled record to the report (D48)."""
    ace_feed_seen: bool = False
    """An ACE has reported feeding since setup: the printer has an ACE."""
    elapsed_task: int | None = None
    """The job whose elapsed time the printer itself has given: a pushed
    report, or a polled record's ``settings`` (Beta 8, D39). Until the job
    changes, a polled figure moves it only from ``settings`` and forward."""

    clock: Callable[[], float] = field(default=wall_clock, repr=False, compare=False)
    """Now, in Unix seconds, for a job record's age (D42); tests set it."""

    def polled_elapsed_time(
        self, task_id: int | None, polled: PolledElapsed
    ) -> tuple[bool, float | None]:
        """The elapsed minutes a polled job record leaves (Beta 8, D39;
        Beta 9, D42): ``(False, None)`` keeps the figure held, ``(True, x)``
        sets it to ``x``, where ``None`` is unknown.

        A new job starts from its own figure. Within one job the time never
        goes back, and once the printer has given it (a pushed report or
        ``settings``) the record's top-level figure no longer counts. A
        top-level figure longer than the job has existed makes the time
        unknown, which counts as no figure held.
        """
        figure, from_settings = polled.minutes, polled.from_settings
        previous = self.state.job
        if (
            previous is None
            or task_id is None
            or previous.task_id is None
            or previous.task_id != task_id
        ):
            self.elapsed_task = task_id if from_settings else None
            return True, figure
        held = previous.print_time
        if self.elapsed_task == task_id:
            if figure is not None and from_settings and (held is None or figure > held):
                return True, figure
            return False, None
        if polled.unknown:
            return True, None
        if figure is None:
            return False, None
        if from_settings:
            self.elapsed_task = task_id  # the printer's own figure from now on
            return True, figure
        return (True, figure) if held is None or figure >= held else (False, None)

    def pushed_elapsed_time(self, task_id: int | None, figure: float) -> float | None:
        """The elapsed minutes a pushed report of the known job leaves
        (Beta 8, D39); ``None`` keeps the figure held. The printer's counter
        replaces a figure from the record's top level, and never goes back.
        """
        previous = self.state.job
        held = previous.print_time if previous is not None else None
        if self.elapsed_task == task_id and held is not None and figure < held:
            return None
        self.elapsed_task = task_id
        return figure

    # -- identity ----------------------------------------------------------

    @property
    def printer_id(self) -> int:
        return self.identity.printer_id

    @property
    def is_filament(self) -> bool:
        return self.identity.material_type == MATERIAL_FILAMENT

    @property
    def via_cloud(self) -> bool:
        return self.source == "cloud" and self.cloud is not None

    def _cloud(self) -> CloudData | None:
        return self.cloud if self.source == "cloud" else None

    # -- online / busy (BEHAVIOUR §1.1, §1.2) -------------------------------

    @property
    def device_status(self) -> int | None:
        """Cloud: the record, updated by pushed reports. LAN: 1 once any
        ``info`` report arrived; LAN never reports offline."""
        if (cloud := self._cloud()) is not None:
            return cloud.device_status
        return DEVICE_ONLINE if self.info_seen else None

    @property
    def is_online(self) -> bool:
        return self.device_status == DEVICE_ONLINE

    @property
    def work_status(self) -> int:
        """``free`` → 1, ``busy`` → 2; free when nothing has been said."""
        if (cloud := self._cloud()) is not None:
            return WORK_BUSY if cloud.work_status == WORK_BUSY else WORK_FREE
        raw = self.state.printer_state
        if raw == "busy":
            return WORK_BUSY
        if raw is None or raw == "free":
            return WORK_FREE
        # An unknown word: busy while a job runs, else free.
        return WORK_BUSY if self.job_in_progress else WORK_FREE

    @property
    def is_moving(self) -> bool:
        state = self.axis_move_state
        return state is not None and state not in (AXIS_DONE, AXIS_FAILED)

    @property
    def axis_move_failed(self) -> bool:
        return self.axis_move_state == AXIS_FAILED

    @property
    def current_status(self) -> str:
        if self.is_moving:
            return "moving"
        if self.work_status == WORK_BUSY:
            return "busy"
        if self.work_status == WORK_FREE:
            return "available"
        return "unknown"  # pragma: no cover - work_status is always 1 or 2

    # -- the job (BEHAVIOUR §1.3) ------------------------------------------

    @property
    def job(self) -> Job | None:
        return self.state.job

    @property
    def job_status_code(self) -> int | None:
        """The job's status number; 0 and unknown values keep the previous one."""
        job = self.job
        if job is None or job.print_status is None:
            return None
        return int(job.print_status)

    @property
    def job_in_progress(self) -> bool:
        job = self.job
        if job is None:
            return False
        code = self.job_status_code
        if code in _IN_PROGRESS:
            return True
        if code in _OVER:
            return False
        phase = (job.state or "").strip().lower()
        if not phase:
            return False
        return phase not in _OVER_PHASES

    @property
    def job_is_paused(self) -> bool:
        job = self.job
        return job is not None and bool(job.pause) and self.job_in_progress

    @property
    def job_complete(self) -> bool:
        return self.job_status_code == PrintStatus.COMPLETE

    @property
    def job_failed(self) -> bool:
        return self.job_status_code == PrintStatus.CANCELLED

    @property
    def job_state(self) -> str | None:
        job = self.job
        if job is None:
            # B9: an online printer with no job is idle, not unavailable.
            if not self.is_online:
                return None
            return self._ended_lan_job_state() or "idle"
        if self.job_is_paused:
            return "paused"
        code = self.job_status_code
        if code is not None and code in _JOB_STATE_TEXT:
            return _JOB_STATE_TEXT[code]
        return job.state or "unknown"

    def _ended_lan_job_state(self) -> str | None:
        """Over LAN, how the job that ended reads until the next one starts.

        The printer drops ``project`` when a job ends but keeps it in
        ``info.last_project``; read like the cloud's last job, ``finished``
        or ``cancelled`` (Beta 2, D8). ``None`` when no job has ended.
        """
        last = self.state.last_job
        if (
            self._cloud() is not None
            or not self.lan_job_seen
            or last is None
            or not last.is_finished
        ):
            return None
        word = (last.state or "").strip().lower()
        if word in _ENDED_CANCELLED or (
            not word and last.print_status == PrintStatus.CANCELLED
        ):
            return "cancelled"
        if word == "failed":
            return "failed"
        return "finished"

    @property
    def job_name(self) -> str | None:
        """LAN: file name without folders and extension (G13). Cloud: the
        job's file name without a trailing ``.gcode`` (BEHAVIOUR §2.3)."""
        job = self.job
        if job is None:
            return None
        if self._cloud() is not None:
            return job.filename.removesuffix(".gcode") if job.filename else None
        return job.name

    @property
    def job_filament_used(self) -> float | None:
        """Millimetres extruded so far by this job (DECISIONS V1)."""
        job = self.job
        return _number(job.supplies_usage) if job is not None else None

    @property
    def job_task_id(self) -> int | None:
        job = self.job
        return job.task_id if job is not None else None

    @property
    def job_progress(self) -> int | None:
        job = self.job
        return _whole(job.progress) if job is not None else None

    @property
    def job_remaining_minutes(self) -> int | None:
        job = self.job
        return _whole(job.remain_time) if job is not None else None

    @property
    def job_elapsed_minutes(self) -> int | None:
        job = self.job
        return _whole(job.print_time) if job is not None else None

    # -- temperatures, fans, speed (BEHAVIOUR §2.2) --------------------------

    @property
    def nozzle_temperature(self) -> float | None:
        return _number(self.state.temperatures.nozzle)

    @property
    def hotbed_temperature(self) -> float | None:
        return _number(self.state.temperatures.bed)

    @property
    def target_nozzle_temperature(self) -> float | None:
        """The job's target when it carries one, else the printer's own."""
        cloud = self._cloud()
        if cloud is not None and cloud.target_nozzle is not None:
            return _number(cloud.target_nozzle)
        return _number(self.state.temperatures.nozzle_target)

    @property
    def target_hotbed_temperature(self) -> float | None:
        cloud = self._cloud()
        if cloud is not None and cloud.target_hotbed is not None:
            return _number(cloud.target_hotbed)
        return _number(self.state.temperatures.bed_target)

    def target_limits(self, which: str) -> tuple[float, float] | None:
        """``[min, max]`` from the cloud job detail (null on LAN)."""
        cloud = self._cloud()
        detail = cloud.job_detail if cloud is not None else None
        if detail is None:
            return None
        pair = detail.limits.nozzle if which == "nozzle" else detail.limits.hotbed
        return (float(pair[0]), float(pair[1])) if pair is not None else None

    @property
    def print_speed(self) -> int | None:
        """The printer's own reading, falling back to the job's (B14)."""
        if self.print_speed_pct is not None:
            return self.print_speed_pct
        cloud = self._cloud()
        detail = cloud.job_detail if cloud is not None else None
        if detail is not None and detail.print_speed_pct is not None:
            return round(detail.print_speed_pct)
        return None

    @property
    def fan_speed(self) -> int | None:
        return _whole(self.state.fans.fan_speed_pct)

    @property
    def aux_fan_speed(self) -> int | None:
        return _whole(self.state.fans.aux_fan_speed_pct)

    @property
    def box_fan_level(self) -> int | None:
        """The enclosure (chamber) fan; a printer reading (Beta 4, D23)."""
        return self.state.fans.box_fan_level

    @property
    def chamber_temperature(self) -> float | None:
        """``None`` for 0: a printer without a chamber sensor (Beta 4, D21)."""
        return _number(self.state.temperatures.chamber) or None

    @property
    def speed_mode_code(self) -> int | None:
        """The printer's reported mode, else the job's (BEHAVIOUR §1.5)."""
        if self.state.speed_mode_raw is not None:
            return self.state.speed_mode_raw
        job = self.job
        return job.speed_mode_raw if job is not None else None

    @property
    def speed_modes(self) -> list[dict[str, Any]]:
        """``{description, mode}`` pairs. Cloud only: always empty on LAN."""
        cloud = self._cloud()
        return [dict(mode) for mode in cloud.speed_modes] if cloud is not None else []

    @property
    def selectable_speed_modes(self) -> list[dict[str, Any]]:
        """The modes the speed select offers: the reported list, else, over
        LAN on a filament printer, the printer's presets (Beta 2, D6)."""
        modes = self.speed_modes
        if modes or self._cloud() is not None:
            return modes
        if self.identity.material_type == MATERIAL_RESIN:
            return []
        return [
            {"description": name, "mode": code} for code, name in DEFAULT_SPEED_MODES
        ]

    @property
    def job_speed_mode(self) -> str | None:
        code = self.speed_mode_code
        if code is None:
            return None
        for mode in self.speed_modes:
            if mode["mode"] == code:
                return str(mode["description"])
        return str(code)

    # -- errors (BEHAVIOUR §1.4, DECISIONS V10) -----------------------------

    @property
    def last_error_code(self) -> int | None:
        # A kind's code clears on its next OK code, on both transports (V10).
        if (cloud := self._cloud()) is not None:
            faults = list(cloud.faults.values())
            return faults[-1].code if faults else None
        return self.state.last_error_code

    @property
    def last_error(self) -> str | None:
        code = self.last_error_code
        return describe_error(code) if code is not None else None

    # -- head position (BEHAVIOUR §2.6) -------------------------------------

    def axis_position(self, axis: str) -> float | None:
        position = self.state.position
        if position is None:
            return None
        return _number(getattr(position, axis))

    # -- light (BEHAVIOUR §2.16, §3.13) -------------------------------------

    @property
    def light_types(self) -> set[int]:
        live = {light.type for light in self.state.lights if light.type is not None}
        return live | set(self.remembered_light_types)

    @property
    def has_light(self) -> bool:
        return bool(self.light_types)

    @property
    def light_type(self) -> int | None:
        """The lowest light type reported now or remembered (G6)."""
        types = self.light_types
        return min(types) if types else None

    @property
    def light_on(self) -> bool | None:
        return self.light_on_of(self.light_type)

    def light_on_of(self, light_type: int | None) -> bool | None:
        """One light type's own report; unknown until it reports (§3.13)."""
        for light in self.state.lights:
            if light.type == light_type:
                return light.on
        return None

    @property
    def has_camera_light(self) -> bool:
        """Types 1 and 3 both known, reported now or remembered (D49 as
        amended): the Kobra X. Not a Kobra S1's 2 and 3."""
        return {HEAD_LIGHT_TYPE, CAMERA_LIGHT_TYPE} <= self.light_types

    @property
    def camera_light_on(self) -> bool | None:
        return self.light_on_of(CAMERA_LIGHT_TYPE)

    # -- AI detection (BEHAVIOUR §2.15) --------------------------------------

    @property
    def ai_detection_enabled(self) -> bool | None:
        settings = self.state.ai_settings
        if settings is None or settings.status is None:
            return None
        return settings.status != 0

    # -- firmware (BEHAVIOUR §2.17, G10) --------------------------------------

    @property
    def firmware_version(self) -> str | None:
        if (cloud := self._cloud()) is not None:
            return cloud.firmware.installed_version
        return self.state.firmware_version

    # -- lifetime totals (BEHAVIOUR §2.4, cloud only) --------------------------

    @property
    def _base(self) -> Any:
        cloud = self.cloud
        detail = cloud.detail if cloud is not None else None
        return detail.base if detail is not None else None

    @property
    def material_used_kg(self) -> float | None:
        base = self._base
        return base.material_used_kg if base is not None else None

    @property
    def material_used_text(self) -> str | None:
        cloud = self.cloud
        detail = cloud.detail if cloud is not None else None
        if detail is None:
            return None
        raw = detail.raw.get("base")
        value = raw.get("material_used") if isinstance(raw, Mapping) else None
        return value if isinstance(value, str) else None

    @property
    def print_time_total_minutes(self) -> int | None:
        base = self._base
        minutes = base.print_totaltime_minutes if base is not None else None
        return int(minutes) if minutes is not None else None

    @property
    def print_count_total(self) -> int | None:
        base = self._base
        return base.print_count if base is not None else None

    # -- the cloud job's extras (BEHAVIOUR §2.3, §2.11) ------------------------

    @property
    def cloud_job(self) -> CloudJob | None:
        cloud = self._cloud()
        if cloud is None or cloud.job is None or self.job is None:
            return None
        return cloud.job if cloud.job.id == self.job_task_id else None

    @property
    def job_paints(self) -> tuple[PaintInfo, ...]:
        """The running job's per-material breakdown (BEHAVIOUR §3.5).

        From the cloud job's slice data; when that has none, from the
        ``getSliceParam`` reply the printer pushed for this job (Beta 6,
        D26). LAN jobs carry none.
        """
        job = self.cloud_job
        if job is not None and job.slice_param and job.slice_param.paint_infos:
            return job.slice_param.paint_infos
        cloud = self._cloud()
        if cloud is None or cloud.slice_param is None or self.job is None:
            return ()
        task = cloud.slice_param_task
        if task != self.job_task_id:
            return ()  # another job's, or one bound to no job and now one runs
        return cloud.slice_param.paint_infos

    @property
    def job_paint_shares(self) -> dict[int, float]:
        """The job's split between colours (BEHAVIOUR §3.5 step 3).

        ``filament_used`` summed per ``paint_index`` from the slice data,
        non-positive entries ignored, as shares summing to 1. LAN jobs carry
        no breakdown.
        """
        grams: dict[int, float] = {}
        for info in self.job_paints:
            used = info.filament_used
            if used is None or used <= 0 or info.paint_index < 0:
                continue
            grams[info.paint_index] = grams.get(info.paint_index, 0.0) + float(used)
        total = sum(grams.values())
        return {index: value / total for index, value in grams.items()} if total else {}

    def _slots_across_units(self) -> list[tuple[int, AceSlot]]:
        """Every slot of the first two units, by its index across units
        (Beta 7, D36)."""
        return [
            (
                number * SLOTS_PER_BOX
                + (slot.index if slot.index is not None else position),
                slot,
            )
            for number in range(min(self.ace_count, 2))
            if (box := self.ace_box(number)) is not None
            for position, slot in enumerate(box.slots)
        ]

    @property
    def job_slot_map(self) -> dict[int, int] | None:
        """``{paint_index: slot index}`` for a job of several materials,
        by colour and material family (Beta 6, D29; Beta 8, D38); ``None``
        when that is not a clean one-to-one match."""
        if len(self.job_paint_shares) < 2:
            return None
        slots = self._slots_across_units()
        if not slots:
            return None
        return paint_slot_map(self.job_paints, slots)

    @property
    def job_slot_pins(self) -> dict[int, int]:
        """``{paint_index: slot index}`` for the materials of a job of
        several that sit on exactly one reel (Beta 8, D38)."""
        if len(self.job_paint_shares) < 2:
            return {}
        return paint_slot_pins(self.job_paints, self._slots_across_units())

    @property
    def job_image_url(self) -> str | None:
        job = self.cloud_job
        return job.image_url if job is not None else None

    @property
    def job_z_thick(self) -> float | None:
        cloud = self._cloud()
        detail = cloud.job_detail if cloud is not None else None
        if detail is None or self.cloud_job is None:
            return None
        return _number(detail.z_thick)

    @property
    def job_end_time(self) -> int | None:
        job = self.cloud_job
        if job is None or not job.end_time or job.end_time <= 0:
            return None
        return job.end_time

    def resin_setting(self, name: str) -> Any:
        """A resin job value: ``model_hight``/``anti_count`` sit in the job's
        settings, the exposure values in its nested ``settings`` (B §3.1.1)."""
        job = self.cloud_job
        settings = job.settings if job is not None else None
        if settings is None:
            return None
        raw = settings.raw
        if name in ("model_hight", "anti_count"):
            return raw.get(name)
        nested = raw.get("settings")
        return nested.get(name) if isinstance(nested, Mapping) else None

    @property
    def download_progress(self) -> int | None:
        cloud = self._cloud()
        return cloud.download_progress if cloud is not None else None

    # -- camera (BEHAVIOUR §2.18) -------------------------------------------

    @property
    def camera_url(self) -> str:
        """The URL the printer named, else the default on the configured host."""
        return self.state.camera_url or f"http://{self.identity.host}:{CAMERA_PORT}/flv"

    @property
    def peripherals(self) -> dict[str, bool | None]:
        peripherals = self.state.peripherals
        if peripherals is None:
            return {"camera": None, "ace": None, "usb_disk": None}
        return {
            "camera": peripherals.camera,
            "ace": peripherals.ace,
            "usb_disk": peripherals.usb_disk,
        }

    # -- external holder (BEHAVIOUR §2.7) -----------------------------------

    @property
    def external_spool(self) -> ExternalSpool | None:
        """The holder, or ``None`` when absent.

        Keys as confirmed in DECISIONS round 2, Q3 (``id``, ``type``,
        ``color``, ``loaded``; PROTOCOL §7.2); ``material`` and
        ``external_shelves`` are also accepted.
        """
        raw = self.state.external_filament_box
        if raw is None:
            return None
        block: Mapping[str, Any] = raw
        nested = raw.get("external_shelves")
        if isinstance(nested, Mapping):
            block = nested
        box_id = block.get("id")
        material = block.get("type")
        if not isinstance(material, str) or not material.strip():
            material = block.get("material")
        material = material.strip() if isinstance(material, str) else None
        loaded_raw = block.get("loaded")
        if box_id is None and not material and loaded_raw is None:
            return None  # B34: an all-null block means no holder
        color = block.get("color")
        color_list = (
            list(color)
            if isinstance(color, list) and rgb_to_hex(color) is not None
            else None
        )
        return ExternalSpool(
            material=material or None,
            color=color_list,
            loaded=bool(loaded_raw) and not isinstance(loaded_raw, str),
        )

    # -- ACE (BEHAVIOUR §1.9, §2.8, §2.9) -----------------------------------

    @property
    def ace_count(self) -> int:
        return len(self.state.ace_boxes)

    @property
    def has_feeder_box(self) -> bool:
        """Box 0 is the printer's built-in feeder (Kobra X with an ACE, D30).

        This decides how feeds are matched to a box; the device's name has
        its own rule, :attr:`names_feeder_box`.
        """
        return is_feeder_layout(self.identity.model_id, self.ace_count)

    @property
    def names_feeder_box(self) -> bool:
        """The first box's device is named the built-in feeder: on a Kobra
        X, also when it is the only box (D30, Beta 15 D48). Naming only."""
        return self.identity.model_id == MODEL_ID_KOBRA_X

    @property
    def function_ids(self) -> tuple[int, ...]:
        cloud = self.cloud
        detail = cloud.detail if cloud is not None else None
        return detail.type_function_ids if detail is not None else ()

    @property
    def supported_functions(self) -> list[str]:
        """Names of the cloud's function ids; unknown ids left out (§2.14)."""
        return [FUNCTION_NAMES[i] for i in self.function_ids if i in FUNCTION_NAMES]

    @property
    def supports_ace(self) -> bool:
        """Function 2006 in the cloud's list, or an ACE has reported (§1.7)."""
        return FUNCTION_ID_MULTI_COLOR_BOX in self.function_ids or self.ace_count > 0

    def ace_box(self, index: int) -> AceBox | None:
        """The box at place ``index`` in the printer's box list: 0 is the
        first ACE, 1 the second, whatever ids they carry (Beta 15, D48)."""
        boxes = self.state.ace_boxes
        return boxes[index] if 0 <= index < len(boxes) else None

    def box_place[F: int | None](self, box_id: int | None, fallback: F) -> int | F:
        """The place of the known box a report or record names by
        ``box_id``, else ``fallback`` (:func:`place_of_id`, D48)."""
        return place_of_id([box.id for box in self.state.ace_boxes], box_id, fallback)

    def cloud_unit(self, index: int) -> AceUnit | None:
        """The cloud's record of the box at place ``index`` (D48).

        The record carrying that box's id, when the id is the box's alone
        and one record carries it; where ids cannot tell (no id, or one
        shared), the record at the same place. A box the cloud does not
        list has none.
        """
        cloud = self._cloud()
        box = self.ace_box(index)
        if cloud is None or box is None:
            return None
        units = cloud.ace_units
        if self.box_place(box.id, None) == index:
            matches = [unit for unit in units if unit.id == box.id]
            if len(matches) == 1:
                return matches[0]
            if not matches:
                return None
        return cloud.ace_unit(index)

    def ace_firmware_place(self, record_index: int, box_id: int | None) -> int:
        """The box an ACE firmware record (the ``record_index``-th of the
        printer record's list, naming ``box_id``) describes: the known box
        with that id, else the record's own place (D48)."""
        return self.box_place(box_id, record_index)

    def ace_firmware_record(self, index: int) -> FirmwareInfo | None:
        """The printer record's firmware entry of the box at place ``index``
        (D48)."""
        cloud = self._cloud()
        detail = cloud.detail if cloud is not None else None
        if detail is None:
            return None
        for record_index, info in enumerate(detail.ace_firmware):
            if self.ace_firmware_place(record_index, info.box_id) == index:
                return info
        return None

    def ace_loaded_slot_index(self, index: int) -> int | None:
        """0-based slot feeding the printer.

        The slot the printer's last feed report named wins (D10, D13; see
        :func:`box_and_slot_for_feed`) until the box reports a new one of
        its own. First ACE only: when ``loaded_slot`` reads -1, the slot
        whose own status is 5 is taken instead (B15), within the limits of
        :meth:`_status_loaded_slot` (Beta 10, D43). The second ACE has no
        fallback.
        """
        box = self.ace_box(index)
        if box is None:
            return None
        if index in self.fed_slots:
            return self.fed_slots[index]
        raw = box.loaded_slot_raw
        if raw is not None and raw >= 0:
            return raw
        return self._status_loaded_slot(box) if index == 0 else None

    def _status_loaded_slot(self, box: AceBox) -> int | None:
        """The B15 fallback for a box whose own ``loaded_slot`` reads -1.

        On an ACE 2 Pro every slot holding a reel reads status 5, feeding or
        not, so a status-5 slot names the feeding slot only when it is the
        box's one slot in status 5, and only while no other unit of the
        printer reports its own ``loaded_slot``: every unit feeds the one
        nozzle (Beta 10, D43).
        """
        for other in self.state.ace_boxes:
            raw = other.loaded_slot_raw
            if other is not box and raw is not None and raw >= 0:
                return None
        loaded = [
            slot.index if slot.index is not None else position
            for position, slot in enumerate(box.slots)
            if slot.status == SLOT_STATUS_LOADED
        ]
        return loaded[0] if len(loaded) == 1 else None

    def note_feed(self, feed: FilamentFeed) -> None:
        """The printer said which filament now feeds it (D4, D10, D13)."""
        if feed.source is FeedSource.ACE:
            self.ace_feed_seen = True
        boxes = self.state.ace_boxes
        hit = box_and_slot_for_feed(
            feed,
            boxes,
            model_id=self.identity.model_id,
            ace_fitted=self.ace_feed_seen,
        )
        if hit is None:
            return  # unchanged: a wrong slot is worse than a stale one
        position, slot = hit
        self.fed_slots = {
            index: (slot if index == position else None) for index in range(len(boxes))
        }

    def note_box_report(self, boxes: tuple[AceBox, ...]) -> None:
        """A box report from the printer itself (LAN or cloud MQTT).

        A box whose ``loaded_slot`` differs from the one it last reported
        speaks for itself again; a repeat of a stale value does not (the
        Kobra X stops updating it during a print, D4).
        """
        for box in boxes:
            if box.id is None or box.loaded_slot_raw is None:
                continue
            previous = self.reported_loaded_slots.get(box.id)
            self.reported_loaded_slots[box.id] = box.loaded_slot_raw
            if previous is not None and previous != box.loaded_slot_raw:
                place = self.box_place(box.id, None)
                if place is not None:
                    self.fed_slots.pop(place, None)

    def ace_slot(self, index: int, slot_number: int) -> AceSlot | None:
        """Slot ``slot_number`` (1-based) of ACE ``index``."""
        box = self.ace_box(index)
        if box is None:
            return None
        for position, slot in enumerate(box.slots):
            slot_index = slot.index if slot.index is not None else position
            if slot_index == slot_number - 1:
                return slot
        return None

    def slot_at(self, index: int) -> AceSlot | None:
        """The slot at ``index`` across units (box * 4 + slot, Beta 7, D36)."""
        if index < 0:
            return None
        box, slot = divmod(index, SLOTS_PER_BOX)
        return self.ace_slot(box, slot + 1)

    @property
    def ace_loaded_slots(self) -> tuple[int, ...]:
        """The loaded slot, as an index across units, of each of the first
        two units that reports one (Beta 7, D36).

        One entry: that slot feeds. None: no unit says. Two: both report one
        (a Kobra X's own feeder and the ACE behind it, D30), so which one
        feeds is not known and nothing is guessed.
        """
        loaded: list[int] = []
        for box in range(min(self.ace_count, 2)):
            slot = self.ace_loaded_slot_index(box)
            if slot is not None and slot >= 0:
                loaded.append(box * SLOTS_PER_BOX + slot)
        return tuple(loaded)

    @property
    def ace_feeding_slot(self) -> int | None:
        """The slot index across units that feeds, when exactly one unit
        reports a loaded slot (D36)."""
        loaded = self.ace_loaded_slots
        return loaded[0] if len(loaded) == 1 else None

    @staticmethod
    def slot_is_empty(slot: AceSlot | None) -> bool:
        return slot is None or slot.edit_status == SLOT_EDIT_EMPTY

    def ace_temperature(self, index: int) -> int:
        box = self.ace_box(index)
        if box is None or box.temp is None:
            return 0
        return round(box.temp)

    def ace_humidity(self, index: int) -> float | None:
        """The drying report's humidity (D11), else the box's own; ``None``
        for 0, a box without a sensor (Beta 4, D22)."""
        box = self.ace_box(index)
        if box is None:
            return None
        drying = box.drying.humidity if box.drying is not None else None
        return _number(drying or box.humidity) or None

    def ace_model(self, index: int) -> str:
        box = self.ace_box(index)
        return ace_model_name(box.model_id if box is not None else None)

    def drying_value(self, index: int, name: str) -> float:
        """Drying figure; 0 when not drying or unreported (BEHAVIOUR §1.9)."""
        box = self.ace_box(index)
        drying = box.drying if box is not None else None
        if drying is None or not drying.is_drying:
            return 0
        value = getattr(drying, name)
        return value if value is not None else 0

    def drying_status_code(self, index: int) -> int | None:
        box = self.ace_box(index)
        drying = box.drying if box is not None else None
        return drying.status if drying is not None else None

    def is_drying(self, index: int) -> bool:
        return self.drying_status_code(index) == 1

    def ace_auto_feed(self, index: int) -> bool:
        box = self.ace_box(index)
        return bool(box.auto_feed) if box is not None else False

    def cloud_slot(
        self, index: int, slot: AceSlot, position: int
    ) -> AceSlotInfo | None:
        """The cloud's fuller record of a slot (colour group, icon, remaining)."""
        unit = self.cloud_unit(index)
        if unit is None:
            return None
        slot_index = slot.index if slot.index is not None else position
        return unit.slot(slot_index)

    def slot_attributes(
        self, index: int, slot: AceSlot, position: int
    ) -> dict[str, Any]:
        return slot_attributes(slot, position, self.cloud_slot(index, slot, position))

    def spool_info(self, index: int) -> list[dict[str, Any]]:
        box = self.ace_box(index)
        if box is None:
            return []
        return [
            self.slot_attributes(index, slot, position)
            | {"material_type": slot.material}
            for position, slot in enumerate(box.slots)
        ]

    def box_info(self, index: int) -> dict[str, Any] | None:
        box = self.ace_box(index)
        if box is None:
            return None
        loaded = self.ace_loaded_slot_index(index)
        unit = self.cloud_unit(index)
        feed_status: Any = box.feed_status
        if unit is not None:
            feed = unit.feed_status
            feed_status = {
                "code": feed.code,
                "type": feed.type,
                "current_status": feed.current_status,
                "slot": feed.slot_index + 1 if feed.slot_index >= 0 else None,
            }
        return {
            "box_id": box.id,
            "model_id": box.model_id,
            "status": box.status,
            "temperature": box.temp,
            "humidity": self.ace_humidity(index),  # null until real (D25)
            "auto_feed": bool(box.auto_feed),
            "loaded_slot": loaded + 1 if loaded is not None else None,
            "feed_status": feed_status,
        }

    def ace_material(self, index: int, feeding_slot: int | None) -> str | None:
        """Material "in the ACE" for drying defaults (BEHAVIOUR §3.11, B11)."""
        loaded = self.ace_loaded_slot_index(index)
        if loaded is None and index == 0:
            loaded = feeding_slot
        if loaded is not None:
            slot = self.ace_slot(index, loaded + 1)
            if slot is not None and slot.material:
                return slot.material
        box = self.ace_box(index)
        for slot in box.slots if box is not None else ():
            if not self.slot_is_empty(slot) and slot.material:
                return slot.material
        return None


def note_printer_report(printer: Printer, report: Report) -> None:
    """What a printer's own report says about the loaded slot (D10-D13).

    LAN reports and the LAN-shaped bodies of the cloud MQTT come here; a
    cloud refresh never does (D12).
    """
    if isinstance(report, PrintReport | ExternalFilamentBoxReport):
        if report.feed is not None:
            printer.note_feed(report.feed)
    elif (
        isinstance(report, MultiColorBoxReport)
        and report.boxes
        and not (report.envelope.is_error or report.envelope.is_failed)
    ):
        printer.note_box_report(report.boxes)


def slot_attributes(
    slot: AceSlot, position: int, cloud: AceSlotInfo | None = None
) -> dict[str, Any]:
    """Attributes of an ACE slot (BEHAVIOUR §2.8).

    The cloud's record adds the colour group of a multi-colour reel, the
    icon type and Anycubic's remaining figure; LAN reports carry none of them.
    """
    color = list(slot.color) if slot.color is not None else None
    color_hex = rgb_to_hex(slot.color)
    slot_index = slot.index if slot.index is not None else position
    group: list[list[int]] = [[*color, 255]] if color is not None else []
    colors_hex = [color_hex] if color_hex else []
    icon_type: int | None = None
    consumables: Any = None
    if cloud is not None:
        if cloud.color_group:
            group = [list(entry) for entry in cloud.color_group]
            colors_hex = [
                hex_value
                for entry in cloud.color_group
                if (hex_value := rgb_to_hex(list(entry[:3]))) is not None
            ]
        icon_type = cloud.icon_type
        consumables = cloud.consumables_percent
    return {
        "slot": slot_index + 1,
        "color": color,
        "color_hex": color_hex,
        "colors_hex": colors_hex,
        "color_group": group,
        "is_multi_color": len(colors_hex) > 1,
        "sku": slot.sku or None,
        "status": slot.status,
        "spool_loaded": slot.status == SLOT_STATUS_LOADED,
        "edit_status": slot.edit_status,
        "icon_type": icon_type,
        "consumables_percent": consumables,
    }
