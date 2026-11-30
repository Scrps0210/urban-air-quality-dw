"""Generate formal UTS DOCX report for Urban Air Quality Monitoring Data Warehouse."""

from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"
OUTPUT_DOCX = REPORTS_DIR / "Laporan_UTS_Data_Warehouse_Kualitas_Udara.docx"


def add_heading_styled(doc: docx.Document, text: str, level: int = 1) -> None:
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)


def add_table(doc: docx.Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        hdr_cells[idx].text = text
        for p in hdr_cells[idx].paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9.5)

    for row_data in rows:
        row_cells = table.add_row().cells
        for idx, text in enumerate(row_data):
            row_cells[idx].text = str(text)
            for p in row_cells[idx].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(9.5)
    doc.add_paragraph()


def build_report() -> None:
    doc = docx.Document()

    # Base Normal style
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # Title / Cover Header
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = title.add_run("LAPORAN UJIAN TENGAH SEMESTER (UTS) GANJIL\nTAHUN AKADEMIK 2026–2027")
    r_title.bold = True
    r_title.font.size = Pt(15)
    r_title.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = sub.add_run(
        "Perancangan Data Warehouse Non-OLTP dan Otomatisasi Pipeline ETL Python melalui GitHub Actions\n"
        "pada Industri Pemantauan Kualitas Udara Perkotaan (Urban Air Quality Monitoring)"
    )
    r_sub.bold = True
    r_sub.font.size = Pt(12)

    doc.add_paragraph()

    add_table(
        doc,
        ["Atribut Akademik", "Keterangan"],
        [
            ["Nama Mahasiswa", "Ilham Jamaludin"],
            ["NIM", "2401010003"],
            ["Perguruan Tinggi", "Politeknik Mardira Indonesia"],
            ["Mata Kuliah", "Penambangan dan Pengolahan Data"],
            ["Semester", "V (Lima)"],
            ["Dosen Pengampu", "Raden Deden Ahmad Hidayat, M.Kom"],
            ["Nama Industri", "Pemantauan Kualitas Udara Perkotaan (Urban Air Quality Monitoring)"],
            ["Repositori GitHub", "https://github.com/Scrps0210/urban-air-quality-dw"],
        ],
    )

    # BAB 1
    add_heading_styled(doc, "1. Pendahuluan dan Spesifikasi Proses Bisnis", level=1)
    doc.add_paragraph(
        "Kualitas udara ambien di kawasan perkotaan merupakan indikator krusial bagi kesehatan masyarakat, "
        "perencanaan tata ruang kota, serta evaluasi kebijakan pengendalian emisi. Berbeda dengan sistem "
        "transaksional ritel atau perbankan, pemantauan lingkungan hidup menghasilkan data deret waktu (time-series) "
        "secara kontinu dari jaringan sensor dan layanan meteorologi."
    )
    doc.add_paragraph(
        "Spesifikasi proses bisnis pada industri Pemantauan Kualitas Udara Perkotaan yang dimodelkan dalam "
        "proyek ini meliputi empat tahapan terintegrasi:"
    )
    bullets_bp = [
        "1) Akuisisi Telemetri Lingkungan Multi-Zona: Mengumpulkan konsentrasi enam polutan utama (PM2.5, PM10, NO2, SO2, CO, dan O3) beserta parameter cuaca (suhu, kelembapan relatif, dan kecepatan angin) pada 6 titik stasiun dengan karakteristik zona berbeda (Traffic Corridor, Industrial, Commercial, Residential, dan Green Belt).",
        "2) Standardisasi Indeks Pencemar Udara (ISPU KLHK): Mengonversi konsentrasi polutan mentah menjadi skor ISPU menggunakan metode interpolasi linear berdasarkan tabel ambang batas Permen LHK RI No. P.14/MENLHK/SETJEN/KUM.1/7/2020, serta mengidentifikasi polutan dominan setiap jam.",
        "3) Deteksi Dini Anomali & Peringatan Kesehatan (Early Warning): Memberikan penanda otomatis (is_anomaly_alert = 1) apabila skor ISPU melampaui 100 (kategori Tidak Sehat atau lebih tinggi) maupun konsentrasi PM2.5 melebihi 55,4 µg/m³.",
        "4) Agregasi Spasial-Temporal & Analisis Dispersi: Menggabungkan kondisi kualitas udara dengan potensi dispersi atmosfer (berdasarkan kecepatan angin) untuk menghasilkan ringkasan harian per kota dan zona guna mendukung keputusan mitigasi pemerintah daerah.",
    ]
    for b in bullets_bp:
        doc.add_paragraph(b)

    # BAB 2
    add_heading_styled(doc, "2. Sumber Data Non-OLTP (Bukan Database Transaksional)", level=1)
    doc.add_paragraph(
        "Sesuai ketentuan tugas UTS bahwa sumber data Data Warehouse BUKAN berasal dari sistem OLTP "
        "(Online Transaction Processing), pipeline ini mengekstrak data sepenuhnya dari sumber non-OLTP berikut:"
    )
    add_table(
        doc,
        ["Sumber Data", "Format & Protokol", "Karakteristik Non-OLTP"],
        [
            [
                "Open-Meteo Air Quality & Weather API",
                "REST API (JSON Time-Series)",
                "Layanan telemetri lingkungan publik berbasis koordinat geografis yang menyediakan deret waktu per jam tanpa transaksi bisnis OLTP.",
            ],
            [
                "IoT Micro-Sensor Stream (iot_microsensor_stream.jsonl)",
                "Append-only JSONL / NDJSON",
                "Log aliran sensor mikro lapangan yang ditulis secara sekuensial (event stream) untuk validasi tingkat jalan raya dan kawasan industri.",
            ],
            [
                "Referensi Stasiun & Regulasi KLHK",
                "Static CSV & JSON (stations.csv, ispu_thresholds.json)",
                "Berkas konfigurasi spasial stasiun pemantauan dan matriks ambang batas baku mutu udara ambien.",
            ],
        ],
    )

    # BAB 3
    add_heading_styled(doc, "3. Arsitektur Data Warehouse (Star Schema)", level=1)
    doc.add_paragraph(
        "Data Warehouse dirancang menggunakan pendekatan pemodelan dimensional Kimball (Star Schema) yang "
        "diimplementasikan pada SQLite (warehouse/urban_air_quality_dw.db) serta diekspor ke lapisan analitik CSV "
        "(warehouse/marts/). Struktur skema terdiri atas empat tabel dimensi, dua tabel fakta, dan satu tabel audit ETL:"
    )
    add_table(
        doc,
        ["Nama Tabel", "Peran", "Atribut Utama"],
        [
            ["dim_station", "Dimensi Stasiun", "station_key (PK), station_id, station_name, city, zone_type, latitude, longitude, sensor_model"],
            ["dim_time", "Dimensi Waktu (Per Jam)", "time_key (PK YYYYMMDDHH), full_timestamp, date_iso, hour, day_of_week, is_weekend, time_of_day_band"],
            ["dim_pollutant_standard", "Dimensi Baku Mutu KLHK", "standard_key (PK), category_code, category_name_id, ispu_min, ispu_max, health_advisory"],
            ["dim_weather_condition", "Dimensi Meteorologi", "weather_key (PK), temp_band, humidity_band, wind_band, dispersion_potential"],
            ["fact_air_quality_hourly", "Fakta Telemetri Per Jam", "measurement_id (PK), FK ke 4 dimensi, PM2.5, PM10, NO2, SO2, CO, O3, ispu_score, dominant_pollutant, is_anomaly_alert"],
            ["fact_daily_zone_summary", "Fakta Agregasi Harian", "summary_id (PK), date_iso, city, zone_type, avg_ispu, max_ispu, avg_pm25, unhealthy_hours_count"],
            ["etl_audit_log", "Audit Eksekusi Pipeline", "run_id (PK), run_timestamp_utc, rows_extracted, rows_transformed, rows_loaded, anomaly_alerts_detected, status"],
        ],
    )

    star_img = CHARTS_DIR / "star_schema_diagram.png"
    if star_img.exists():
        p_star = doc.add_paragraph()
        p_star.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_star.add_run().add_picture(str(star_img), width=Inches(6.2))
        cap_star = doc.add_paragraph("Gambar 1. Diagram Star Schema Data Warehouse Pemantauan Kualitas Udara Perkotaan")
        cap_star.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sqlite_img = CHARTS_DIR / "sqlite_execution.png"
    if sqlite_img.exists():
        p_sql = doc.add_paragraph()
        p_sql.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sql.add_run().add_picture(str(sqlite_img), width=Inches(6.0))
        cap_sql = doc.add_paragraph("Gambar 2. Bukti Eksekusi DDL Star Schema Data Warehouse pada SQLite Online")
        cap_sql.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # BAB 4
    add_heading_styled(doc, "4. Implementasi Skrip Python ETL dan Otomatisasi GitHub Actions", level=1)
    doc.add_paragraph(
        "Pipeline ETL dibangun secara modular di dalam direktori src/ menggunakan Python:"
    )
    for item in [
        "src/extract.py: Mengambil data per jam dari Open-Meteo Air Quality & Weather API (5 hari terakhir + 1 hari prakiraan) untuk 6 stasiun, menyimpan snapshot JSON untuk reproduktifitas, serta membaca stream IoT JSONL.",
        "src/transform.py: Melakukan pembersihan data duplikat dan nilai kosong, menghitung sub-indeks dan skor ISPU KLHK, menentukan kategori kualitas udara, mengklasifikasikan band cuaca & potensi dispersi, serta menandai anomali peringatan dini.",
        "src/load.py: Menginisialisasi DDL Star Schema (warehouse/schema.sql), melakukan upsert idempoten ke tabel dimensi dan fakta SQLite, menyegarkan tabel ringkasan harian, mencatat log audit, serta mengekspor mart CSV.",
        "src/analytics.py: Mengekueri Data Warehouse untuk menghasilkan grafik visualisasi PNG dan ringkasan eksekutif Markdown.",
        "tests/test_etl.py: Menguji akurasi perhitungan sub-indeks ISPU, klasifikasi kategori KLHK, serta idempotensi proses load.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_paragraph(
        "Otomatisasi dijalankan melalui GitHub Actions pada berkas .github/workflows/etl_air_quality_dw.yml "
        "dengan jadwal cron setiap 6 jam sekali ('0 */6 * * *'), pemicu manual (workflow_dispatch), serta "
        "otomatis saat ada perubahan kode pada cabang main. Workflow ini menjalankan pytest, mengeksekusi "
        "python -m src.run_pipeline, melakukan commit otomatis pembaruan Data Warehouse ke repositori, dan "
        "mengunggah artefak hasil eksekusi."
    )

    colab_shots = [
        ("colab_1_setup_pytest.png", "Gambar 3. Eksekusi Google Colab: Clone Repositori & Pengujian Unit/Integrasi (pytest)"),
        ("colab_2_extract_transform.png", "Gambar 4. Eksekusi Google Colab: Modul Extract (src/extract.py) & Transform (src/transform.py)"),
        ("colab_3_load.png", "Gambar 5. Eksekusi Google Colab: Modul Load (src/load.py) ke SQLite Data Warehouse"),
        ("colab_4_analytics.png", "Gambar 6. Eksekusi Google Colab: Modul Analytics (src/analytics.py)"),
        ("colab_5_run_pipeline.png", "Gambar 7. Eksekusi Google Colab: Pipeline End-to-End (python -m src.run_pipeline)"),
    ]
    for fname, caption in colab_shots:
        img_path = CHARTS_DIR / fname
        if img_path.exists():
            p_c = doc.add_paragraph()
            p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_c.add_run().add_picture(str(img_path), width=Inches(6.0))
            cap_c = doc.add_paragraph(caption)
            cap_c.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # BAB 5
    add_heading_styled(doc, "5. Hasil Eksekusi Pipeline dan Analisis Kualitas Udara", level=1)
    doc.add_paragraph(
        "Berdasarkan eksekusi pipeline secara langsung pada 30 November 2026, seluruh pengujian unit dan integrasi "
        "berhasil lulus (3 passed). Pipeline mengekstrak total 870 baris telemetri non-OLTP (864 baris dari "
        "Open-Meteo API dan 6 baris dari stream sensor mikro IoT JSONL), memproses 870 baris bersih ke dalam "
        "fact_air_quality_hourly, serta mendeteksi 449 jam observasi dengan status peringatan dini (is_anomaly_alert = 1)."
    )

    add_table(
        doc,
        ["Stasiun & Zona", "Rata-rata ISPU", "Maksimum ISPU", "Rata-rata PM2.5 (µg/m³)"],
        [
            ["Bekasi (Industrial)", "127.56", "270.17", "82.03"],
            ["Tangerang Selatan (Residential)", "124.45", "222.11", "78.96"],
            ["Bandung (Green Belt)", "109.19", "193.22", "63.77"],
            ["Jakarta Timur (Industrial)", "101.57", "172.77", "58.17"],
            ["Jakarta Pusat (Traffic Corridor)", "101.51", "172.77", "58.11"],
            ["Surabaya (Commercial)", "85.44", "211.50", "44.83"],
        ],
    )

    add_table(
        doc,
        ["Kategori Kualitas Udara (KLHK)", "Jumlah Jam Observasi"],
        [
            ["Tidak Sehat", "428"],
            ["Sedang", "411"],
            ["Sangat Tidak Sehat", "21"],
            ["Baik", "10"],
        ],
    )

    chart1 = CHARTS_DIR / "ispu_by_station_zone.png"
    if chart1.exists():
        p_img1 = doc.add_paragraph()
        p_img1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img1.add_run().add_picture(str(chart1), width=Inches(5.8))
        cap1 = doc.add_paragraph("Gambar 8. Perbandingan Skor ISPU Rata-rata dan Maksimum per Zona Stasiun")
        cap1.alignment = WD_ALIGN_PARAGRAPH.CENTER

    chart2 = CHARTS_DIR / "diurnal_air_quality_trend.png"
    if chart2.exists():
        p_img2 = doc.add_paragraph()
        p_img2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img2.add_run().add_picture(str(chart2), width=Inches(5.8))
        cap2 = doc.add_paragraph("Gambar 9. Pola Diurnal (Per Jam) Kualitas Udara Perkotaan (ISPU & PM2.5)")
        cap2.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # BAB 6
    add_heading_styled(doc, "6. Kesimpulan", level=1)
    doc.add_paragraph(
        "Sistem Data Warehouse Pemantauan Kualitas Udara Perkotaan berhasil dibangun dengan memanfaatkan sumber "
        "data non-OLTP (REST API lingkungan dan aliran sensor IoT JSONL), dimodelkan ke dalam arsitektur Star Schema "
        "yang terstruktur, serta diotomatisasi penuh menggunakan skrip Python dan GitHub Actions. Hasil analisis "
        "menunjukkan bahwa zona industri di Bekasi mencatat rata-rata ISPU tertinggi (127,56) dengan puncak "
        "mencapai 270,17 (kategori Sangat Tidak Sehat), sehingga Data Warehouse ini dapat menjadi dasar objektif "
        "bagi pengambilan keputusan mitigasi polusi udara perkotaan."
    )
    doc.add_paragraph(
        "Seluruh kode sumber, skema Data Warehouse, berkas workflow GitHub Actions, serta hasil olahan tersedia "
        "pada repositori GitHub: https://github.com/Scrps0210/urban-air-quality-dw"
    )

    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT_DOCX)
    print(f"Generated DOCX report at: {OUTPUT_DOCX}")


if __name__ == "__main__":
    build_report()

