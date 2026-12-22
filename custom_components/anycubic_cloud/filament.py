"""Estimating how much filament is left on each ACE spool.

The ACE has no sensor for this -- Anycubic's own `consumables_percent` field
reads zero on every slot -- so the figure is derived from what the printer
reports it has actually extruded.

The authoritative number is `settings.supplies_usage`: millimetres of filament
the printer really pushed through, which the cloud records per print job. It is
better than the slicer's estimate in three ways that matter here:

* it includes purge and priming waste, which the slice figure omits;
* it reflects what a cancelled print actually used, not what it would have;
* it is present even for jobs sliced outside the cloud.

Millimetres are converted to grams using the filament's density, and split
between slots using the slicer's per-slot breakdown when a job used more than
one colour.

The result is an estimate and is labelled as one. It cannot see filament used
outside Home Assistant's view of the printer, and it assumes 1.75 mm filament.
"""

from __future__ import annotations

import math
import re
from typing import Any

# Grams per cubic centimetre. Values are the usual published figures for
# printing filament; a spool that differs slightly moves the estimate by about
# as much as the density differs, which is well inside the error of guessing a
# spool's starting weight.
FILAMENT_DENSITY_G_CM3: dict[str, float] = {
    "PLA": 1.24,
    "PLA+": 1.24,
    "PLA-SE": 1.24,
    "PETG": 1.27,
    "ABS": 1.04,
    "ASA": 1.07,
    "PC": 1.20,
    "PA": 1.14,
    "PAHT-CF": 1.30,
    "PACF": 1.30,
    "HIPS": 1.04,
    "TPU": 1.21,
}
# Used when the material is unknown. PLA and PETG are the common cases and sit
# either side of this, so the worst case is a couple of percent out.
DEFAULT_DENSITY_G_CM3 = 1.24

# Anycubic printers take 1.75 mm filament.
FILAMENT_DIAMETER_MM = 1.75

# A full spool, when the user hasn't said otherwise.
DEFAULT_SPOOL_WEIGHT_G = 1000.0

# Where the baseline for the rate is taken. Before this there is barely any
# printing to measure a rate from.
MIN_PROGRESS_FOR_FORECAST_PCT = 3.0

# How much progress must pass after the baseline before a rate is trusted.
# Measured on a real print: too small a window and normal variation between
# layers swamps the rate.
MIN_PROGRESS_SPAN_PCT = 5.0

# Filaments loaded with abrasive fill. These chew through a brass nozzle in
# tens of hours where PLA would barely mark it, so the wear that matters is
# how much of THIS went through -- not how long the printer has been running.
ABRASIVE_MARKERS = ("CF", "GF", "CARBON", "GLASS", "GLOW", "GLITTER", "WOOD", "METAL")


def density_for_material(material: str | None) -> float:
    """Density for a material name as the printer reports it."""
    if not material:
        return DEFAULT_DENSITY_G_CM3

    return FILAMENT_DENSITY_G_CM3.get(
        str(material).strip().upper(), DEFAULT_DENSITY_G_CM3
    )


def mm_to_grams(length_mm: float | None, material: str | None = None) -> float:
    """Convert a length of filament to its weight."""
    if not length_mm or length_mm <= 0:
        return 0.0

    radius_cm = (FILAMENT_DIAMETER_MM / 10) / 2
    volume_cm3 = math.pi * radius_cm**2 * (length_mm / 10)

    return volume_cm3 * density_for_material(material)


def slot_shares(paint_infos: list[dict[str, Any]] | None) -> dict[int, float]:
    """How a job's filament divided between ACE slots, as fractions summing to 1.

    The slicer reports grams per colour along with the slot it came from, which
    is the only per-slot breakdown available. The proportions are applied to the
    printer's actual total, so purge waste is shared out rather than lost.
    """
    if not paint_infos:
        return {}

    weights: dict[int, float] = {}

    for entry in paint_infos:
        if not isinstance(entry, dict):
            continue
        index = entry.get("paint_index")
        used = entry.get("filament_used")
        if not isinstance(index, int) or not isinstance(used, (int, float)):
            continue
        if used > 0:
            weights[index] = weights.get(index, 0.0) + float(used)

    total = sum(weights.values())

    if total <= 0:
        return {}

    return {index: value / total for index, value in weights.items()}


