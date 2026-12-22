"""Applying what the cloud says to a printer (BEHAVIOUR §1-§2, PROTOCOL C §6.13).

Pure functions over :class:`~.model.Printer`: the HTTP printer record and job
of each cloud poll, and each pushed cloud MQTT message. Both write the same
printer; the last writer wins. No I/O happens here.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from anycubic_cloud_client import (
    AxisMoveUpdate,
    CurrentFilamentUpdate,
    FilamentStep,
    FileListUpdate,
    FirmwareReport,
    OnlineUpdate,
    PrintUpdate,
    VideoUpdate,
    WorkStatusUpdate,
)
from anycubic_lan import FeedSource, FilamentFeed, Job, PrintStatus

from .model import (
    DEVICE_OFFLINE,
    DEVICE_ONLINE,
    WORK_BUSY,
    WORK_FREE,
    CloudData,
    ace_box_from_cloud,
    lan_job_from_cloud,
    merge_cloud_job,
    note_printer_report,
    polled_elapsed,
)

if TYPE_CHECKING:
    from anycubic_cloud_client import (
        AceUnit,
        CloudMessage,
        Job as CloudJob,
        JobDetail,
        PrinterDetail,
        PrinterSummary,
    )
    from anycubic_lan import AceBox

    from .model import Printer


@dataclass(slots=True)
class MessageOutcome:
    """What a pushed message changed that the coordinator acts on."""

    print_started: bool = False
    """The printer went from free to busy: refresh 5 s later (§5.1)."""


def ensure_cloud(printer: Printer) -> CloudData:
    if printer.cloud is None:
        printer.cloud = CloudData()
    return printer.cloud


def apply_detail(printer: Printer, detail: PrinterDetail) -> None:
    """One poll's printer record (E6): online/busy, temperatures, the units
    it names (by ``id``, Beta 8, D37), the external holder and firmware
    (PROTOCOL C §6.13)."""
    cloud = ensure_cloud(printer)
    cloud.detail = detail
    cloud.removed = False
    cloud.device_status = detail.device_status
    cloud.work_status = detail.is_printing
    identity = printer.identity
    if detail.name:
        identity.name = detail.name
    if detail.model:
        identity.model_name = detail.model
    if detail.machine_type is not None:
        identity.model_id = detail.machine_type
    if detail.base.material_type:
        identity.material_type = detail.base.material_type
    if detail.key:
        identity.key = detail.key
    state = printer.state
    temperatures = state.temperatures
    if detail.nozzle_temp is not None:
        temperatures = replace(temperatures, nozzle=detail.nozzle_temp)
    if detail.hotbed_temp is not None:
        temperatures = replace(temperatures, bed=detail.hotbed_temp)
    changes: dict[str, object] = {"temperatures": temperatures}
    if detail.chamber_temp is not None:  # 0 without a sensor (Beta 4, D21)
        changes["temperatures"] = replace(temperatures, chamber=detail.chamber_temp)
        changes["has_chamber"] = state.has_chamber or bool(detail.chamber_temp)
    if detail.raw.get("multi_color_box") is not None:
        changes["ace_boxes"] = _merged_units(printer, detail.ace_units)
    if "external_shelves" in detail.raw:
        holder = detail.raw.get("external_shelves")
        changes["external_filament_box"] = (
            dict(holder) if isinstance(holder, dict) else None
        )
    printer.state = replace(state, **changes)  # type: ignore[arg-type]
    cloud.firmware.apply_cloud_record(detail.firmware)
    for index, info in enumerate(detail.ace_firmware):
        # Kept by the place of the box the entry names (D48).
        place = printer.ace_firmware_place(index, info.box_id)
        cloud.ace_progress(place).apply_cloud_record(info)


def wants_printer_list(printer: Printer) -> bool:
    """Whether the printer's units are read from its printer-list row (E4)
    on every poll: its record gives a second unit away, or more than one
    unit is already known (Beta 8, D37)."""
    cloud = printer.cloud
    detail = cloud.detail if cloud is not None else None
    if detail is not None and detail.has_several_ace_units:
        return True
    return len(printer.state.ace_boxes) > 1


def apply_printer_row(printer: Printer, row: PrinterSummary) -> None:
    """The printer's row of the printer list (E4): every unit, each with its
    own loaded slot (PROTOCOL B §2.1, §2.3.10; Beta 8, D37). It can only
    add: a row naming no unit changes nothing."""
    if not row.ace_units:
        return
    printer.state = replace(
        printer.state, ace_boxes=_merged_units(printer, row.ace_units)
    )


def _merged_units(printer: Printer, units: tuple[AceUnit, ...]) -> tuple[AceBox, ...]:
    """The known units, those ``units`` names updated and new ones added
    after them; never one taken away (PROTOCOL C §4.10, Beta 8 D37). A
    unit is matched to a known box by ``id``, any id (``-1`` included);
    where ids cannot match them (a unit without one, or two sharing one),
    by place (Beta 15, D48). The record's loaded slot goes stale during a
    print: once the printer has reported its own, a polled one does not put
    an older one back (D12)."""
    cloud = ensure_cloud(printer)
    cloud.ace_units = _merged(cloud.ace_units, units, lambda unit: unit.id)
    reported = printer.reported_loaded_slots
    polled = tuple(
        replace(box, loaded_slot_raw=reported[box.id])
        if box.id is not None and box.id in reported
        else box
        for box in map(ace_box_from_cloud, units)
    )
    return _merged(printer.state.ace_boxes, polled, lambda box: box.id)


def _merged[T](
    known: tuple[T, ...], named: tuple[T, ...], id_of: Callable[[T], int | None]
) -> tuple[T, ...]:
    """``known`` updated by ``named`` (:func:`_merged_units`)."""
    known_ids = [id_of(item) for item in known]
    named_ids = [id_of(item) for item in named]
    if None in known_ids:
        return named  # known boxes without ids cannot be matched (D37)
    if _distinct(known_ids) and _distinct(named_ids):
        by_id = dict(zip(named_ids, named, strict=True))
        return (
            *(
                by_id.pop(box_id, item)
                for box_id, item in zip(known_ids, known, strict=True)
            ),
            *by_id.values(),
        )
    return (*named, *known[len(named) :])  # ids cannot tell: by place (D48)


def _distinct(ids: list[int | None]) -> bool:
    return None not in ids and len(set(ids)) == len(ids)


def apply_job(printer: Printer, job: CloudJob | None, detail: JobDetail | None) -> None:
    """The printer's latest job from the job list, with its detail (§1.3).

    Over the cloud the job stays after the print ends; a printer with no job
    in the list has none.
    """
    cloud = ensure_cloud(printer)
    cloud.job = job
    if job is None:
        cloud.job_detail = None
        cloud.target_nozzle = cloud.target_hotbed = None
        printer.state = replace(printer.state, job=None)
        return
    if detail is not None:
        cloud.job_detail = detail
        cloud.target_nozzle = _float(detail.target_nozzle_temp)
        cloud.target_hotbed = _float(detail.target_hotbed_temp)
        if detail.speed_modes:
            cloud.speed_modes = tuple(
                {"description": option.title, "mode": option.mode}
                for option in detail.speed_modes
            )
    cloud.failure_reason = job.reason
    new = lan_job_from_cloud(job, detail)
    changes, elapsed = printer.polled_elapsed_time(
        new.task_id, polled_elapsed(job, printer.clock())
    )
    merged = merge_cloud_job(
        printer.state.job, replace(new, print_time=elapsed), polled=True
    )
    if changes and elapsed is None and merged.print_time is not None:
        merged = replace(merged, print_time=None)  # unknown (D42)
    printer.state = replace(printer.state, job=merged)


def mark_removed(printer: Printer) -> None:
    """The cloud reports the printer deleted (code 1007, B8)."""
    ensure_cloud(printer).removed = True


def apply_message(printer: Printer, message: CloudMessage) -> MessageOutcome:
    """One pushed message; a fault code is recorded even if nothing else is
    understood (B35)."""
    cloud = ensure_cloud(printer)
    outcome = MessageOutcome()
    was_busy = cloud.work_status == WORK_BUSY
    had_status = cloud.work_status is not None
    fault = message.fault
    if fault is not None:
        # Also a refused ACE order's code found in ``data`` (Beta 2, D2).
        cloud.record_code(message.kind, fault.code, fault.message)
    else:
        cloud.record_code(message.kind, message.code, message.msg)
    if message.report is not None:
        note_printer_report(printer, message.report)
        printer.state = printer.state.apply(message.report)
    update = message.update
    if isinstance(update, OnlineUpdate):
        cloud.device_status = DEVICE_ONLINE if update.online else DEVICE_OFFLINE
    elif isinstance(update, WorkStatusUpdate):
        cloud.work_status = int(update.work_status)
    elif isinstance(update, PrintUpdate):
        _apply_print(printer, cloud, update)
    elif isinstance(update, AxisMoveUpdate):
        printer.axis_move_state = update.state
    elif isinstance(update, FileListUpdate):
        if update.records is not None:  # no list in the reply: keep the last
            cloud.file_lists[update.source.value] = update.records
    elif isinstance(update, CurrentFilamentUpdate):
        if update.slot is not None:  # "" or malformed: keep the last slot (D13)
            printer.note_feed(
                FilamentFeed(FeedSource.CURRENT_FILAMENT, update.slot, box=update.box)
            )
    elif isinstance(update, VideoUpdate):
        cloud.video_state = update.state  # the camera reads it (D28)
    elif isinstance(update, FirmwareReport):
        # The topic's box number is the box's place, as anycubic-cloud-client
        # names it (``box_index``; D48, QUESTIONS B15-Q2).
        progress = (
            cloud.ace_progress(update.box_index) if update.is_ace else cloud.firmware
        )
        progress.apply_report(update)
    # A transition from "unknown" does not count (PROTOCOL C §6.12).
    outcome.print_started = (
        had_status and not was_busy and cloud.work_status == WORK_BUSY
    )
    return outcome


def _apply_print(printer: Printer, cloud: CloudData, update: PrintUpdate) -> None:
    """A ``print`` report (BEHAVIOUR §1.1 table, PROTOCOL C §4.4)."""
    if update.work_status is not None:
        cloud.work_status = int(update.work_status)
    if update.download_progress is not None:
        cloud.download_progress = update.download_progress
    if update.slice_param is not None:
        # A ``getSliceParam`` reply: its breakdown serves the job it names,
        # or, when it names none, the job running now and no later one
        # (Beta 6, D26).
        cloud.slice_param = update.slice_param
        task = update.task_id
        if task is None or task < 0:
            task = printer.job_task_id
        cloud.slice_param_task = task
    state = printer.state
    job_id = printer.job_task_id
    # Job fields only for the known job; a report for another task waits for
    # the next poll to bring that job in (G9).
    if update.applies_to(job_id):
        changes = update.job or Job()
        changes = replace(changes, task_id=None)
        if changes.print_time is not None:
            changes = replace(
                changes,
                print_time=printer.pushed_elapsed_time(job_id, changes.print_time),
            )
        if update.job_status is not None:
            status = PrintStatus(int(update.job_status))
            changes = replace(changes, print_status=status, print_status_raw=status)
        if update.pause is not None:
            changes = replace(changes, pause=bool(update.pause))
        state = replace(state, job=merge_cloud_job(state.job, changes, polled=False))
        if update.failure_reason:
            cloud.failure_reason = update.failure_reason
        if update.target_nozzle_temp is not None:
            cloud.target_nozzle = _float(update.target_nozzle_temp)
        if update.target_hotbed_temp is not None:
            cloud.target_hotbed = _float(update.target_hotbed_temp)
    if update.nozzle_temp is not None and update.hotbed_temp is not None:
        state = replace(
            state,
            temperatures=replace(
                state.temperatures, nozzle=update.nozzle_temp, bed=update.hotbed_temp
            ),
        )
    if update.fan_speed_pct is not None:
        state = replace(
            state, fans=replace(state.fans, fan_speed_pct=update.fan_speed_pct)
        )
    if update.print_speed_mode is not None:
        state = replace(state, speed_mode_raw=update.print_speed_mode)
    if update.print_speed_pct is not None:
        printer.print_speed_pct = round(update.print_speed_pct)
    printer.state = state
    if (channel := update.feeding_channel) is not None:
        # The filament now feeding, whatever the task (D4, D10).
        printer.note_feed(_feed(update, channel))


def _feed(update: PrintUpdate, channel: int) -> FilamentFeed:
    if update.filament_step is FilamentStep.ACE_FEEDING:
        return FilamentFeed(FeedSource.ACE, channel - 1, unit_no=update.unit_no)
    if update.filament_step is FilamentStep.PRINTER_FEEDING:
        return FilamentFeed(FeedSource.PRINTER_FEEDER, channel - 1)
    return FilamentFeed(FeedSource.CHANNEL, channel - 1)


def _float(value: float | None) -> float | None:
    return float(value) if value is not None else None


__all__ = [
    "WORK_FREE",
    "MessageOutcome",
    "apply_detail",
    "apply_job",
    "apply_message",
    "apply_printer_row",
    "ensure_cloud",
    "mark_removed",
    "wants_printer_list",
]
