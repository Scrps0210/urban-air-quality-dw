-- Star Schema DDL for Urban Air Quality Monitoring Data Warehouse
-- Engine: SQLite 3

CREATE TABLE IF NOT EXISTS dim_station (
    station_key INTEGER PRIMARY KEY AUTOINCREMENT,
    station_id TEXT NOT NULL UNIQUE,
    station_name TEXT NOT NULL,
    city TEXT NOT NULL,
    zone_type TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    sensor_model TEXT NOT NULL,
    installation_year INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_time (
    time_key INTEGER PRIMARY KEY, -- Format: YYYYMMDDHH (e.g., 2026113014)
    full_timestamp TEXT NOT NULL UNIQUE,
    date_iso TEXT NOT NULL,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day INTEGER NOT NULL,
    hour INTEGER NOT NULL,
    day_of_week TEXT NOT NULL,
    is_weekend INTEGER NOT NULL,
    time_of_day_band TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_pollutant_standard (
    standard_key INTEGER PRIMARY KEY AUTOINCREMENT,
    category_code TEXT NOT NULL UNIQUE,
    category_name_id TEXT NOT NULL,
    ispu_min INTEGER NOT NULL,
    ispu_max INTEGER NOT NULL,
    health_advisory TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_weather_condition (
    weather_key INTEGER PRIMARY KEY AUTOINCREMENT,
    temp_band TEXT NOT NULL,
    humidity_band TEXT NOT NULL,
    wind_band TEXT NOT NULL,
    dispersion_potential TEXT NOT NULL,
    UNIQUE (temp_band, humidity_band, wind_band)
);

CREATE TABLE IF NOT EXISTS fact_air_quality_hourly (
    measurement_id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_key INTEGER NOT NULL,
    time_key INTEGER NOT NULL,
    standard_key INTEGER NOT NULL,
    weather_key INTEGER NOT NULL,
    pm2_5_ugm3 REAL,
    pm10_ugm3 REAL,
    no2_ugm3 REAL,
    so2_ugm3 REAL,
    co_ugm3 REAL,
    o3_ugm3 REAL,
    temperature_c REAL,
    humidity_pct REAL,
    wind_speed_kmh REAL,
    ispu_score REAL NOT NULL,
    dominant_pollutant TEXT NOT NULL,
    is_anomaly_alert INTEGER NOT NULL DEFAULT 0,
    data_source TEXT NOT NULL,
    ingested_at_utc TEXT NOT NULL,
    UNIQUE (station_key, time_key, data_source),
    FOREIGN KEY (station_key) REFERENCES dim_station (station_key),
    FOREIGN KEY (time_key) REFERENCES dim_time (time_key),
    FOREIGN KEY (standard_key) REFERENCES dim_pollutant_standard (standard_key),
    FOREIGN KEY (weather_key) REFERENCES dim_weather_condition (weather_key)
);

CREATE TABLE IF NOT EXISTS fact_daily_zone_summary (
    summary_id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_iso TEXT NOT NULL,
    city TEXT NOT NULL,
    zone_type TEXT NOT NULL,
    avg_ispu REAL NOT NULL,
    max_ispu REAL NOT NULL,
    avg_pm25 REAL,
    avg_pm10 REAL,
    unhealthy_hours_count INTEGER NOT NULL,
    dominant_pollutant TEXT NOT NULL,
    UNIQUE (date_iso, city, zone_type)
);

CREATE TABLE IF NOT EXISTS etl_audit_log (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_timestamp_utc TEXT NOT NULL,
    rows_extracted INTEGER NOT NULL,
    rows_transformed INTEGER NOT NULL,
    rows_loaded INTEGER NOT NULL,
    anomaly_alerts_detected INTEGER NOT NULL,
    status TEXT NOT NULL,
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_fact_aq_time ON fact_air_quality_hourly (time_key);
CREATE INDEX IF NOT EXISTS idx_fact_aq_station ON fact_air_quality_hourly (station_key);
CREATE INDEX IF NOT EXISTS idx_fact_aq_alert ON fact_air_quality_hourly (is_anomaly_alert);

