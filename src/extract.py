"""Extract module: ingests non-OLTP data from Open-Meteo REST APIs, IoT JSONL streams, and static CSV/JSON."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from src.config import (
    DATA_RAW_DIR,
    FORECAST_DAYS,
    IOT_STREAM_JSONL,
    ISPU_THRESHOLDS_JSON,
    OPEN_METEO_AQ_URL,
    OPEN_METEO_SNAPSHOT_JSON,
    OPEN_METEO_WEATHER_URL,
    PAST_DAYS,
    REQUEST_TIMEOUT_SEC,
    STATIONS_CSV,
)

logger = logging.getLogger(__name__)


def load_stations(csv_path: Path = STATIONS_CSV) -> pd.DataFrame:
    """Load urban monitoring station metadata from static CSV."""
    return pd.read_csv(csv_path)


def load_ispu_config(json_path: Path = ISPU_THRESHOLDS_JSON) -> dict[str, Any]:
    """Load KLHK ISPU category definitions and pollutant breakpoints."""
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _fetch_open_meteo_station(station: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch hourly air quality and weather telemetry for a single station."""
    lat = station["latitude"]
    lon = station["longitude"]

    aq_params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone",
        "timezone": "Asia/Jakarta",
        "past_days": PAST_DAYS,
        "forecast_days": FORECAST_DAYS,
    }
    weather_params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "timezone": "Asia/Jakarta",
        "past_days": PAST_DAYS,
        "forecast_days": FORECAST_DAYS,
    }

    aq_resp = requests.get(OPEN_METEO_AQ_URL, params=aq_params, timeout=REQUEST_TIMEOUT_SEC)
    aq_resp.raise_for_status()
    aq_hourly = aq_resp.json().get("hourly", {})

    w_resp = requests.get(OPEN_METEO_WEATHER_URL, params=weather_params, timeout=REQUEST_TIMEOUT_SEC)
    w_resp.raise_for_status()
    w_hourly = w_resp.json().get("hourly", {})

    times = aq_hourly.get("time", [])
    weather_by_time = {
        t: {
            "temperature_c": w_hourly.get("temperature_2m", [None] * len(w_hourly.get("time", [])))[idx],
            "humidity_pct": w_hourly.get("relative_humidity_2m", [None] * len(w_hourly.get("time", [])))[idx],
            "wind_speed_kmh": w_hourly.get("wind_speed_10m", [None] * len(w_hourly.get("time", [])))[idx],
        }
        for idx, t in enumerate(w_hourly.get("time", []))
    }

    records: list[dict[str, Any]] = []
    for idx, ts in enumerate(times):
        w = weather_by_time.get(ts, {})
        records.append(
            {
                "station_id": station["station_id"],
                "timestamp_local": ts,
                "pm2_5_ugm3": aq_hourly.get("pm2_5", [None] * len(times))[idx],
                "pm10_ugm3": aq_hourly.get("pm10", [None] * len(times))[idx],
                "co_ugm3": aq_hourly.get("carbon_monoxide", [None] * len(times))[idx],
                "no2_ugm3": aq_hourly.get("nitrogen_dioxide", [None] * len(times))[idx],
                "so2_ugm3": aq_hourly.get("sulphur_dioxide", [None] * len(times))[idx],
                "o3_ugm3": aq_hourly.get("ozone", [None] * len(times))[idx],
                "temperature_c": w.get("temperature_c"),
                "humidity_pct": w.get("humidity_pct"),
                "wind_speed_kmh": w.get("wind_speed_kmh"),
                "data_source": "open_meteo_api",
            }
        )
    return records


def extract_open_meteo_telemetry(stations_df: pd.DataFrame) -> pd.DataFrame:
    """Extract hourly telemetry from Open-Meteo REST API, with snapshot fallback."""
    DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_records: list[dict[str, Any]] = []

    try:
        for _, row in stations_df.iterrows():
            station_records = _fetch_open_meteo_station(row.to_dict())
            all_records.extend(station_records)

        with open(OPEN_METEO_SNAPSHOT_JSON, "w", encoding="utf-8") as f:
            json.dump(all_records, f, indent=2)
        logger.info("Extracted %d records from Open-Meteo API.", len(all_records))
    except Exception as exc:
        logger.warning("Open-Meteo API fetch failed (%s); falling back to local snapshot.", exc)
        if OPEN_METEO_SNAPSHOT_JSON.exists():
            with open(OPEN_METEO_SNAPSHOT_JSON, "r", encoding="utf-8") as f:
                all_records = json.load(f)
        else:
            raise RuntimeError("No Open-Meteo data available from API or local snapshot.") from exc

    return pd.DataFrame(all_records)


def extract_iot_stream(jsonl_path: Path = IOT_STREAM_JSONL) -> pd.DataFrame:
    """Extract hyperlocal IoT micro-sensor telemetry from append-only JSONL stream."""
    if not jsonl_path.exists():
        logger.info("No IoT JSONL stream found at %s; skipping.", jsonl_path)
        return pd.DataFrame()

    records: list[dict[str, Any]] = []
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            payload = json.loads(line)
            records.append(
                {
                    "station_id": payload["station_id"],
                    "timestamp_local": payload["timestamp_local"],
                    "pm2_5_ugm3": payload.get("pm2_5_ugm3"),
                    "pm10_ugm3": payload.get("pm10_ugm3"),
                    "co_ugm3": payload.get("co_ugm3"),
                    "no2_ugm3": payload.get("no2_ugm3"),
                    "so2_ugm3": payload.get("so2_ugm3"),
                    "o3_ugm3": payload.get("o3_ugm3"),
                    "temperature_c": payload.get("temperature_c"),
                    "humidity_pct": payload.get("humidity_pct"),
                    "wind_speed_kmh": payload.get("wind_speed_kmh"),
                    "data_source": "iot_microsensor_jsonl",
                }
            )
    logger.info("Extracted %d records from IoT JSONL stream.", len(records))
    return pd.DataFrame(records)


def extract_all() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Run all non-OLTP extractions and return (stations_df, raw_telemetry_df, ispu_config)."""
    stations_df = load_stations()
    ispu_config = load_ispu_config()

    api_df = extract_open_meteo_telemetry(stations_df)
    iot_df = extract_iot_stream()

    frames = [df for df in (api_df, iot_df) if not df.empty]
    raw_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return stations_df, raw_df, ispu_config

