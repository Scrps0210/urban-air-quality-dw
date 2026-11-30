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

## 4. Menjalankan Secara Lokal
```bash
pip install -r requirements.txt
pytest -v
python -m src.run_pipeline
```

