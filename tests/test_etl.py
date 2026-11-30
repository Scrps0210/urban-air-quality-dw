"""Unit and integration tests for Urban Air Quality Data Warehouse ETL."""

import sqlite3
from pathlib import Path

import pandas as pd

from src.extract import load_ispu_config, load_stations
from src.load import load_warehouse
from src.transform import classify_ispu_category, compute_sub_index, transform_telemetry


def test_ispu_sub_index_calculation():
    cfg = load_ispu_config()
    pm25_bp = cfg["breakpoints"]["pm2_5"]
    # 15.5 ug/m3 is upper bound of BAIK (50)
    assert compute_sub_index(15.5, pm25_bp) == 50.0
    # 55.4 ug/m3 is upper bound of SEDANG (100)
    assert compute_sub_index(55.4, pm25_bp) == 100.0
    # Null or negative returns None
    assert compute_sub_index(None, pm25_bp) is None
    assert compute_sub_index(-5.0, pm25_bp) is None


def test_ispu_category_classification():
    cfg = load_ispu_config()
    cats = cfg["categories"]
    assert classify_ispu_category(35.0, cats) == "BAIK"
    assert classify_ispu_category(78.4, cats) == "SEDANG"
    assert classify_ispu_category(145.0, cats) == "TIDAK_SEHAT"
    assert classify_ispu_category(250.0, cats) == "SANGAT_TIDAK_SEHAT"
    assert classify_ispu_category(350.0, cats) == "BERBAHAYA"


def test_transform_and_idempotent_load(tmp_path: Path):
    stations_df = load_stations()
    cfg = load_ispu_config()

    sample_raw = pd.DataFrame(
        [
            {
                "station_id": "STN-JKT-01",
                "timestamp_local": "2026-11-30T09:00",
                "pm2_5_ugm3": 60.0,
                "pm10_ugm3": 90.0,
                "co_ugm3": 1200.0,
                "no2_ugm3": 50.0,
                "so2_ugm3": 20.0,
                "o3_ugm3": 45.0,
                "temperature_c": 29.0,
                "humidity_pct": 75.0,
                "wind_speed_kmh": 4.0,
                "data_source": "test_stream",
            }
        ]
    )

    transformed = transform_telemetry(sample_raw, stations_df, cfg)
    assert len(transformed) == 1
    assert transformed.iloc[0]["is_anomaly_alert"] == 1
    assert transformed.iloc[0]["dominant_pollutant"] == "PM2_5"

    test_db = tmp_path / "test_dw.db"
    # Run load twice to verify idempotency (no duplicate fact rows)
    load_warehouse(transformed, stations_df, cfg, rows_extracted=1, db_path=test_db)
    metrics2 = load_warehouse(transformed, stations_df, cfg, rows_extracted=1, db_path=test_db)

    assert metrics2["total_fact_rows"] == 1
    conn = sqlite3.connect(test_db)
    try:
        audit_count = conn.execute("SELECT COUNT(*) FROM etl_audit_log").fetchone()[0]
        assert audit_count == 2
    finally:
        conn.close()