def fed_shares(fed_mm: dict[Any, Any] | None) -> dict[int, float]:
    """How a job's filament divided between slots, as watched while it ran.

    Each rise in the printer's filament used is credited to the slot feeding
    at the time, so this is measured rather than read off the slicer -- but
    sampled once a refresh, so it is approximate where colours change often.
    """
    if not isinstance(fed_mm, dict):
        return {}

    weights: dict[int, float] = {}

    for key, value in fed_mm.items():
        try:
            index = int(key)
        except (TypeError, ValueError):
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 and index >= 0:
            weights[index] = weights.get(index, 0.0) + float(value)

    total = sum(weights.values())

    if total <= 0:
        return {}

    return {index: value / total for index, value in weights.items()}


def _same_colour(a: Any, b: Any) -> bool:
    if not isinstance(a, (list, tuple)) or not isinstance(b, (list, tuple)):
        return False
    if len(a) < 3 or len(b) < 3:
        return False
    return [int(x) for x in a[:3]] == [int(x) for x in b[:3]]


def _material_family(material: Any) -> str:
    """The plastic a material name starts with: "PLA High Speed" is PLA."""
    name = str(material).strip(" ;").upper()
    return re.split(r"[\s+\-_/]", name, maxsplit=1)[0]


def _same_material(a: Any, b: Any) -> bool:
    """Both named and of one family, ignoring case and a stray ';'.

    The slicer names the plastic and the ACE names the product: a job asks
    for "PLA" and the reel that fed it reads "PLA High Speed" (#51). Held to
    the full name, no colour on such a reel ever matched its slot.
    """
    if not a or not b:
        return True
    return _material_family(a) == _material_family(b)


def _slots_holding(
    entry: dict[str, Any],
    slot_colours: dict[int, Any],
    slot_materials: dict[int, str | None],
) -> list[int]:
    """The slots whose reel is one of a job's materials, by colour and plastic."""
    return [
        slot
        for slot, colour in slot_colours.items()
        if _same_colour(colour, entry.get("paint_color"))
        and _same_material(slot_materials.get(slot), entry.get("material_type"))
    ]


def map_paints_to_slots(
    paint_infos: list[dict[str, Any]] | None,
    slot_colours: dict[int, Any] | None,
    slot_materials: dict[int, str | None] | None = None,
) -> dict[int, int] | None:
    """Which ACE slot fed each of a job's materials, by colour and material.

    A multi-colour job reports its materials by ``paint_index`` -- their
    position in the slicer's list -- not by the ACE slot that fed them. That
    only coincides when the file's colours happen to sit in slot order; when
    they don't, the grams went to the wrong reels (#47). The slicer maps each
    material to the slot holding that colour, so the same match recovers it.

    Returns ``{paint_index: slot_index}`` only when every material matches
    exactly one slot and no two share a slot; otherwise None, and the caller
    keeps the old reading rather than guess.
    """
    if not paint_infos or not slot_colours:
        return None

    materials = slot_materials or {}
    mapping: dict[int, int] = {}

    for entry in paint_infos:
        if not isinstance(entry, dict):
            continue
        index = entry.get("paint_index")
        used = entry.get("filament_used")
        if not isinstance(index, int) or not isinstance(used, (int, float)) or used <= 0:
            continue

        candidates = _slots_holding(entry, slot_colours, materials)
        if len(candidates) > 1 and index in candidates:
            # Two reels of the same colour: the slicer's order is the tiebreak.
            candidates = [index]
        if len(candidates) != 1:
            return None
        mapping[index] = candidates[0]

    if not mapping or len(set(mapping.values())) != len(mapping):
        return None

    return mapping


def pin_paints_to_slots(
    paint_infos: list[dict[str, Any]] | None,
    slot_colours: dict[int, Any] | None,
    slot_materials: dict[int, str | None] | None = None,
) -> dict[int, int]:
    """The materials of a job that sit on exactly one reel, and which.

    ``map_paints_to_slots`` is all or nothing: one colour that matches no
    reel and it has no answer for any of them. But a job whose black is the
    very colour one reel reads as was fed its black from that reel, whatever
    its white turned out to be. Returns ``{paint_index: slot_index}`` for
    just those; two materials that point at one slot settle neither.
    """
    if not paint_infos or not slot_colours:
        return {}

    materials = slot_materials or {}
    pins: dict[int, int] = {}

    for entry in paint_infos:
        if not isinstance(entry, dict):
            continue
        index = entry.get("paint_index")
        used = entry.get("filament_used")
        if not isinstance(index, int) or not isinstance(used, (int, float)) or used <= 0:
            continue

        candidates = _slots_holding(entry, slot_colours, materials)
        if len(candidates) == 1:
            pins[index] = candidates[0]

    claimed = list(pins.values())

    return {index: slot for index, slot in pins.items() if claimed.count(slot) == 1}


