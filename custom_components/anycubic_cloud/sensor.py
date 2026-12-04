"""Sensors for Anycubic Cloud Printers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    Platform,
    UnitOfEnergy,
    UnitOfLength,
    UnitOfMass,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import (
    ACE_SLOT_COUNT,
    ACE_TOTAL_SLOTS,
    ENTITY_ID_ACE_SLOT_,
    UNIT_LAYERS,
    PrinterEntityType,
)
from .entity import AnycubicCloudEntity, AnycubicCloudEntityDescription
from .helpers import (
    build_color_swatch_data_uri,
    printer_attributes_for_key,
    printer_state_for_key,
)

# All data comes from the shared coordinator, and writes go through the
# cloud API one request at a time, so no per-entity parallelism is wanted.
PARALLEL_UPDATES = 0

if TYPE_CHECKING:
    from .coordinator import AnycubicCloudDataUpdateCoordinator


@dataclass(frozen=True)
class AnycubicSensorEntityDescription(
    SensorEntityDescription, AnycubicCloudEntityDescription
):
    """Describes Anycubic Cloud sensor entity."""
    not_measured: bool = False


def _ace_slot_sensor_types(
    slot_numbers: range, entity_type: PrinterEntityType
) -> list[AnycubicSensorEntityDescription]:
    """The per-slot sensors, for one ACE unit's slots.

    The second unit's are slots 5-8 and live on its own device (#51).
    """
    return [
        *[
            AnycubicSensorEntityDescription(
                key=f"ace_slot_{slot_num}",
                translation_key=f"ace_slot_{slot_num}",
                printer_entity_type=entity_type,
                not_measured=True,
            )
            for slot_num in slot_numbers
        ],
        # Estimated, not measured: the ACE has no sensor for how full a spool is,
        # so these are derived from what the printer reports it has extruded.
        *[
            AnycubicSensorEntityDescription(
                key=f"ace_slot_{slot_num}_filament_remaining",
                translation_key=f"ace_slot_{slot_num}_filament_remaining",
                printer_entity_type=entity_type,
                native_unit_of_measurement=UnitOfMass.GRAMS,
                device_class=SensorDeviceClass.WEIGHT,
                suggested_display_precision=0,
                entity_registry_enabled_default=False,
            )
            for slot_num in slot_numbers
        ],
        # The grams charged to the reel in a slot so far. Steps once when a job
        # finishes, and drops back when the slot gets a different reel -- which
        # total-increasing statistics read as a meter reset, as they should.
        *[
            AnycubicSensorEntityDescription(
                key=f"ace_slot_{slot_num}_filament_used",
                translation_key=f"ace_slot_{slot_num}_filament_used",
                printer_entity_type=entity_type,
                native_unit_of_measurement=UnitOfMass.GRAMS,
                device_class=SensorDeviceClass.WEIGHT,
                state_class=SensorStateClass.TOTAL_INCREASING,
                suggested_display_precision=1,
                entity_registry_enabled_default=False,
            )
            for slot_num in slot_numbers
        ],
        *[
            AnycubicSensorEntityDescription(
                key=f"ace_slot_{slot_num}_filament_remaining_percent",
                translation_key=f"ace_slot_{slot_num}_filament_remaining_percent",
                printer_entity_type=entity_type,
                native_unit_of_measurement=PERCENTAGE,
                suggested_display_precision=0,
                entity_registry_enabled_default=False,
            )
            for slot_num in slot_numbers
        ],
    ]


PRIMARY_MULTI_COLOR_BOX_SENSOR_TYPES: list[AnycubicSensorEntityDescription] = list([
    AnycubicSensorEntityDescription(
        key="ace_current_temperature",
        translation_key="ace_current_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.ACE_PRIMARY,
    ),
    AnycubicSensorEntityDescription(
        key="ace_spools",
        translation_key="ace_spools",
        printer_entity_type=PrinterEntityType.ACE_PRIMARY,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="dry_status_target_temperature",
        translation_key="dry_status_target_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.ACE_PRIMARY,
    ),
    AnycubicSensorEntityDescription(
        key="dry_status_total_duration",
        translation_key="dry_status_total_duration",
        printer_entity_type=PrinterEntityType.ACE_PRIMARY,
    ),
    AnycubicSensorEntityDescription(
        key="dry_status_remaining_time",
        translation_key="dry_status_remaining_time",
        printer_entity_type=PrinterEntityType.ACE_PRIMARY,
    ),
    AnycubicSensorEntityDescription(
        key="ace_humidity",
        translation_key="ace_humidity",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.HUMIDITY,
        printer_entity_type=PrinterEntityType.ACE_PRIMARY,
        requires_reported_value=True,
    ),
    AnycubicSensorEntityDescription(
        key="axis_position_x",
        translation_key="axis_position_x",
        printer_entity_type=PrinterEntityType.PRINTER,
        native_unit_of_measurement=UnitOfLength.MILLIMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
    ),
    AnycubicSensorEntityDescription(
        key="axis_position_y",
        translation_key="axis_position_y",
        printer_entity_type=PrinterEntityType.PRINTER,
        native_unit_of_measurement=UnitOfLength.MILLIMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
    ),
    AnycubicSensorEntityDescription(
        key="axis_position_z",
        translation_key="axis_position_z",
        printer_entity_type=PrinterEntityType.PRINTER,
        native_unit_of_measurement=UnitOfLength.MILLIMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        suggested_display_precision=1,
        entity_registry_enabled_default=False,
    ),
    AnycubicSensorEntityDescription(
        key="external_spool_material",
        translation_key="external_spool_material",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
        entity_registry_enabled_default=False,
    ),
    AnycubicSensorEntityDescription(
        key="ace_loaded_slot",
        translation_key="ace_loaded_slot",
        printer_entity_type=PrinterEntityType.ACE_PRIMARY,
        not_measured=True,
    ),
    *_ace_slot_sensor_types(range(1, ACE_SLOT_COUNT + 1), PrinterEntityType.ACE_PRIMARY),
])


SECONDARY_MULTI_COLOR_BOX_SENSOR_TYPES: list[AnycubicSensorEntityDescription] = list([
    AnycubicSensorEntityDescription(
        key="secondary_ace_current_temperature",
        translation_key="secondary_ace_current_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.ACE_SECONDARY,
    ),
    AnycubicSensorEntityDescription(
        key="secondary_ace_humidity",
        translation_key="secondary_ace_humidity",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.HUMIDITY,
        printer_entity_type=PrinterEntityType.ACE_SECONDARY,
        requires_reported_value=True,
    ),
    AnycubicSensorEntityDescription(
        key="secondary_ace_loaded_slot",
        translation_key="secondary_ace_loaded_slot",
        printer_entity_type=PrinterEntityType.ACE_SECONDARY,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="secondary_ace_spools",
        translation_key="secondary_ace_spools",
        printer_entity_type=PrinterEntityType.ACE_SECONDARY,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="secondary_dry_status_target_temperature",
        translation_key="secondary_dry_status_target_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.ACE_SECONDARY,
    ),
    AnycubicSensorEntityDescription(
        key="secondary_dry_status_total_duration",
        translation_key="secondary_dry_status_total_duration",
        printer_entity_type=PrinterEntityType.ACE_SECONDARY,
    ),
    AnycubicSensorEntityDescription(
        key="secondary_dry_status_remaining_time",
        translation_key="secondary_dry_status_remaining_time",
        printer_entity_type=PrinterEntityType.ACE_SECONDARY,
    ),
    *_ace_slot_sensor_types(
        range(ACE_SLOT_COUNT + 1, ACE_TOTAL_SLOTS + 1), PrinterEntityType.ACE_SECONDARY
    ),
])

FDM_SENSOR_TYPES: list[AnycubicSensorEntityDescription] = list([
    AnycubicSensorEntityDescription(
        key="job_speed_mode",
        translation_key="job_speed_mode",
        printer_entity_type=PrinterEntityType.FDM,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="print_speed_pct",
        translation_key="print_speed_pct",
        printer_entity_type=PrinterEntityType.FDM,
    ),
    AnycubicSensorEntityDescription(
        key="fan_speed_pct",
        translation_key="fan_speed_pct",
        printer_entity_type=PrinterEntityType.FDM,
    ),
    AnycubicSensorEntityDescription(
        key="aux_fan_speed_pct",
        translation_key="aux_fan_speed_pct",
        native_unit_of_measurement=PERCENTAGE,
        printer_entity_type=PrinterEntityType.FDM,
    ),
    # The enclosure's own fan. It used to sit on the ACE device, but it runs
    # during a print with the ACE idle (#44): it belongs to the printer, and
    # only enclosed printers report it.
    AnycubicSensorEntityDescription(
        key="box_fan_level",
        translation_key="box_fan_level",
        printer_entity_type=PrinterEntityType.FDM,
        requires_reported_value=True,
    ),
    AnycubicSensorEntityDescription(
        key="chamber_temperature",
        translation_key="chamber_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.FDM,
        requires_reported_value=True,
    ),

    AnycubicSensorEntityDescription(
        key="curr_nozzle_temp",
        translation_key="curr_nozzle_temp",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.FDM,
    ),
    AnycubicSensorEntityDescription(
        key="curr_hotbed_temp",
        translation_key="curr_hotbed_temp",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.FDM,
    ),
    AnycubicSensorEntityDescription(
        key="target_nozzle_temp",
        translation_key="target_nozzle_temp",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.FDM,
    ),
    AnycubicSensorEntityDescription(
        key="target_hotbed_temp",
        translation_key="target_hotbed_temp",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        printer_entity_type=PrinterEntityType.FDM,
    ),
])

LCD_SENSOR_TYPES: list[AnycubicSensorEntityDescription] = list([
    AnycubicSensorEntityDescription(
        key="job_on_time",
        translation_key="job_on_time",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        printer_entity_type=PrinterEntityType.LCD,
    ),
    AnycubicSensorEntityDescription(
        key="job_off_time",
        translation_key="job_off_time",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        printer_entity_type=PrinterEntityType.LCD,
    ),
    AnycubicSensorEntityDescription(
        key="job_bottom_time",
        translation_key="job_bottom_time",
        native_unit_of_measurement=UnitOfTime.SECONDS,
        printer_entity_type=PrinterEntityType.LCD,
    ),
    AnycubicSensorEntityDescription(
        key="job_model_height",
        translation_key="job_model_height",
        native_unit_of_measurement=UnitOfLength.MILLIMETERS,
        printer_entity_type=PrinterEntityType.LCD,
    ),
    AnycubicSensorEntityDescription(
        key="job_anti_alias_count",
        translation_key="job_anti_alias_count",
        printer_entity_type=PrinterEntityType.LCD,
    ),
    AnycubicSensorEntityDescription(
        key="job_bottom_layers",
        translation_key="job_bottom_layers",
        native_unit_of_measurement=UNIT_LAYERS,
        printer_entity_type=PrinterEntityType.LCD,
    ),
    AnycubicSensorEntityDescription(
        key="job_z_up_height",
        translation_key="job_z_up_height",
        native_unit_of_measurement=UnitOfLength.MILLIMETERS,
        printer_entity_type=PrinterEntityType.LCD,
    ),
    AnycubicSensorEntityDescription(
        key="job_z_up_speed",
        translation_key="job_z_up_speed",
        printer_entity_type=PrinterEntityType.LCD,
    ),
    AnycubicSensorEntityDescription(
        key="job_z_down_speed",
        translation_key="job_z_down_speed",
        printer_entity_type=PrinterEntityType.LCD,
    ),
])

SENSOR_TYPES: list[AnycubicSensorEntityDescription] = list([
    AnycubicSensorEntityDescription(
        key="last_error_code",
        translation_key="last_error_code",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="last_error",
        translation_key="last_error",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="current_status",
        translation_key="current_status",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="file_list_local",
        translation_key="file_list_local",
        native_unit_of_measurement="files",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="file_list_udisk",
        translation_key="file_list_udisk",
        native_unit_of_measurement="files",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="file_list_cloud",
        translation_key="file_list_cloud",
        native_unit_of_measurement="files",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="job_name",
        translation_key="job_name",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="job_progress",
        translation_key="job_progress",
        native_unit_of_measurement=PERCENTAGE,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_time_elapsed",
        translation_key="job_time_elapsed",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_time_remaining",
        translation_key="job_time_remaining",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_state",
        translation_key="job_state",
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="job_eta",
        translation_key="job_eta",
        device_class=SensorDeviceClass.TIMESTAMP,
        printer_entity_type=PrinterEntityType.PRINTER,
        not_measured=True,
    ),
    AnycubicSensorEntityDescription(
        key="job_current_layer",
        translation_key="job_current_layer",
        native_unit_of_measurement=UNIT_LAYERS,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_total_layers",
        translation_key="job_total_layers",
        native_unit_of_measurement=UNIT_LAYERS,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_z_thick",
        translation_key="job_z_thick",
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_filament_used",
        translation_key="job_filament_used",
        native_unit_of_measurement=UnitOfLength.MILLIMETERS,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="material_used_total",
        translation_key="material_used_total",
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="print_time_total_hrs",
        translation_key="print_time_total_hrs",
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="print_count_total",
        translation_key="print_count_total",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    # Will the loaded reel see this print out? Derived from what the printer
    # has extruded against how far through it is, so it needs no slicer
    # estimate and answers within the first couple of percent -- while there is
    # still time to swap a spool, rather than finding out four hours in.
    AnycubicSensorEntityDescription(
        key="job_filament_required",
        translation_key="job_filament_required",
        native_unit_of_measurement=UnitOfMass.GRAMS,
        device_class=SensorDeviceClass.WEIGHT,
        suggested_display_precision=0,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_filament_shortfall",
        translation_key="job_filament_shortfall",
        native_unit_of_measurement=UnitOfMass.GRAMS,
        device_class=SensorDeviceClass.WEIGHT,
        suggested_display_precision=0,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_filament_runs_out_at",
        translation_key="job_filament_runs_out_at",
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    # Cost, priced from what you paid per reel. An unpriced reel leaves these
    # unknown rather than reporting a job as free.
    AnycubicSensorEntityDescription(
        key="job_cost",
        translation_key="job_cost",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="last_job_cost",
        translation_key="last_job_cost",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    # Electricity, from the energy meter the user points the integration at
    # (discussion #46). Created only once there is something to show, so
    # nobody without a meter configured gets five dead sensors.
    AnycubicSensorEntityDescription(
        key="job_energy",
        translation_key="job_energy",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        suggested_display_precision=3,
        not_measured=True,
        requires_reported_value=True,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="job_electricity_cost",
        translation_key="job_electricity_cost",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        not_measured=True,
        requires_reported_value=True,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="last_job_energy",
        translation_key="last_job_energy",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        suggested_display_precision=3,
        not_measured=True,
        requires_reported_value=True,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="last_job_electricity_cost",
        translation_key="last_job_electricity_cost",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        not_measured=True,
        requires_reported_value=True,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="last_job_total_cost",
        translation_key="last_job_total_cost",
        device_class=SensorDeviceClass.MONETARY,
        suggested_display_precision=2,
        not_measured=True,
        requires_reported_value=True,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="filament_cost_total",
        translation_key="filament_cost_total",
        device_class=SensorDeviceClass.MONETARY,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="last_job_filament",
        translation_key="last_job_filament",
        native_unit_of_measurement=UnitOfMass.GRAMS,
        device_class=SensorDeviceClass.WEIGHT,
        suggested_display_precision=0,
        entity_registry_enabled_default=False,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    # Nozzle wear counted in filament pushed through rather than hours run:
    # abrasive fill is what actually wears a nozzle, and the material of every
    # job is already known here.
    AnycubicSensorEntityDescription(
        key="nozzle_abrasive_filament",
        translation_key="nozzle_abrasive_filament",
        native_unit_of_measurement=UnitOfMass.GRAMS,
        device_class=SensorDeviceClass.WEIGHT,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="nozzle_wear_percent",
        translation_key="nozzle_wear_percent",
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="nozzle_filament_total",
        translation_key="nozzle_filament_total",
        native_unit_of_measurement=UnitOfMass.GRAMS,
        device_class=SensorDeviceClass.WEIGHT,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=0,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    # Every reel ever seen, including ones not in the machine. The spool
    # history has always been kept; nothing ever showed it.
    AnycubicSensorEntityDescription(
        key="spool_inventory_remaining",
        translation_key="spool_inventory_remaining",
        native_unit_of_measurement=UnitOfMass.GRAMS,
        device_class=SensorDeviceClass.WEIGHT,
        suggested_display_precision=0,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
    AnycubicSensorEntityDescription(
        key="spool_inventory_count",
        translation_key="spool_inventory_count",
        entity_registry_enabled_default=False,
        printer_entity_type=PrinterEntityType.PRINTER,
    ),
])

GLOBAL_SENSOR_TYPES: list[AnycubicSensorEntityDescription] = list([
])


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the Anycubic Cloud sensor entry."""

    coordinator: AnycubicCloudDataUpdateCoordinator = entry.runtime_data

    coordinator.add_entities_for_seen_printers(
        async_add_entities=async_add_entities,
        entity_constructor=AnycubicSensor,
        platform=Platform.SENSOR,
        available_descriptors=list(
            SENSOR_TYPES
            + LCD_SENSOR_TYPES
            + FDM_SENSOR_TYPES
            + PRIMARY_MULTI_COLOR_BOX_SENSOR_TYPES
            + SECONDARY_MULTI_COLOR_BOX_SENSOR_TYPES
            + GLOBAL_SENSOR_TYPES
        ),
    )


