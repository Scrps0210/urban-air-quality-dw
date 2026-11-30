"""Main ETL orchestrator for the Urban Air Quality Monitoring Data Warehouse."""

from __future__ import annotations

import logging
import sys

from src.analytics import generate_analytics
from src.extract import extract_all
from src.load import load_warehouse
from src.transform import transform_telemetry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("run_pipeline")


def main() -> int:
    logger.info("Starting Urban Air Quality Data Warehouse ETL pipeline...")
    stations_df, raw_df, ispu_config = extract_all()
    logger.info("Extraction complete: %d raw telemetry rows.", len(raw_df))

    if raw_df.empty:
        logger.error("No raw telemetry rows extracted. Aborting.")
        return 1

    transformed_df = transform_telemetry(raw_df, stations_df, ispu_config)
    logger.info("Transformation complete: %d clean rows.", len(transformed_df))

    metrics = load_warehouse(transformed_df, stations_df, ispu_config, rows_extracted=len(raw_df))
    logger.info("Load complete: %s", metrics)

    outputs = generate_analytics()
    logger.info("Analytics & charts generated: %s", outputs)
    return 0


if __name__ == "__main__":
    sys.exit(main())

