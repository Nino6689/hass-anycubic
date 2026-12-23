"""Anycubic Cloud integration constants."""
import logging
from enum import IntEnum

from anycubic_cloud_api.exceptions.exceptions import AnycubicDataParsingError
from homeassistant.const import Platform

# Faults from reading a payload rather than from reaching the service.
#
# Kept here so the coordinator and the config flow judge them the same way.
# Both used to report a payload they could not read as something the user had
# done wrong -- "the cloud does not have this printer, try LAN Mode" in one,
# "check credentials" in the other -- and neither was true or actionable (#28).
#
# AnycubicDataParsingError is the API package's own; the builtins are what a
# raw payload surprise actually raises before it gets that far.
PARSE_FAULTS = (
    AnycubicDataParsingError,
    TypeError,
    ValueError,
    KeyError,
    AttributeError,
)

DEFAULT_NAME = "Anycubic Cloud Printer"

MANUFACTURER = "Anycubic"
MODEL = "main"

DOMAIN = "anycubic_cloud"
COORDINATOR = "coordinator"

PANEL_TITLE = "Anycubic Cloud & LAN"
PANEL_ICON = "mdi:printer-3d"

ATTR_CONFIG_ENTRY = "config_entry"
ATTR_ANYCUBIC_EVENT = "anycubic_cloud"

ENTITY_ID_DRYING_START_PRESET_ = "drying_start_preset_"

CONF_USER_AUTH_MODE = "user_auth_mode"
# Which Anycubic deployment the account belongs to. Absent on every entry
# created before this existed, and on every LAN-only entry -- both resolve
# to international, which is what they have always used.
CONF_REGION = "region"
CONF_USER_DEVICE_ID = "user_device_id"
CONF_USER_TOKEN = "user_token"
CONF_PRINTER_ID = "printer_id"
CONF_PRINTER_ID_LIST = "printer_ids"
CONF_PRINTER_NAME = "printer_name"
CONF_DRYING_PRESET_DURATION_ = "drying_preset_duration_"
CONF_DRYING_PRESET_TEMPERATURE_ = "drying_preset_temperature_"
CONF_SLOT_NUMBER = "slot_number"
CONF_SLOT_COLOR_RED = "slot_color_red"
CONF_SLOT_COLOR_GREEN = "slot_color_green"
CONF_SLOT_COLOR_BLUE = "slot_color_blue"
CONF_BOX_ID = "box_id"
CONF_FINISHED = "finished"
CONF_MQTT_CONNECT_MODE = "mqtt_connect_mode"
CONF_LAN_MODE_ENABLED = "lan_mode_enabled"
CONF_LAN_HOST = "lan_host"
CONF_CARD_CONFIG = "card_config"
CONF_DEBUG_DEPRECATED = "debug"
CONF_DEBUG_MQTT_MSG = "debug_mqtt_msg"
CONF_DEBUG_API_CALLS = "debug_api_calls"
CONF_ENERGY_SENSOR = "energy_sensor"
CONF_ELECTRICITY_PRICE = "electricity_price"
CONF_ELECTRICITY_PRICE_ENTITY = "electricity_price_entity"
CONF_UPLOADED_GCODE_FILE = "uploaded_gcode_file"
CONF_FILE_ID = "file_id"
CONF_SPEED_MODE = "speed_mode"
CONF_SPEED = "speed"
CONF_TEMPERATURE = "temperature"
CONF_LAYERS = "layers"
CONF_TIME = "time"

AC_EVENT_PRINT_CLOUD_START = "print_cloud_start"

UNIT_LAYERS = "Layers"

# Slots in an ACE / ACE Pro unit.
ACE_SLOT_COUNT = 4
# Slots across both ACE units a printer can be reached through, numbered
# straight on: the second unit's four are slots 5-8. One number per reel keeps
# the stored estimate, the entities and the job charging on the same footing,
# and the first unit's 1-4 keep the numbers they have always had (#51).
ACE_TOTAL_SLOTS = 2 * ACE_SLOT_COUNT

# ACE model ids as reported in the multiColorBox payload. 40001 is confirmed
# on an ACE Pro; others are unknown until someone reports one.
ACE_MODEL_NAMES = {
    40001: "ACE Pro",
    # Confirmed by a Kobra S1 Combo owner on #41.
    40002: "ACE 2 Pro",
}
ACE_MODEL_FALLBACK = "ACE"

# Printers whose first filament box is their own built-in feeder rather than an
# ACE. On a Kobra X the panel's top row is the printer and the ACE comes after
# it (#33), so calling box 0 an "ACE" showed two ACEs for one.
PRINTERS_WITH_OWN_FEEDER = frozenset({20030})
OWN_FEEDER_MODEL = "Built-in feeder"

ENTITY_ID_ACE_SLOT_ = "ace_slot_"

# Anycubic tokens are 90-day JWTs and cannot be auto-refreshed, so warn
# while there is still comfortable time to fetch a new one.
TOKEN_EXPIRY_WARN_DAYS = 14

# Passed into translated strings as a placeholder: hassfest forbids URLs
# living inside translation files themselves.
TOOLS_URL = "https://github.com/Nino6689/hass-anycubic/tree/main/tools"

# Direct links for the token-expiry repair. hassfest rejects URLs inside
# translation strings, so they are passed in as placeholders instead.
TOOL_URL_MACOS = f"{TOOLS_URL}/get-anycubic-token-macos.command"
TOOL_URL_WINDOWS = f"{TOOLS_URL}/Get-AnycubicToken-Windows.ps1"
TOOL_URL_BOOKMARKLET = f"{TOOLS_URL}/web-token-bookmarklet.txt"

