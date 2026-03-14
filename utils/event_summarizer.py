"""
Event summarization module that converts anomalies into structured summaries.
"""

import pandas as pd
from datetime import datetime
from collections import defaultdict


class EventSummarizer:
    """Converts raw anomalies into structured event summaries."""

    def __init__(self):
        """Initialize the event summarizer."""
        pass

    def summarize_events(self, anomalies_df, metadata_df):
        """
        Summarize anomalies into human-readable events.

        Args:
            anomalies_df: DataFrame with detected anomalies
            metadata_df: DataFrame with battery metadata

        Returns:
            Dictionary with battery-specific event summaries
        """
        metadata_dict = {
            row["battery_id"]: row
            for _, row in metadata_df.iterrows()
        }

        summaries = {}

        # Group anomalies by battery
        for battery_id in anomalies_df["battery_id"].unique():
            battery_anomalies = anomalies_df[
                anomalies_df["battery_id"] == battery_id
            ]
            metadata = metadata_dict.get(battery_id, {})

            summary = self._create_battery_summary(
                battery_id,
                battery_anomalies,
                metadata
            )

            summaries[battery_id] = summary

        return summaries

    def _create_battery_summary(self, battery_id, anomalies_df, metadata):
        """Create a summary for a specific battery."""
        events = []
        anomaly_counts = defaultdict(int)
        max_values = {}

        # Aggregate anomalies
        for _, row in anomalies_df.iterrows():
            anomaly_type = row["anomaly_type"]
            anomaly_counts[anomaly_type] += 1

            # Track maximum values for severity assessment
            if "value" in row:
                if anomaly_type not in max_values or row["value"] > max_values[anomaly_type]:
                    max_values[anomaly_type] = row["value"]

        # Generate event descriptions
        if "overvoltage" in anomaly_counts:
            count = anomaly_counts["overvoltage"]
            max_val = max_values.get("overvoltage", 0)
            events.append(
                f"Voltage spike detected: Peak {max_val}V ({count} occurrences)"
            )

        if "undervolten" in anomaly_counts:
            count = anomaly_counts["undervoltage"]
            events.append(f"Low voltage warning: {count} occurrences")

        if "overtemp" in anomaly_counts:
            count = anomaly_counts["overtemp"]
            max_val = max_values.get("overtemp", 0)
            events.append(
                f"Temperature spike detected: Peak {max_val}°C ({count} occurrences)"
            )

        if "overcurrent" in anomaly_counts:
            count = anomaly_counts["overcurrent"]
            max_val = max_values.get("overcurrent", 0)
            events.append(
                f"High current detected: Peak {max_val}A ({count} occurrences)"
            )

        if "cell_imbalance" in anomaly_counts:
            count = anomaly_counts["cell_imbalance"]
            events.append(f"Cell-to-cell voltage imbalance: {count} occurrences")

        if "low_soh" in anomaly_counts:
            events.append("Battery State of Health (SOH) is degraded")

        # Detect fast charging
        if "current_rapid_change" in anomaly_counts:
            events.append("Rapid current change detected (fast charging?)")

        if "voltage_rapid_change" in anomaly_counts:
            events.append("Rapid voltage change detected")

        if not events:
            events.append("No significant anomalies detected")

        # Key metrics
        num_cells = metadata.get("num_cells", 12)
        affected_cells = anomalies_df["cell_id"].nunique()
        percentage_affected = (affected_cells / num_cells) * 100 if num_cells > 0 else 0

        # Time range
        time_range_start = anomalies_df["timestamp"].min() if len(anomalies_df) > 0 else None
        time_range_end = anomalies_df["timestamp"].max() if len(anomalies_df) > 0 else None

        return {
            "battery_id": battery_id,
            "manufacturer": metadata.get("manufacturer", "Unknown"),
            "chemistry": metadata.get("chemistry", "Unknown"),
            "capacity_ah": metadata.get("capacity_ah", 0),
            "num_cells": num_cells,
            "affected_cells": affected_cells,
            "affected_cells_percentage": round(percentage_affected, 2),
            "total_anomalies": len(anomalies_df),
            "anomaly_types": dict(anomaly_counts),
            "events": events,
            "event_count": len(events),
            "time_range": {
                "start": time_range_start.isoformat() if time_range_start else None,
                "end": time_range_end.isoformat() if time_range_end else None
            },
            "severity_assessment": self._assess_severity(anomaly_counts, num_cells, affected_cells),
        }

    def _assess_severity(self, anomaly_counts, num_cells, affected_cells):
        """Assess overall severity of battery state."""
        if len(anomaly_counts) == 0:
            return "GREEN"

        # Severity scoring
        score = 0

        if anomaly_counts.get("overvoltage", 0) > 3:
            score += 30

        if anomaly_counts.get("overtemp", 0) > 3:
            score += 25

        if anomaly_counts.get("overcurrent", 0) > 2:
            score += 20

        affected_percentage = (affected_cells / max(num_cells, 1)) * 100
        if affected_percentage > 50:
            score += 25

        if anomaly_counts.get("cell_imbalance", 0) > 5:
            score += 15

        if score >= 60:
            return "RED"
        elif score >= 30:
            return "YELLOW"
        else:
            return "GREEN"

    def generate_prompt_for_llm(self, battery_summary):
        """
        Generate a prompt for the LLM based on a battery summary.

        Args:
            battery_summary: Dictionary with battery summary

        Returns:
            String containing the prompt for the LLM
        """
        events_text = "\n".join(
            [f"- {event}" for event in battery_summary["events"]]
        )

        prompt = f"""You are a battery diagnostics expert specializing in Battery Management System (BMS) analysis.

Analyze the following battery telemetry anomalies and provide a comprehensive root cause analysis.

**Battery Information:**
- Battery ID: {battery_summary['battery_id']}
- Manufacturer: {battery_summary['manufacturer']}
- Chemistry: {battery_summary['chemistry']}
- Capacity: {battery_summary['capacity_ah']} Ah
- Number of Cells: {battery_summary['num_cells']}
- Affected Cells: {battery_summary['affected_cells']} ({battery_summary['affected_cells_percentage']}%)

**Detected Events:**
{events_text}

**Anomaly Summary:**
- Total Anomalies Detected: {battery_summary['total_anomalies']}
- Severity Level: {battery_summary['severity_assessment']}

**Your Analysis Should Include:**
1. **Root Cause Explanation**: What is the most likely cause of these anomalies?
2. **Contributing Factors**: What other factors may have contributed to this failure?
3. **Failure Progression**: How did the battery likely degrade to this state?
4. **Recommended Actions**: What immediate actions should be taken?
5. **Preventive Measures**: How can this failure be prevented in the future?

Provide a clear, technical analysis suitable for engineers and maintenance teams."""

        return prompt