class AnycubicSensor(AnycubicCloudEntity, SensorEntity):
    """Representation of a Anycubic Cloud sensor."""

    entity_description: AnycubicSensorEntityDescription

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: AnycubicCloudDataUpdateCoordinator,
        printer_id: int,
        entity_description: AnycubicSensorEntityDescription,
    ) -> None:
        """Initiate Anycubic Sensor."""
        super().__init__(hass, coordinator, printer_id, entity_description)

        unit = self.entity_description.native_unit_of_measurement

        if unit == UnitOfTemperature.CELSIUS:
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

        # Infer the device class from the unit where the description doesn't set
        # one explicitly. Temperature enables per-user C/F conversion, and both
        # classes give the history graphs and voice assistants proper context.
        if self.entity_description.device_class is None:
            if unit == UnitOfTemperature.CELSIUS:
                self._attr_device_class = SensorDeviceClass.TEMPERATURE
            elif unit in (UnitOfTime.SECONDS, UnitOfTime.MINUTES):
                self._attr_device_class = SensorDeviceClass.DURATION

        # A monetary sensor has to carry a currency, and the only sensible one
        # is whatever Home Assistant is already set to -- asking the user for
        # it again would be a configuration step to state something known.
        if self.entity_description.device_class == SensorDeviceClass.MONETARY:
            self._attr_native_unit_of_measurement = hass.config.currency

        if self.entity_description.not_measured:
            self._attr_state_class = None
        elif self.entity_description.state_class is not None:
            # Respect an explicitly declared state class (e.g. lifetime totals)
            # rather than forcing everything to MEASUREMENT.
            self._attr_state_class = self.entity_description.state_class
        else:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def available(self) -> bool:
        return printer_state_for_key(
            self.coordinator,
            self._printer_id,
            self.entity_description.key
        ) is not None

    @property
    def native_value(self) -> Any:
        """Return the ...."""
        state = printer_state_for_key(self.coordinator, self._printer_id, self.entity_description.key)

        if state is None:
            return None

        if self.entity_description.device_class == SensorDeviceClass.TIMESTAMP:
            return dt_util.utc_from_timestamp(state)

        elif (
            isinstance(state, float)
            or self.entity_description.native_unit_of_measurement == UnitOfTemperature.CELSIUS
        ):
            return float(state)

        elif (
            isinstance(state, int)
            or self.entity_description.native_unit_of_measurement == UNIT_LAYERS
            or self.entity_description.native_unit_of_measurement == PERCENTAGE
        ):
            return int(state)

        return str(state)

    @property
    def entity_picture(self) -> str | None:
        """Show ACE slots as a swatch of the filament colour.

        The state stays as the material type so automations are unaffected;
        this only makes the colour visible without needing a custom card.
        """
        if not self.entity_description.key.startswith(ENTITY_ID_ACE_SLOT_):
            return None

        attributes = printer_attributes_for_key(
            self.coordinator, self._printer_id, self.entity_description.key
        )

        if not attributes:
            return None

        return build_color_swatch_data_uri(attributes.get("colors_hex"))

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra state attributes."""
        attrib = printer_attributes_for_key(self.coordinator, self._printer_id, self.entity_description.key)
        if attrib is not None:
            return attrib
        else:
            return None
