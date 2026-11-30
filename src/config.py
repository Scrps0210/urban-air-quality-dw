"""Configuration constants and paths for the Urban Air Quality Data Warehouse."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
WAREHOUSE_DIR = BASE_DIR / "warehouse"
MARTS_DIR = WAREHOUSE_DIR / "marts"
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

STATIONS_CSV = CONFIG_DIR / "stations.csv"
ISPU_THRESHOLDS_JSON = CONFIG_DIR / "ispu_thresholds.json"
IOT_STREAM_JSONL = DATA_RAW_DIR / "iot_microsensor_stream.jsonl"
OPEN_METEO_SNAPSHOT_JSON = DATA_RAW_DIR / "open_meteo_snapshot.json"
SCHEMA_SQL = WAREHOUSE_DIR / "schema.sql"
DW_DB_PATH = WAREHOUSE_DIR / "urban_air_quality_dw.db"

OPEN_METEO_AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
OPEN_METEO_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

PAST_DAYS = 5
FORECAST_DAYS = 1
REQUEST_TIMEOUT_SEC = 20

