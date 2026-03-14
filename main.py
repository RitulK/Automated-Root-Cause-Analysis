"""
Main orchestration script for the Battery Failure Analysis System.
Coordinates data generation, processing, anomaly detection, analysis, and report generation.
"""

import sys
import os
import logging
import json
import pandas as pd
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (
    DATASET_CONFIG,
    PROCESSING_CONFIG,
    ANOMALY_CONFIG,
    LLM_CONFIG,
    REPORT_CONFIG,
    LOGGING_CONFIG,
    TELEMETRY_CSV,
    ERROR_LOG_CSV,
    METADATA_CSV,
)
from generators import (
    TelemetryDataGenerator,
    ErrorLogGenerator,
    MetadataGenerator,
)
from processing import DataProcessor
from anomaly_detection import AnomalyDetector
from utils.event_summarizer import EventSummarizer
from llm import LMStudioClient
from reports import ReportGenerator


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOGGING_CONFIG["log_file"]),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def generate_datasets():
    """Generate synthetic datasets for testing."""
    logger.info("=" * 80)
    logger.info("STEP 1: GENERATING SYNTHETIC DATASETS")
    logger.info("=" * 80)

    try:
        # Generate battery metadata
        logger.info("Generating battery metadata...")
        meta_gen = MetadataGenerator()
        metadata_df = meta_gen.generate_metadata(
            num_batteries=DATASET_CONFIG["num_batteries"]
        )
        metadata_df.to_csv(METADATA_CSV, index=False)
        logger.info(f"✓ Metadata saved: {METADATA_CSV} ({len(metadata_df)} batteries)")

        # Generate telemetry data
        logger.info("Generating telemetry data (this may take a moment)...")
        tel_gen = TelemetryDataGenerator(seed=DATASET_CONFIG["random_seed"])
        telemetry_df = tel_gen.generate_dataset(
            num_batteries=DATASET_CONFIG["num_batteries"],
            cells_per_battery=DATASET_CONFIG["cells_per_battery"],
            hours=DATASET_CONFIG["simulation_hours"],
            anomaly_rate=DATASET_CONFIG["anomaly_rate"],
        )
        telemetry_df.to_csv(TELEMETRY_CSV, index=False)
        logger.info(f"✓ Telemetry saved: {TELEMETRY_CSV} ({len(telemetry_df)} records)")

        # Generate error logs
        logger.info("Generating error logs...")
        error_gen = ErrorLogGenerator(seed=DATASET_CONFIG["random_seed"])
        error_logs_df = error_gen.generate_errors_from_telemetry(telemetry_df)
        error_logs_df.to_csv(ERROR_LOG_CSV, index=False)
        logger.info(f"✓ Error logs saved: {ERROR_LOG_CSV} ({len(error_logs_df)} errors)")

        return metadata_df, telemetry_df, error_logs_df

    except Exception as e:
        logger.error(f"Error generating datasets: {e}", exc_info=True)
        raise


def process_data(metadata_df, telemetry_df):
    """Process and preprocess data."""
    logger.info("\n" + "=" * 80)
    logger.info("STEP 2: DATA PROCESSING AND PREPROCESSING")
    logger.info("=" * 80)

    try:
        processor = DataProcessor(metadata_df)
        processed_df = processor.process_telemetry(telemetry_df)
        logger.info(f"✓ Processed {len(processed_df)} records")
        logger.info(f"✓ Columns: {len(processed_df.columns)}")

        return processor, processed_df

    except Exception as e:
        logger.error(f"Error processing data: {e}", exc_info=True)
        raise


def detect_anomalies(metadata_df, processed_df):
    """Detect anomalies in telemetry data."""
    logger.info("\n" + "=" * 80)
    logger.info("STEP 3: ANOMALY DETECTION")
    logger.info("=" * 80)

    try:
        detector = AnomalyDetector(metadata_df)
        anomalies_df = detector.detect_anomalies(processed_df)
        logger.info(f"✓ Detected {len(anomalies_df)} anomalies")

        # Show anomaly breakdown
        if len(anomalies_df) > 0:
            anomaly_counts = anomalies_df["anomaly_type"].value_counts()
            logger.info("Anomaly breakdown:")
            for anom_type, count in anomaly_counts.items():
                logger.info(f"  - {anom_type}: {count}")

        return detector, anomalies_df

    except Exception as e:
        logger.error(f"Error detecting anomalies: {e}", exc_info=True)
        raise


def summarize_events(metadata_df, anomalies_df):
    """Summarize events from anomalies."""
    logger.info("\n" + "=" * 80)
    logger.info("STEP 4: EVENT SUMMARIZATION")
    logger.info("=" * 80)

    try:
        summarizer = EventSummarizer()
        summaries = summarizer.summarize_events(anomalies_df, metadata_df)
        logger.info(f"✓ Created summaries for {len(summaries)} batteries")

        for battery_id, summary in summaries.items():
            logger.info(f"\n  Battery: {battery_id}")
            logger.info(f"  Severity: {summary['severity_assessment']}")
            logger.info(f"  Events: {summary['event_count']}")
            logger.info(f"  Affected Cells: {summary['affected_cells']}/{summary['num_cells']}")

        return summarizer, summaries

    except Exception as e:
        logger.error(f"Error summarizing events: {e}", exc_info=True)
        raise


