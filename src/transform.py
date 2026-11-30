"""Transform module: cleans telemetry, computes KLHK ISPU scores, weather bands, and anomaly flags."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd

from src.config import DATA_PROCESSED_DIR

POLLUTANT_COL_MAP = {
    "pm2_5": "pm2_5_ugm3",
    "pm10": "pm10_ugm3",
    "so2": "so2_ugm3",
    "co": "co_ugm3",
    "o3": "o3_ugm3",
    "no2": "no2_ugm3",
}


def compute_sub_index(concentration: float | None, breakpoints: list[list[float]]) -> float | None:
    """Compute linear-interpolated ISPU sub-index for a single pollutant concentration."""
    if concentration is None or pd.isna(concentration) or concentration < 0:
        return None

    for c_low, c_high, i_low, i_high in breakpoints:
        if c_low <= concentration <= c_high:
            if c_high == c_low:
                return float(i_high)
            return round(((i_high - i_low) / (c_high - c_low)) * (concentration - c_low) + i_low, 2)

    # Above maximum defined breakpoint: cap at 500
    return 500.0


def compute_row_ispu(row: pd.Series, breakpoints_cfg: dict[str, Any]) -> tuple[float, str]:
    """Return (max_ispu_score, dominant_pollutant) across all available pollutants."""
    sub_indices: dict[str, float] = {}
    for pollutant_key, col_name in POLLUTANT_COL_MAP.items():
        val = row.get(col_name)
        sub_idx = compute_sub_index(val, breakpoints_cfg[pollutant_key])
        if sub_idx is not None:
            sub_indices[pollutant_key.upper()] = sub_idx

    if not sub_indices:
        return 0.0, "UNKNOWN"

    dominant = max(sub_indices, key=lambda k: sub_indices[k])
    return sub_indices[dominant], dominant


def classify_ispu_category(ispu_score: float, categories: list[dict[str, Any]]) -> str:
    """Map numeric ISPU score to KLHK category_code."""
    rounded = int(round(ispu_score))
    for cat in categories:
        if cat["ispu_min"] <= rounded <= cat["ispu_max"]:
            return cat["category_code"]
    return "BERBAHAYA" if rounded > 300 else "BAIK"


def classify_weather_bands(temp_c: float | None, humidity_pct: float | None, wind_kmh: float | None) -> tuple[str, str, str, str]:
    """Classify meteorological readings into discrete bands and dispersion potential."""
    if temp_c is None or pd.isna(temp_c):
        temp_band = "Unknown"
    elif temp_c < 24:
        temp_band = "Cool (<24C)"
    elif temp_c <= 30:
        temp_band = "Warm (24-30C)"
    else:
        temp_band = "Hot (>30C)"

    if humidity_pct is None or pd.isna(humidity_pct):
        hum_band = "Unknown"
    elif humidity_pct < 60:
        hum_band = "Dry (<60%)"
    elif humidity_pct <= 80:
        hum_band = "Moderate (60-80%)"
    else:
        hum_band = "Humid (>80%)"

    if wind_kmh is None or pd.isna(wind_kmh):
        wind_band = "Unknown"
        dispersion = "Sedang"
    elif wind_kmh < 5:
        wind_band = "Calm (<5 km/h)"
        dispersion = "Rendah"
    elif wind_kmh <= 15:
        wind_band = "Breeze (5-15 km/h)"
        dispersion = "Sedang"
    else:
        wind_band = "Windy (>15 km/h)"
        dispersion = "Tinggi"

    return temp_band, hum_band, wind_band, dispersion


def get_time_of_day_band(hour: int) -> str:
    """Categorize hour (0-23) into Indonesian time-of-day bands."""
    if 0 <= hour < 5:
        return "Dini Hari"
    if 5 <= hour < 11:
        return "Pagi"
    if 11 <= hour < 15:
        return "Siang"
    if 15 <= hour < 18:
        return "Sore"
    return "Malam"


def transform_telemetry(
    raw_df: pd.DataFrame,
    stations_df: pd.DataFrame,
    ispu_config: dict[str, Any],
) -> pd.DataFrame:
    """Clean, enrich, and compute ISPU + anomaly flags on raw telemetry DataFrame."""
    if raw_df.empty:
        return raw_df

    df = raw_df.copy()
    valid_stations = set(stations_df["station_id"].unique())
    df = df[df["station_id"].isin(valid_stations)].copy()

    # Drop rows where all pollutant measurements are null
    pollutant_cols = list(POLLUTANT_COL_MAP.values())
    df = df.dropna(subset=pollutant_cols, how="all").copy()

    # Deduplicate by (station_id, timestamp_local, data_source)
    df = df.drop_duplicates(subset=["station_id", "timestamp_local", "data_source"], keep="last")

    # Parse timestamps and derive time dimension attributes
    dt_series = pd.to_datetime(df["timestamp_local"])
    df["full_timestamp"] = dt_series.dt.strftime("%Y-%m-%dT%H:00")
    df["time_key"] = dt_series.dt.strftime("%Y%m%d%H").astype(int)
    df["date_iso"] = dt_series.dt.strftime("%Y-%m-%d")
    df["year"] = dt_series.dt.year
    df["month"] = dt_series.dt.month
    df["day"] = dt_series.dt.day
    df["hour"] = dt_series.dt.hour
    df["day_of_week"] = dt_series.dt.day_name()
    df["is_weekend"] = dt_series.dt.dayofweek.isin([5, 6]).astype(int)
    df["time_of_day_band"] = df["hour"].apply(get_time_of_day_band)

    # Compute ISPU score and dominant pollutant
    breakpoints = ispu_config["breakpoints"]
    categories = ispu_config["categories"]

    ispu_results = df.apply(lambda r: compute_row_ispu(r, breakpoints), axis=1)
    df["ispu_score"] = [res[0] for res in ispu_results]
    df["dominant_pollutant"] = [res[1] for res in ispu_results]
    df["category_code"] = df["ispu_score"].apply(lambda s: classify_ispu_category(s, categories))

    # Anomaly / Early Warning flag: ISPU > 100 (Tidak Sehat+) OR PM2.5 > 55.4 ug/m3
    df["is_anomaly_alert"] = (
        (df["ispu_score"] > 100) | (df["pm2_5_ugm3"].fillna(0) > 55.4)
    ).astype(int)

    # Weather bands & atmospheric dispersion potential
    weather_bands = df.apply(
        lambda r: classify_weather_bands(r.get("temperature_c"), r.get("humidity_pct"), r.get("wind_speed_kmh")),
        axis=1,
    )
    df["temp_band"] = [w[0] for w in weather_bands]
    df["humidity_band"] = [w[1] for w in weather_bands]
    df["wind_band"] = [w[2] for w in weather_bands]
    df["dispersion_potential"] = [w[3] for w in weather_bands]

    df["ingested_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Persist cleaned staging dataset
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA_PROCESSED_DIR / "cleaned_air_quality_telemetry.csv", index=False)

    return df

