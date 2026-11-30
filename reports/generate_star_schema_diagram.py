"""Generate a visual Star Schema diagram PNG for the Urban Air Quality Data Warehouse."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_PNG = BASE_DIR / "reports" / "charts" / "star_schema_diagram.png"


def draw_table_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    columns: list[str],
    header_color: str,
    body_color: str,
) -> None:
    # Body box
    body = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.15",
        linewidth=1.5,
        edgecolor=header_color,
        facecolor=body_color,
        zorder=2,
    )
    ax.add_patch(body)

    # Header bar
    hdr_h = 0.55
    header = FancyBboxPatch(
        (x, y + h - hdr_h),
        w,
        hdr_h,
        boxstyle="round,pad=0.02,rounding_size=0.15",
        linewidth=1.5,
        edgecolor=header_color,
        facecolor=header_color,
        zorder=3,
    )
    ax.add_patch(header)

    ax.text(
        x + w / 2,
        y + h - hdr_h / 2,
        title,
        ha="center",
        va="center",
        color="white",
        fontsize=9.5,
        fontweight="bold",
        family="DejaVu Sans",
        zorder=4,
    )

    # Columns text
    col_text = "\n".join(columns)
    ax.text(
        x + 0.18,
        y + h - hdr_h - 0.18,
        col_text,
        ha="left",
        va="top",
        color="#1a202c",
        fontsize=8,
        family="DejaVu Sans Mono",
        linespacing=1.35,
        zorder=4,
    )


def build_diagram() -> None:
    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(13, 8.2))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    ax.text(
        7.0,
        8.85,
        "Star Schema Data Warehouse: Pemantauan Kualitas Udara Perkotaan",
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#1a365d",
    )

    # Central Fact Table
    draw_table_box(
        ax,
        x=4.6,
        y=2.35,
        w=4.8,
        h=4.6,
        title="FACT: fact_air_quality_hourly",
        columns=[
            "PK  measurement_id",
            "FK  station_key  -> dim_station",
            "FK  time_key     -> dim_time",
            "FK  standard_key -> dim_pollutant_standard",
            "FK  weather_key  -> dim_weather_condition",
            "----------------------------------------",
            "    pm2_5_ugm3, pm10_ugm3, no2_ugm3",
            "    so2_ugm3, co_ugm3, o3_ugm3",
            "    temperature_c, humidity_pct, wind_speed_kmh",
            "    ispu_score, dominant_pollutant",
            "    is_anomaly_alert, data_source",
        ],
        header_color="#1a365d",
        body_color="#ebf8ff",
    )

    # Top-Left: dim_station
    draw_table_box(
        ax,
        x=0.3,
        y=5.4,
        w=3.5,
        h=2.8,
        title="DIM: dim_station",
        columns=[
            "PK  station_key",
            "    station_id (UQ)",
            "    station_name",
            "    city, zone_type",
            "    latitude, longitude",
            "    sensor_model",
            "    installation_year",
        ],
        header_color="#2f855a",
        body_color="#f0fff4",
    )

    # Top-Right: dim_time
    draw_table_box(
        ax,
        x=10.2,
        y=5.4,
        w=3.5,
        h=2.8,
        title="DIM: dim_time",
        columns=[
            "PK  time_key (YYYYMMDDHH)",
            "    full_timestamp (UQ)",
            "    date_iso, year, month",
            "    day, hour",
            "    day_of_week, is_weekend",
            "    time_of_day_band",
        ],
        header_color="#2f855a",
        body_color="#f0fff4",
    )

    # Bottom-Left: dim_pollutant_standard
    draw_table_box(
        ax,
        x=0.3,
        y=1.3,
        w=3.5,
        h=2.5,
        title="DIM: dim_pollutant_standard",
        columns=[
            "PK  standard_key",
            "    category_code (UQ)",
            "    category_name_id",
            "    ispu_min, ispu_max",
            "    health_advisory",
        ],
        header_color="#2f855a",
        body_color="#f0fff4",
    )

    # Bottom-Right: dim_weather_condition
    draw_table_box(
        ax,
        x=10.2,
        y=1.3,
        w=3.5,
        h=2.5,
        title="DIM: dim_weather_condition",
        columns=[
            "PK  weather_key",
            "    temp_band",
            "    humidity_band",
            "    wind_band",
            "    dispersion_potential",
        ],
        header_color="#2f855a",
        body_color="#f0fff4",
    )

    # Relationship lines (1 to N)
    connectors = [
        ((3.82, 6.4), (4.58, 5.8), "1", "N"),
        ((10.18, 6.4), (9.42, 5.8), "1", "N"),
        ((3.82, 2.7), (4.58, 3.5), "1", "N"),
        ((10.18, 2.7), (9.42, 3.5), "1", "N"),
    ]
    for (x1, y1), (x2, y2), lbl1, lbl2 in connectors:
        ax.plot([x1, x2], [y1, y2], color="#4a5568", linewidth=1.8, zorder=1)
        ax.text(x1 + (0.12 if x1 < x2 else -0.18), y1 + 0.1, lbl1, fontsize=8.5, fontweight="bold", color="#2d3748")
        ax.text(x2 + (-0.22 if x1 < x2 else 0.12), y2 + 0.1, lbl2, fontsize=8.5, fontweight="bold", color="#2d3748")

    # Supporting tables note at bottom
    ax.text(
        7.0,
        0.55,
        "Tabel Pendukung: fact_daily_zone_summary (Mart Agregasi Harian per Kota & Zona)  |  etl_audit_log (Log Eksekusi Pipeline)",
        ha="center",
        va="center",
        fontsize=9,
        color="#4a5568",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#edf2f7", edgecolor="#cbd5e0"),
    )

    plt.tight_layout()
    plt.savefig(OUT_PNG, dpi=180)
    plt.close(fig)
    print(f"Saved Star Schema diagram to: {OUT_PNG}")


if __name__ == "__main__":
    build_diagram()