def _shares_from_pins(
    shares: dict[int, float],
    pins: dict[int, int],
    measured: dict[int, float],
    slots_with_reels: set[int],
) -> dict[int, float]:
    """Split a job between the reels some of its colours are certain of.

    Each pinned material goes to its reel at the slicer's share. What is
    left is divided between the other slots the job was seen drawing from,
    in the proportions it was seen. With nothing seen for the rest, the
    slicer's own numbering stands in as it always has, but only where that
    is a slot with a reel in it that no pinned material has taken; a share
    with nowhere honest to go is left uncharged.
    """
    result = {slot: shares[index] for index, slot in pins.items() if index in shares}
    taken = set(pins.values())
    rest = {index: share for index, share in shares.items() if index not in pins}
    rest_total = sum(rest.values())

    if rest_total <= 0:
        return result

    others = {slot: share for slot, share in measured.items() if slot not in taken}
    others_total = sum(others.values())

    if others_total > 0:
        for slot, share in others.items():
            result[slot] = result.get(slot, 0.0) + rest_total * share / others_total
        return result

    for index, share in rest.items():
        if index in slots_with_reels and index not in taken:
            result[index] = result.get(index, 0.0) + share

    return result


def attribute_job_to_slots(
    supplies_usage_mm: float | None,
    paint_infos: list[dict[str, Any]] | None,
    slot_materials: dict[int, str | None] | None = None,
    loaded_slot: int | None = None,
    slot_colours: dict[int, Any] | None = None,
    fed_mm: dict[Any, Any] | None = None,
) -> dict[int, float]:
    """Split one job's real filament use between the slots that supplied it.

    Returns grams per slot index. An empty result means the job could not be
    attributed -- better to record nothing than to charge it to the wrong spool.

    ``fed_mm`` is what the job was seen drawing from each slot while it ran
    (see ``fed_shares``). It settles a multi-colour job whose colours match no
    slot exactly.
    """
    if not supplies_usage_mm or supplies_usage_mm <= 0:
        return {}

    materials = slot_materials or {}
    shares = slot_shares(paint_infos)

    # `paint_index` numbers the materials within the slicer's list for a job,
    # not the ACE slots they were drawn from. On a single-material print it is
    # therefore always 0 -- which is not a statement that slot 1 fed the job,
    # and reading it as one charged every such print to the wrong spool.
    # With one material there is nothing to apportion anyway, so the slot the
    # printer reports as feeding is both simpler and correct.
    if len(shares) <= 1 and loaded_slot is not None and loaded_slot >= 0:
        shares = {loaded_slot: 1.0}

    elif len(shares) > 1:
        # Several materials: put each on the slot holding its colour, when
        # that is unambiguous. Otherwise paint_index stands in for the slot,
        # as it always has.
        mapping = map_paints_to_slots(paint_infos, slot_colours, materials)
        if mapping is not None:
            shares = {mapping[index]: share for index, share in shares.items() if index in mapping}
        else:
            measured = fed_shares(fed_mm)
            pins = pin_paints_to_slots(paint_infos, slot_colours, materials)

            if len(measured) > 1 and set(pins.values()) <= set(measured):
                # The slicer's colours are the file's, not the reels': a
                # Kobra 4 job asked for (255, 255, 0) from a reel the ACE
                # reads as (253, 219, 39), so nothing matched. And its list
                # runs past four on a two-unit printer (#51), so paint_index
                # is no slot at all. What the job was seen drawing from each
                # slot is the real split. One slot seen is not a split of a
                # multi-colour job -- a short print between refreshes -- so
                # that falls through as before.
                shares = measured
            elif pins:
                # A colour that sits on exactly one reel came from it, seen
                # or not. A #51 job drew its black from the second unit, was
                # only seen drawing from the first, and the black was charged
                # to the first unit's reels with the rest.
                shares = _shares_from_pins(shares, pins, measured, set(slot_colours or {}))
            elif slot_colours is not None:
                # Nothing settles it, so paint_index stands in for the slot as
                # it always has -- but only where that is a slot with a reel.
                # A #51 job listed materials 8 to 12, matched no reel and was
                # seen drawing from one slot at most: its grams went to slots
                # that don't exist, and a restart then dropped them. A share
                # with nowhere honest to go is left uncharged, and a job with
                # none left is not charged to the loaded slot either.
                shares = {index: share for index, share in shares.items() if index in slot_colours}
                if not shares:
                    return {}

    if not shares:
        # Nothing to go on: no breakdown, and no idea which slot was loaded.
        if loaded_slot is None or loaded_slot < 0:
            return {}
        shares = {loaded_slot: 1.0}

    return {
        index: mm_to_grams(supplies_usage_mm * share, materials.get(index))
        for index, share in shares.items()
    }