if __name__ == "__main__":
    from generators import TelemetryDataGenerator, MetadataGenerator
    from processing import DataProcessor
    from anomaly_detection import AnomalyDetector

    # Generate test data
    meta_gen = MetadataGenerator()
    metadata_df = meta_gen.generate_metadata(num_batteries=3)

    tel_gen = TelemetryDataGenerator(seed=42)
    telemetry_df = tel_gen.generate_dataset(
        num_batteries=3,
        cells_per_battery=8,
        hours=12,
        anomaly_rate=0.2
    )

    # Process and detect
    processor = DataProcessor(metadata_df)
    processed_df = processor.process_telemetry(telemetry_df)

    detector = AnomalyDetector(metadata_df)
    anomalies_df = detector.detect_anomalies(processed_df)

    # Summarize
    summarizer = EventSummarizer()
    summaries = summarizer.summarize_events(anomalies_df, metadata_df)

    for battery_id, summary in summaries.items():
        print(f"\n{'='*60}")
        print(f"Battery: {battery_id}")
        print(f"{'='*60}")
        print(f"Manufacturer: {summary['manufacturer']}")
        print(f"Chemistry: {summary['chemistry']}")
        print(f"Affected Cells: {summary['affected_cells']}/{summary['num_cells']} ({summary['affected_cells_percentage']}%)")
        print(f"Severity: {summary['severity_assessment']}")
        print(f"\nEvents ({summary['event_count']}):")
        for event in summary["events"]:
            print(f"  - {event}")

        print(f"\nLLM Prompt Preview:")
        prompt = summarizer.generate_prompt_for_llm(summary)
        print(prompt[:500] + "...")
