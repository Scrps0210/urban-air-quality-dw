# Urban Air Quality Monitoring Data Warehouse (Non-OLTP ETL & GitHub Actions)

Proyek ini mengimplementasikan arsitektur **Data Warehouse (Star Schema)** untuk industri **Pemantauan Kualitas Udara Perkotaan (*Urban Air Quality Monitoring*)** menggunakan sumber data **non-OLTP** yang diotomatisasi dengan Python dan **GitHub Actions**.

## 1. Spesifikasi Proses Bisnis
1. **Akuisisi Telemetri Lingkungan Non-OLTP**: Mengumpulkan data konsentrasi polutan (`PM2.5`, `PM10`, `NO2`, `SO2`, `CO`, `O3`) dan parameter meteorologi (`Suhu`, `Kelembapan`, `Kecepatan Angin`) secara periodik dari API publik **Open-Meteo** serta stream sensor mikro IoT (`JSONL`).
2. **Perhitungan Skor ISPU (KLHK)**: Mengonversi konsentrasi polutan mentah menjadi skor **Indeks Standar Pencemar Udara (ISPU)** berdasarkan standar Permen LHK RI No. P.14/MENLHK/SETJEN/KUM.1/7/2020 dan menentukan polutan dominan.
3. **Deteksi Dini Anomali (*Early Warning*)**: Menandai jam observasi yang melampaui ambang batas *Tidak Sehat* (`ISPU > 100` atau `PM2.5 > 55.4 µg/m³`) untuk mendukung keputusan mitigasi pemerintah kota.
4. **Agregasi Analitik Spasial-Temporal**: Menyajikan ringkasan harian per kota dan tipe zona (*Traffic Corridor*, *Industrial*, *Commercial*, *Residential*, *Green Belt*) serta pola diurnal kualitas udara.

## 2. Sumber Data (Bukan OLTP)
- **External Environmental REST API**: Open-Meteo Air Quality API & Weather Forecast API (JSON time-series).
- **IoT Micro-Sensor Stream**: Append-only `data/raw/iot_microsensor_stream.jsonl` (NDJSON).
- **Static Spatial & Regulatory Reference**: `config/stations.csv` dan `config/ispu_thresholds.json`.

## 3. Arsitektur Data Warehouse (Star Schema)
- **Dimensi**: `dim_station`, `dim_time`, `dim_pollutant_standard`, `dim_weather_condition`
- **Fakta**: `fact_air_quality_hourly`, `fact_daily_zone_summary`
- **Audit**: `etl_audit_log`

```mermaid
erDiagram
    dim_station ||--o{ fact_air_quality_hourly : "station_key"
    dim_time ||--o{ fact_air_quality_hourly : "time_key"
    dim_pollutant_standard ||--o{ fact_air_quality_hourly : "standard_key"
    dim_weather_condition ||--o{ fact_air_quality_hourly : "weather_key"

    dim_station {
        int station_key PK
        string station_id
        string station_name
        string city
        string zone_type
    }
    dim_time {
        int time_key PK
        string full_timestamp
        string date_iso
        int hour
        string time_of_day_band
    }
    dim_pollutant_standard {
        int standard_key PK
        string category_code
        string category_name_id
        int ispu_min
        int ispu_max
    }
    dim_weather_condition {
        int weather_key PK
        string temp_band
        string humidity_band
        string wind_band
        string dispersion_potential
    }
    fact_air_quality_hourly {
        int measurement_id PK
        int station_key FK
        int time_key FK
        int standard_key FK
        int weather_key FK
        float pm2_5_ugm3
        float pm10_ugm3
        float ispu_score
        string dominant_pollutant
        int is_anomaly_alert
    }
```

## 4. Menjalankan Secara Lokal
```bash
pip install -r requirements.txt
pytest -v
python -m src.run_pipeline
```

