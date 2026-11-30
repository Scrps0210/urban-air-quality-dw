"""Load module: initializes Star Schema DDL and performs idempotent upserts into SQLite DW."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import DW_DB_PATH, MARTS_DIR, SCHEMA_SQL


def init_warehouse(conn: sqlite3.Connection, schema_path: Path = SCHEMA_SQL) -> None:
    """Execute Star Schema DDL script."""
    with open(schema_path, "r", encoding="utf-8") as f:
        ddl = f.read()
    conn.executescript(ddl)
    conn.commit()


def _upsert_dim_station(conn: sqlite3.Connection, stations_df: pd.DataFrame) -> dict[str, int]:
    cur = conn.cursor()
    for _, row in stations_df.iterrows():
        cur.execute(
            """
            INSERT INTO dim_station (
                station_id, station_name, city, zone_type, latitude, longitude, sensor_model, installation_year
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(station_id) DO UPDATE SET
                station_name = excluded.station_name,
                city = excluded.city,
                zone_type = excluded.zone_type,
                latitude = excluded.latitude,
                longitude = excluded.longitude,
                sensor_model = excluded.sensor_model,
                installation_year = excluded.installation_year
            """,
            (
                row["station_id"],
                row["station_name"],
                row["city"],
                row["zone_type"],
                float(row["latitude"]),
                float(row["longitude"]),
                row["sensor_model"],
                int(row["installation_year"]),
            ),
        )
    conn.commit()
    rows = cur.execute("SELECT station_id, station_key FROM dim_station").fetchall()
    return {sid: skey for sid, skey in rows}


def _upsert_dim_pollutant_standard(conn: sqlite3.Connection, categories: list[dict[str, Any]]) -> dict[str, int]:
    cur = conn.cursor()
    for cat in categories:
        cur.execute(
            """
            INSERT INTO dim_pollutant_standard (
                category_code, category_name_id, ispu_min, ispu_max, health_advisory
            ) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(category_code) DO UPDATE SET
                category_name_id = excluded.category_name_id,
                ispu_min = excluded.ispu_min,
                ispu_max = excluded.ispu_max,
                health_advisory = excluded.health_advisory
            """,
            (
                cat["category_code"],
                cat["category_name_id"],
                int(cat["ispu_min"]),
                int(cat["ispu_max"]),
                cat["health_advisory"],
            ),
        )
    conn.commit()
    rows = cur.execute("SELECT category_code, standard_key FROM dim_pollutant_standard").fetchall()
    return {code: skey for code, skey in rows}


def _upsert_dim_time(conn: sqlite3.Connection, df: pd.DataFrame) -> None:
    time_cols = [
        "time_key",
        "full_timestamp",
        "date_iso",
        "year",
        "month",
        "day",
        "hour",
        "day_of_week",
        "is_weekend",
        "time_of_day_band",
    ]
    time_df = df[time_cols].drop_duplicates(subset=["time_key"])
    cur = conn.cursor()
    for _, row in time_df.iterrows():
        cur.execute(
            """
            INSERT OR IGNORE INTO dim_time (
                time_key, full_timestamp, date_iso, year, month, day, hour, day_of_week, is_weekend, time_of_day_band
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            tuple(row[c] if not hasattr(row[c], "item") else row[c].item() for c in time_cols),
        )
    conn.commit()


def _upsert_dim_weather(conn: sqlite3.Connection, df: pd.DataFrame) -> dict[tuple[str, str, str], int]:
    weather_df = df[["temp_band", "humidity_band", "wind_band", "dispersion_potential"]].drop_duplicates()
    cur = conn.cursor()
    for _, row in weather_df.iterrows():
        cur.execute(
            """
            INSERT OR IGNORE INTO dim_weather_condition (
                temp_band, humidity_band, wind_band, dispersion_potential
            ) VALUES (?, ?, ?, ?)
            """,
            (row["temp_band"], row["humidity_band"], row["wind_band"], row["dispersion_potential"]),
        )
    conn.commit()
    rows = cur.execute("SELECT temp_band, humidity_band, wind_band, weather_key FROM dim_weather_condition").fetchall()
    return {(t, h, w): wk for t, h, w, wk in rows}


def _to_float_or_none(val: Any) -> float | None:
    if val is None or pd.isna(val):
        return None
    return float(val)


def _refresh_daily_zone_summary(conn: sqlite3.Connection) -> None:
    """Recompute aggregated daily zone summary mart from fact_air_quality_hourly."""
    conn.execute("DELETE FROM fact_daily_zone_summary")
    conn.execute(
        """
        INSERT INTO fact_daily_zone_summary (
            date_iso, city, zone_type, avg_ispu, max_ispu, avg_pm25, avg_pm10,
            unhealthy_hours_count, dominant_pollutant
        )
        SELECT
            t.date_iso,
            s.city,
            s.zone_type,
            ROUND(AVG(f.ispu_score), 2) AS avg_ispu,
            ROUND(MAX(f.ispu_score), 2) AS max_ispu,
            ROUND(AVG(f.pm2_5_ugm3), 2) AS avg_pm25,
            ROUND(AVG(f.pm10_ugm3), 2) AS avg_pm10,
            SUM(CASE WHEN f.is_anomaly_alert = 1 THEN 1 ELSE 0 END) AS unhealthy_hours_count,
            (
                SELECT f2.dominant_pollutant
                FROM fact_air_quality_hourly f2
                JOIN dim_time t2 ON f2.time_key = t2.time_key
                JOIN dim_station s2 ON f2.station_key = s2.station_key
                WHERE t2.date_iso = t.date_iso AND s2.city = s.city AND s2.zone_type = s.zone_type
                GROUP BY f2.dominant_pollutant
                ORDER BY COUNT(*) DESC
                LIMIT 1
            ) AS dominant_pollutant
        FROM fact_air_quality_hourly f
        JOIN dim_time t ON f.time_key = t.time_key
        JOIN dim_station s ON f.station_key = s.station_key
        GROUP BY t.date_iso, s.city, s.zone_type
        """
    )
    conn.commit()


def export_marts(conn: sqlite3.Connection, marts_dir: Path = MARTS_DIR) -> None:
    """Export analytical marts to CSV for BI tools and GitHub inspection."""
    marts_dir.mkdir(parents=True, exist_ok=True)
    pd.read_sql_query("SELECT * FROM fact_daily_zone_summary ORDER BY date_iso DESC, avg_ispu DESC", conn).to_csv(
        marts_dir / "mart_daily_zone_summary.csv", index=False
    )
    pd.read_sql_query(
        """
        SELECT
            s.station_id, s.station_name, s.city, s.zone_type,
            t.full_timestamp, t.time_of_day_band,
            f.pm2_5_ugm3, f.pm10_ugm3, f.no2_ugm3, f.so2_ugm3, f.co_ugm3, f.o3_ugm3,
            f.ispu_score, p.category_name_id AS kategori_ispu, f.dominant_pollutant,
            w.dispersion_potential, f.is_anomaly_alert, f.data_source
        FROM fact_air_quality_hourly f
        JOIN dim_station s ON f.station_key = s.station_key
        JOIN dim_time t ON f.time_key = t.time_key
        JOIN dim_pollutant_standard p ON f.standard_key = p.standard_key
        JOIN dim_weather_condition w ON f.weather_key = w.weather_key
        ORDER BY t.full_timestamp DESC, s.station_id ASC
        """,
        conn,
    ).to_csv(marts_dir / "mart_hourly_air_quality_joined.csv", index=False)


def load_warehouse(
    transformed_df: pd.DataFrame,
    stations_df: pd.DataFrame,
    ispu_config: dict[str, Any],
    rows_extracted: int,
    db_path: Path = DW_DB_PATH,
) -> dict[str, int]:
    """Load dimensions and facts into SQLite Data Warehouse and return load metrics."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        init_warehouse(conn)
        station_map = _upsert_dim_station(conn, stations_df)
        standard_map = _upsert_dim_pollutant_standard(conn, ispu_config["categories"])
        _upsert_dim_time(conn, transformed_df)
        weather_map = _upsert_dim_weather(conn, transformed_df)

        cur = conn.cursor()
        rows_loaded = 0
        for _, row in transformed_df.iterrows():
            s_key = station_map[row["station_id"]]
            std_key = standard_map[row["category_code"]]
            w_key = weather_map[(row["temp_band"], row["humidity_band"], row["wind_band"])]
            cur.execute(
                """
                INSERT INTO fact_air_quality_hourly (
                    station_key, time_key, standard_key, weather_key,
                    pm2_5_ugm3, pm10_ugm3, no2_ugm3, so2_ugm3, co_ugm3, o3_ugm3,
                    temperature_c, humidity_pct, wind_speed_kmh,
                    ispu_score, dominant_pollutant, is_anomaly_alert, data_source, ingested_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(station_key, time_key, data_source) DO UPDATE SET
                    standard_key = excluded.standard_key,
                    weather_key = excluded.weather_key,
                    pm2_5_ugm3 = excluded.pm2_5_ugm3,
                    pm10_ugm3 = excluded.pm10_ugm3,
                    no2_ugm3 = excluded.no2_ugm3,
                    so2_ugm3 = excluded.so2_ugm3,
                    co_ugm3 = excluded.co_ugm3,
                    o3_ugm3 = excluded.o3_ugm3,
                    temperature_c = excluded.temperature_c,
                    humidity_pct = excluded.humidity_pct,
                    wind_speed_kmh = excluded.wind_speed_kmh,
                    ispu_score = excluded.ispu_score,
                    dominant_pollutant = excluded.dominant_pollutant,
                    is_anomaly_alert = excluded.is_anomaly_alert,
                    ingested_at_utc = excluded.ingested_at_utc
                """,
                (
                    s_key,
                    int(row["time_key"]),
                    std_key,
                    w_key,
                    _to_float_or_none(row.get("pm2_5_ugm3")),
                    _to_float_or_none(row.get("pm10_ugm3")),
                    _to_float_or_none(row.get("no2_ugm3")),
                    _to_float_or_none(row.get("so2_ugm3")),
                    _to_float_or_none(row.get("co_ugm3")),
                    _to_float_or_none(row.get("o3_ugm3")),
                    _to_float_or_none(row.get("temperature_c")),
                    _to_float_or_none(row.get("humidity_pct")),
                    _to_float_or_none(row.get("wind_speed_kmh")),
                    float(row["ispu_score"]),
                    row["dominant_pollutant"],
                    int(row["is_anomaly_alert"]),
                    row["data_source"],
                    row["ingested_at_utc"],
                ),
            )
            rows_loaded += 1

        conn.commit()
        _refresh_daily_zone_summary(conn)

        anomalies = int(transformed_df["is_anomaly_alert"].sum())
        cur.execute(
            """
            INSERT INTO etl_audit_log (
                run_timestamp_utc, rows_extracted, rows_transformed, rows_loaded,
                anomaly_alerts_detected, status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                rows_extracted,
                len(transformed_df),
                rows_loaded,
                anomalies,
                "SUCCESS",
                "Non-OLTP Open-Meteo REST API + IoT JSONL stream pipeline",
            ),
        )
        conn.commit()
        export_marts(conn)

        total_facts = cur.execute("SELECT COUNT(*) FROM fact_air_quality_hourly").fetchone()[0]
        return {
            "rows_extracted": rows_extracted,
            "rows_transformed": len(transformed_df),
            "rows_loaded": rows_loaded,
            "total_fact_rows": total_facts,
            "anomaly_alerts_detected": anomalies,
        }
    finally:
        conn.close()