def analyze_with_llm(summarizer, summaries):
    """Perform LLM-based root cause analysis."""
    logger.info("\n" + "=" * 80)
    logger.info("STEP 5: LLM ROOT CAUSE ANALYSIS")
    logger.info("=" * 80)

    if not LLM_CONFIG["enabled"]:
        logger.info("⊘ LLM analysis disabled in config")
        return {}

    try:
        client = LMStudioClient(api_endpoint=LLM_CONFIG["api_endpoint"])
        analyses = {}

        for battery_id, summary in summaries.items():
            logger.info(f"\nAnalyzing battery {battery_id}...")

            prompt = summarizer.generate_prompt_for_llm(summary)
            result = client.analyze_battery_failure(
                prompt=prompt,
                temperature=LLM_CONFIG["temperature"],
                max_tokens=LLM_CONFIG["max_tokens"],
            )

            if result["success"]:
                logger.info(f"✓ Analysis received for {battery_id}")
                analyses[battery_id] = result
            else:
                logger.warning(f"✗ Analysis failed for {battery_id}: {result.get('error')}")
                analyses[battery_id] = result

        return analyses

    except Exception as e:
        logger.error(f"Error during LLM analysis: {e}", exc_info=True)
        return {}


def generate_reports(
    metadata_df,
    processed_df,
    anomalies_df,
    summaries,
    analyses,
):
    """Generate PDF reports."""
    logger.info("\n" + "=" * 80)
    logger.info("STEP 6: REPORT GENERATION")
    logger.info("=" * 80)

    try:
        report_gen = ReportGenerator(output_dir=REPORT_CONFIG["output_dir"])
        report_paths = []

        for battery_id, summary in summaries.items():
            logger.info(f"\nGenerating report for {battery_id}...")

            # Filter data for this battery
            battery_telemetry = processed_df[
                processed_df["battery_id"] == battery_id
            ]
            battery_anomalies = anomalies_df[
                anomalies_df["battery_id"] == battery_id
            ]

            # Get analysis if available
            analysis = analyses.get(battery_id, None)

            # Generate report
            report_path = report_gen.generate_report(
                battery_id=battery_id,
                battery_summary=summary,
                processed_telemetry=battery_telemetry,
                anomalies=battery_anomalies,
                llm_analysis=analysis,
            )

            report_paths.append(report_path)
            logger.info(f"✓ Report saved: {report_path}")

        return report_paths

    except Exception as e:
        logger.error(f"Error generating reports: {e}", exc_info=True)
        return []


def save_analysis_summary(summaries, analyses):
    """Save analysis summary as JSON."""
    logger.info("\n" + "=" * 80)
    logger.info("SAVING ANALYSIS SUMMARY")
    logger.info("=" * 80)

    try:
        summary_data = {}

        for battery_id, summary in summaries.items():
            summary_data[battery_id] = {
                "battery_info": {
                    "id": summary["battery_id"],
                    "manufacturer": summary["manufacturer"],
                    "chemistry": summary["chemistry"],
                    "capacity_ah": summary["capacity_ah"],
                    "num_cells": summary["num_cells"],
                },
                "analysis": {
                    "affected_cells": summary["affected_cells"],
                    "affected_cells_percentage": summary["affected_cells_percentage"],
                    "total_anomalies": summary["total_anomalies"],
                    "severity": summary["severity_assessment"],
                    "anomaly_types": summary["anomaly_types"],
                    "events": summary["events"],
                },
                "llm_analysis": analyses.get(battery_id, {}).get(
                    "success", False
                ),
            }

        summary_path = os.path.join(
            REPORT_CONFIG["output_dir"],
            f"analysis_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        )

        with open(summary_path, "w") as f:
            json.dump(summary_data, f, indent=2, default=str)

        logger.info(f"✓ Analysis summary saved: {summary_path}")

    except Exception as e:
        logger.error(f"Error saving analysis summary: {e}", exc_info=True)


def main():
    """Main execution function."""
    logger.info("\n")
    logger.info("╔" + "=" * 78 + "╗")
    logger.info("║" + " " * 78 + "║")
    logger.info(
        "║"
        + "AUTOMATED BATTERY FAILURE ROOT-CAUSE ANALYSIS SYSTEM".center(78)
        + "║"
    )
    logger.info("║" + " " * 78 + "║")
    logger.info("╚" + "=" * 78 + "╝")

    start_time = datetime.now()

    try:
        # Step 1: Generate datasets
        metadata_df, telemetry_df, error_logs_df = generate_datasets()

        # Step 2: Process data
        processor, processed_df = process_data(metadata_df, telemetry_df)

        # Step 3: Detect anomalies
        detector, anomalies_df = detect_anomalies(metadata_df, processed_df)

        # Step 4: Summarize events
        summarizer, summaries = summarize_events(metadata_df, anomalies_df)

        # Step 5: LLM analysis
        analyses = analyze_with_llm(summarizer, summaries)

        # Step 6: Generate reports
        report_paths = generate_reports(
            metadata_df,
            processed_df,
            anomalies_df,
            summaries,
            analyses,
        )

        # Save analysis summary
        save_analysis_summary(summaries, analyses)

        # Final summary
        logger.info("\n" + "=" * 80)
        logger.info("EXECUTION COMPLETED")
        logger.info("=" * 80)

        elapsed_time = (datetime.now() - start_time).total_seconds()
        logger.info(f"Total execution time: {elapsed_time:.2f} seconds")
        logger.info(f"Datasets generated: {TELEMETRY_CSV}, {METADATA_CSV}, {ERROR_LOG_CSV}")
        logger.info(f"Reports generated: {len(report_paths)}")
        logger.info(f"Output directory: {REPORT_CONFIG['output_dir']}")

        logger.info("\n✓ System completed successfully!")

        return 0

    except Exception as e:
        logger.error(f"\n✗ System failed with error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