def spool_signature(slot: dict[str, Any] | None) -> str | None:
    """A short fingerprint of what is in a slot, for spotting spool changes.

    Colour, material and SKU together are the only things that distinguish one
    spool from another, so a change in any of them is treated as a new spool and
    the consumption counter starts again.
    """
    if not slot:
        return None

    material = slot.get("material_type") or ""
    colour = slot.get("color_hex") or ""
    sku = slot.get("sku") or ""

    if not (material or colour or sku):
        return None

    return f"{material}|{colour}|{sku}"


def remaining_grams(spool_weight_g: float, used_g: float) -> float:
    """Filament left, never reported as less than empty."""
    return max(0.0, round(spool_weight_g - used_g, 1))


def remaining_percent(spool_weight_g: float, used_g: float) -> float | None:
    """Filament left as a percentage of a full reel.

    Measured against a full reel rather than against however much happened to
    be on this one when it was set up. A part-used spool entered as 334 g and
    now down to 283 g is 28% of a reel, not 85% -- and 85% next to a genuinely
    full slot reading 100% invites exactly the wrong decision about which one
    to start a long print on.

    A reel larger than the standard kilo is measured against its own size, so
    a 5 kg spool still reads 100% when full.
    """
    nominal = max(spool_weight_g, DEFAULT_SPOOL_WEIGHT_G)

    if nominal <= 0:
        return None

    return round(max(0.0, min(100.0, (spool_weight_g - used_g) / nominal * 100)), 1)


def job_grams_required(
    used_mm: float | None,
    progress_pct: float | None,
    material: str | None = None,
    baseline: tuple[float, float] | None = None,
) -> float | None:
    """What a running job will need in total, from what it has used so far.

    The printer reports both the filament it has extruded and how far through
    it is, which is all this needs -- no slicer estimate, so it works for jobs
    started at the printer's own screen too.

    ⚠ Dividing total used by progress does NOT work. A print begins with a
    purge and a prime that are a fixed cost, not part of the rate, so early on
    that ratio is wildly high. Measured on a real Kobra S1 job: at 5% it
    projected 125 g for a print that actually took ~52 g -- a 2.4x
    over-estimate, and a run-out warning that over-projects like that is worse
    than none at all.

    So the rate is measured *between two observations*, which cancels the
    fixed startup cost exactly. `baseline` is an earlier (used_mm, progress)
    pair; without one, or before enough progress has passed since it, there is
    no answer yet.
    """
    if not used_mm or used_mm <= 0:
        return None

    if progress_pct is None or progress_pct <= 0 or progress_pct > 100:
        return None

    if baseline is None:
        return None

    base_mm, base_pct = baseline

    if progress_pct - base_pct < MIN_PROGRESS_SPAN_PCT:
        return None

    grams_since = mm_to_grams(used_mm - base_mm, material)

    if grams_since <= 0:
        return None

    per_pct = grams_since / (progress_pct - base_pct)
    total = mm_to_grams(used_mm, material) + per_pct * (100 - progress_pct)

    return round(total, 1)


def runout_forecast(
    required_g: float | None,
    remaining_g: float | None,
) -> dict[str, float] | None:
    """Whether the loaded spool holds enough, and where it would run dry.

    Returns None when there isn't enough to say. Otherwise `shortfall_g` is
    zero for a job that fits, and `runs_out_at_pct` is the progress the spool
    would empty at -- 100 when it lasts.
    """
    if required_g is None or remaining_g is None or required_g <= 0:
        return None

    shortfall = max(0.0, required_g - remaining_g)
    runs_out_at = 100.0 if shortfall <= 0 else remaining_g / required_g * 100

    return {
        "required_g": round(required_g, 1),
        "remaining_g": round(remaining_g, 1),
        "shortfall_g": round(shortfall, 1),
        "runs_out_at_pct": round(min(100.0, runs_out_at), 1),
    }


