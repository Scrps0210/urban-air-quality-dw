"""Analytics module: generates PNG charts and executive Markdown summary from the Data Warehouse."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.config import CHARTS_DIR, DW_DB_PATH, REPORTS_DIR


def generate_analytics(db_path: Path = DW_DB_PATH, charts_dir: Path = CHARTS_DIR) -> dict[str, str]:
    """Query the Data Warehouse and produce visual charts + Markdown executive summary."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        zone_df = pd.read_sql_query(
            """
            SELECT
                s.city || ' (' || s.zone_type || ')' AS station_label,
                s.zone_type,
                ROUND(AVG(f.ispu_score), 2) AS avg_ispu,
                ROUND(MAX(f.ispu_score), 2) AS max_ispu,
                ROUND(AVG(f.pm2_5_ugm3), 2) AS avg_pm25
            FROM fact_air_quality_hourly f
            JOIN dim_station s ON f.station_key = s.station_key
            GROUP BY s.station_id
            ORDER BY avg_ispu DESC
            """,
            conn,
        )

        diurnal_df = pd.read_sql_query(
            """
            SELECT
                t.hour,
                ROUND(AVG(f.ispu_score), 2) AS avg_ispu,
                ROUND(AVG(f.pm2_5_ugm3), 2) AS avg_pm25
            FROM fact_air_quality_hourly f
            JOIN dim_time t ON f.time_key = t.time_key
            GROUP BY t.hour
            ORDER BY t.hour
            """,
            conn,
        )

        cat_df = pd.read_sql_query(
            """
            SELECT
                p.category_name_id AS category,
                COUNT(*) AS total_hours
            FROM fact_air_quality_hourly f
            JOIN dim_pollutant_standard p ON f.standard_key = p.standard_key
            GROUP BY p.category_code
            ORDER BY total_hours DESC
            """,
            conn,
        )
    finally:
        conn.close()

    # Chart 1: Average & Max ISPU by Urban Monitoring Zone
    chart1_path = charts_dir / "ispu_by_station_zone.png"
    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = range(len(zone_df))
    ax.bar(x, zone_df["avg_ispu"], width=0.45, label="Rata-rata ISPU", color="#2b6cb0")
    ax.bar([i + 0.45 for i in x], zone_df["max_ispu"], width=0.45, label="Maksimum ISPU", color="#e53e3e", alpha=0.85)
    ax.axhline(50, color="#38a169", linestyle="--", linewidth=1, label="Batas Baik (50)")
    ax.axhline(100, color="#dd6b20", linestyle="--", linewidth=1, label="Batas Tidak Sehat (100)")
    ax.set_xticks([i + 0.22 for i in x])
    ax.set_xticklabels(zone_df["station_label"], rotation=20, ha="right", fontsize=8.5)
    ax.set_ylabel("Skor ISPU")
    ax.set_title("Perbandingan Skor ISPU Rata-rata & Maksimum per Zona Stasiun")
    ax.legend(fontsize=8)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    plt.tight_layout()
    plt.savefig(chart1_path, dpi=150)
    plt.close(fig)

    # Chart 2: Diurnal Pattern (Hourly ISPU & PM2.5)
    chart2_path = charts_dir / "diurnal_air_quality_trend.png"
    fig, ax1 = plt.subplots(figsize=(9, 4.5))
    ax1.plot(diurnal_df["hour"], diurnal_df["avg_ispu"], marker="o", color="#2b6cb0", linewidth=2, label="Rata-rata ISPU")
    ax1.set_xlabel("Jam (WIB)")
    ax1.set_ylabel("Skor ISPU", color="#2b6cb0")
    ax1.set_xticks(range(0, 24, 2))
    ax1.grid(True, linestyle=":", alpha=0.5)

    ax2 = ax1.twinx()
    ax2.plot(diurnal_df["hour"], diurnal_df["avg_pm25"], marker="s", linestyle="--", color="#d69e2e", linewidth=1.8, label="Rata-rata PM2.5 (µg/m³)")
    ax2.set_ylabel("PM2.5 (µg/m³)", color="#d69e2e")
    plt.title("Pola Diurnal (Per Jam) Kualitas Udara Perkotaan")
    fig.tight_layout()
    plt.savefig(chart2_path, dpi=150)
    plt.close(fig)

    # Executive Summary Markdown
    summary_path = REPORTS_DIR / "executive_summary.md"
    top_station = zone_df.iloc[0] if not zone_df.empty else None
    lines = [
        "# Ringkasan Analitik Data Warehouse Kualitas Udara Perkotaan",
        "",
        "## 1. Ringkasan Skor ISPU per Zona Pemantauan",
        "",
        "| Stasiun & Zona | Rata-rata ISPU | Maksimum ISPU | Rata-rata PM2.5 (µg/m³) |",
        "|---|---:|---:|---:|",
    ]
    for _, r in zone_df.iterrows():
        lines.append(f"| {r['station_label']} | {r['avg_ispu']} | {r['max_ispu']} | {r['avg_pm25']} |")

    lines.extend(["", "## 2. Distribusi Kategori Kualitas Udara (KLHK)", "", "| Kategori | Jumlah Jam Observasi |", "|---|---:|"])
    for _, r in cat_df.iterrows():
        lines.append(f"| {r['category']} | {r['total_hours']} |")

    if top_station is not None:
        lines.extend([
            "",
            "## 3. Temuan Utama",
            f"- Zona dengan rata-rata ISPU tertinggi adalah **{top_station['station_label']}** dengan rata-rata ISPU **{top_station['avg_ispu']}** dan puncak **{top_station['max_ispu']}**.",
        ])

    summary_path.write_text("\n".join(lines), encoding="utf-8")
    return {
        "chart_station_zone": str(chart1_path),
        "chart_diurnal": str(chart2_path),
        "summary_md": str(summary_path),
    }