STORAGE_KEY = DOMAIN
STORAGE_VERSION = 1

API_SETUP_RETRIES = 3
API_SETUP_RETRY_INTERVAL_SECONDS = 10
DEFAULT_SCAN_INTERVAL = 60
MQTT_SCAN_INTERVAL = 15
FAILED_UPDATE_DELAY = DEFAULT_SCAN_INTERVAL * 4
MAX_FAILED_UPDATES = 3
MQTT_IDLE_DISCONNECT_SECONDS = 60 * 15
MQTT_ACTION_RESPONSE_ALIVE_SECONDS = 60 * 5
MQTT_REFRESH_INTERVAL = 60 * 5
MAX_FILE_UPLOAD_RETRIES = 3

# How many times to ask a printer which peripherals and lights it has.
# The answer comes back over MQTT, so a couple of tries covers a slow
# reply; past that the printer simply has neither.
MAX_CAPABILITY_POLLS = 3
PRINT_JOB_STARTED_UPDATE_DELAY = 5

MAX_DRYING_PRESETS = 4

# The printer serves its own camera here. Named by the printer over a local
# connection; on a cloud connection nothing reports it, but the port is the
# same and the video always comes from the printer directly.
CAMERA_STREAM_PORT = 18088
# How long to wait for the cloud broker when opening the camera. Long
# enough for a normal connect, short enough not to hang the UI.
CAMERA_MQTT_CONNECT_TIMEOUT = 12


class PrinterEntityType(IntEnum):
    GLOBAL = 1
    PRINTER = 2
    FDM = 3
    LCD = 4
    ACE_PRIMARY = 5
    ACE_SECONDARY = 6
    DRY_PRESET_PRIMARY = 7
    DRY_PRESET_SECONDARY = 8


LOGGER = logging.getLogger(__package__)

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.CAMERA,
    Platform.BUTTON,
    Platform.IMAGE,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.UPDATE,
]

# Hardware the printer has told us about, remembered between rebuilds
ATTR_LIGHT_TYPES = "light_types"
# A printer's second light. The Kobra X reports type 1 (its head light) and
# type 3 (its camera light, the one an owner can see), #63. On a printer
# whose only light is type 3 (Photon P1 Max) that is the printer light.
CAMERA_LIGHT_TYPE = 3
HEAD_LIGHT_TYPE = 1

# Filament-remaining estimate
ATTR_FEEDING_SLOT = "feeding_slot"
# Millimetres each slot has fed during the running job, keyed by slot index
ATTR_FEEDING_MM = "feeding_mm"
ATTR_FILAMENT_USED_G = "filament_used_g"
ATTR_SPOOL_WEIGHT_G = "spool_weight_g"
ATTR_SPOOL_SIGNATURE = "spool_signature"
ATTR_LAST_JOB_ID = "last_job_id"
# Every job charged recently, cloud and LAN alike, so neither path bills one
# the other already did. Only real ids go in: a Kobra 4 names every LAN print
# -1, which identifies nothing (#45).
ATTR_CHARGED_JOB_IDS = "charged_job_ids"
CHARGED_JOB_IDS_KEPT = 20
MAX_ACE_SLOTS = 4

# What a reel cost, per kilogram, so a job can be priced. Travels with the
# spool signature like the weight does, so a reel put back in a different slot
# keeps its price.
ATTR_SPOOL_PRICE_PER_KG = "spool_price_per_kg"
ATTR_SPOOL_MATERIAL = "material"

# Drying temperature and duration, stored per printer so the ACE device
# page can start a cycle without a preset being configured first.
# Jog distance for the axis buttons, in millimetres. The slicer offers
# 1/15/50 and so do we -- a free-text field invites a 200 mm typo into a
# machine that can crash its own nozzle.
ATTR_AXIS_STEP = "axis_step"
AXIS_STEPS_MM = (1, 15, 50)
# Seconds to let an X/Y home finish before homing Z. The printer
# refuses a move while one is already running.
HOME_SEQUENCE_TIMEOUT = 45
# How often to re-read the printer while waiting for a home to finish.
HOME_POLL_SECONDS = 2

ATTR_DRYING_SETTINGS = "drying_settings"
ATTR_DRYING_TEMPERATURE = "temperature"
ATTR_DRYING_DURATION = "duration"

# Lifetime totals, kept per printer alongside the per-slot figures.
ATTR_TOTALS = "totals"
ATTR_COST_TOTAL = "cost_total"
ATTR_LAST_JOB_COST = "last_job_cost"
ATTR_LAST_JOB_GRAMS = "last_job_grams"
ATTR_MATERIAL_TOTALS = "material_totals"

# Electricity per job, from the user's own energy meter (discussion #46).
ATTR_ENERGY = "energy"
ATTR_JOB_KWH = "job_kwh"
ATTR_JOB_ELECTRICITY_COST = "job_cost"
ATTR_LAST_JOB_KWH = "last_job_kwh"
ATTR_LAST_JOB_ELECTRICITY_COST = "last_job_cost"

# Nozzle wear, measured in filament pushed through rather than hours run --
# abrasive fill is what actually wears it, and grams per material is already
# tracked for the spool estimate.
ATTR_NOZZLE = "nozzle"
ATTR_NOZZLE_TOTAL_G = "nozzle_total_g"
ATTR_NOZZLE_ABRASIVE_G = "nozzle_abrasive_g"
# A brass nozzle is generally considered due for replacement somewhere around
# here on abrasive filament. Deliberately a soft guide, surfaced as a
# percentage rather than a hard alert.
NOZZLE_ABRASIVE_LIFE_G = 1000.0