# Anycubic stamps each slice with the date and time it was made, so the same
# model sliced twice has two different names. Everything after that stamp is
# the model, the plate and the settings -- which is what makes two jobs the
# same job.
_JOB_NAME_TIMESTAMP = re.compile(r"^\d{4}-\d{4}-")

# How many past prints of a model to average. Enough to absorb one odd run,
# few enough that changing a model's settings is reflected quickly.
JOB_HISTORY_SAMPLES = 5


def job_name_from_filename(filename: str | None) -> str | None:
    """The job name a printer's file path stands for.

    The printer reports a finished LAN job only by its file, for example
    `.3mf_temp/0622-1002-Model_plate(01)_PLA_0.2_45s.gcode`. Dropping the
    folder and the extension leaves what `normalise_job_name` expects, so a
    model's history is shared between prints started either way.
    """
    if not filename:
        return None

    base = str(filename).replace("\\", "/").rsplit("/", 1)[-1]
    stem = base.rsplit(".", 1)[0] if "." in base else base

    return stem or None


def normalise_job_name(name: str | None) -> str | None:
    """A job name that is the same for two prints of the same thing."""
    if not name:
        return None

    stripped = _JOB_NAME_TIMESTAMP.sub("", str(name).strip())

    return stripped or None


def history_estimate(samples: list[float] | None) -> float | None:
    """What this model has actually taken before, averaged.

    Measured on real prints: three runs of one model took 50.34, 49.49 and
    49.49 g -- a spread under 1%. That makes history far and away the best
    estimate available, and unlike anything derived from progress it is there
    before the first layer.
    """
    usable = [float(s) for s in (samples or []) if isinstance(s, (int, float)) and s > 0]

    if not usable:
        return None

    return round(sum(usable) / len(usable), 1)


# Manufacturer-recommended drying, as (temperature C, hours). Filament picks
# up moisture from the air and prints badly wet -- stringing, popping, weak
# layers -- and every material wants something different. The ACE already
# reports what is in each slot, so there is no reason to make anyone look
# these up.
#
# Temperatures stay under the glass transition of each material, because a
# spool that softens in the dryer is ruined.
DRYING_PROFILES: dict[str, tuple[int, int]] = {
    "PLA": (45, 6),
    "PLA+": (45, 6),
    "PLA-SE": (45, 6),
    "PETG": (65, 6),
    "ABS": (70, 4),
    "ASA": (70, 4),
    "PC": (70, 6),
    "PA": (70, 12),
    "PAHT-CF": (70, 12),
    "PACF": (70, 12),
    "HIPS": (65, 4),
    "TPU": (50, 8),
}
# Gentle enough not to harm anything, long enough to be worth running.
DEFAULT_DRYING_PROFILE = (45, 6)

# The hottest each ACE model will dry at, keyed by the model id it reports.
# An ACE Pro refuses anything above 55 C with code 11505, so the 65 C PETG
# profile never started on one (#42). Models not listed are sent what was
# asked for and the printer is left to say no.
ACE_MAX_DRYING_TEMPERATURE: dict[int, int] = {
    40001: 55,  # ACE Pro
}


def clamp_drying_temperature(temperature: int, model_id: int | None) -> int:
    """A drying temperature the ACE in question will accept."""
    limit = ACE_MAX_DRYING_TEMPERATURE.get(model_id) if model_id is not None else None

    if limit is None:
        return temperature

    return min(temperature, limit)


def drying_profile_for_material(material: str | None) -> tuple[int, int]:
    """Recommended (temperature C, duration minutes) for a material.

    Falls back to a profile safe for every filament here rather than
    guessing high -- too hot ruins a spool, too cool merely takes longer.
    """
    temperature, hours = DEFAULT_DRYING_PROFILE

    if material:
        temperature, hours = DRYING_PROFILES.get(
            str(material).strip().upper(), DEFAULT_DRYING_PROFILE
        )

    return temperature, hours * 60


def is_abrasive(material: str | None) -> bool:
    """Whether a filament wears the nozzle unusually fast.

    Matched on the name the printer reports, which is all there is to go on --
    generous by design, since under-reporting wear is the more expensive
    mistake and a false positive only inflates a maintenance counter.
    """
    if not material:
        return False

    name = str(material).strip().upper()

    return any(marker in name for marker in ABRASIVE_MARKERS)


def cost_of(grams: float | None, price_per_kg: float | None) -> float | None:
    """What a quantity of filament cost, or None if the price isn't known."""
    if not grams or grams <= 0 or not price_per_kg or price_per_kg <= 0:
        return None

    return round(grams / 1000 * price_per_kg, 2)
