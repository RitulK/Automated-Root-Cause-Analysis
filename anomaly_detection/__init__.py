"""
Anomaly detection engine using multiple methods.
"""

import pandas as pd
import numpy as np
from datetime import timedelta


class AnomalyDetector:
    """Detects anomalies in BMS telemetry data using multiple methods."""

    def __init__(self, metadata_df):
        """
        Initialize the anomaly detector.

        Args:
            metadata_df: DataFrame containing battery metadata
        """
        self.metadata_df = metadata_df
        self.metadata_dict = {
            row["battery_id"]: row
            for _, row in metadata_df.iterrows()
        }
        self.anomalies = []

    def detect_anomalies(self, telemetry_df):
        """
        Detect anomalies using multiple methods.

        Args:
            telemetry_df: Processed telemetry DataFrame

        Returns:
            DataFrame with detected anomalies
        """
        self.anomalies = []

        # Apply different detection methods
        self._threshold_based_detection(telemetry_df)
        self._zscore_detection(telemetry_df)
        self._rate_of_change_detection(telemetry_df)
        self._state_imbalance_detection(telemetry_df)

        # Remove duplicates and return
        anomalies_df = pd.DataFrame(self.anomalies)
        if len(anomalies_df) > 0:
            # Remove duplicates based on timestamp, battery_id, cell_id, anomaly_type
            anomalies_df = anomalies_df.drop_duplicates(
                subset=["timestamp", "battery_id", "cell_id", "anomaly_type"],
                keep="first"
            )
            return anomalies_df.sort_values("timestamp").reset_index(drop=True)
        else:
            return anomalies_df

    def _threshold_based_detection(self, df):
        """Detect anomalies using simple threshold rules."""
        for idx, row in df.iterrows():
            battery_id = row["battery_id"]
            metadata = self.metadata_dict.get(battery_id)

            if metadata is None:
                continue

            # Overvoltage check
            if row["voltage"] > metadata["max_voltage"]:
                self.anomalies.append({
                    "timestamp": row["timestamp"],
                    "battery_id": row["battery_id"],
                    "cell_id": row["cell_id"],
                    "anomaly_type": "overvoltage",
                    "severity": "critical" if row["voltage"] > 4.4 else "warning",
                    "value": round(row["voltage"], 3),
                    "threshold": metadata["max_voltage"],
                    "method": "threshold",
                })

            # Undervoltage check
            if row["voltage"] < metadata["min_voltage"]:
                self.anomalies.append({
                    "timestamp": row["timestamp"],
                    "battery_id": row["battery_id"],
                    "cell_id": row["cell_id"],
                    "anomaly_type": "undervoltage",
                    "severity": "warning",
                    "value": round(row["voltage"], 3),
                    "threshold": metadata["min_voltage"],
                    "method": "threshold",
                })

            # Overtemperature check
            if row["temperature"] > metadata["max_temp"]:
                self.anomalies.append({
                    "timestamp": row["timestamp"],
                    "battery_id": row["battery_id"],
                    "cell_id": row["cell_id"],
                    "anomaly_type": "overtemp",
                    "severity": "critical" if row["temperature"] > 65 else "warning",
                    "value": round(row["temperature"], 2),
                    "threshold": metadata["max_temp"],
                    "method": "threshold",
                })

            # Overcurrent check
            if abs(row["current"]) > 50:
                self.anomalies.append({
                    "timestamp": row["timestamp"],
                    "battery_id": row["battery_id"],
                    "cell_id": row["cell_id"],
                    "anomaly_type": "overcurrent",
                    "severity": "critical" if abs(row["current"]) > 60 else "warning",
                    "value": round(row["current"], 2),
                    "threshold": 50,
                    "method": "threshold",
                })

            # Low SOH check
            if row["soh"] < 85:
                self.anomalies.append({
                    "timestamp": row["timestamp"],
                    "battery_id": row["battery_id"],
                    "cell_id": row["cell_id"],
                    "anomaly_type": "low_soh",
                    "severity": "warning",
                    "value": round(row["soh"], 2),
                    "threshold": 85,
                    "method": "threshold",
                })

    def _zscore_detection(self, df):
        """Detect anomalies using Z-score method."""
        for battery_id in df["battery_id"].unique():
            battery_data = df[df["battery_id"] == battery_id].copy()

            for col in ["voltage", "current", "temperature"]:
                if f"{col}_rolling_mean" not in battery_data.columns:
                    continue

                mean = battery_data[f"{col}_rolling_mean"]
                std = battery_data[f"{col}_rolling_std"]

                # Calculate Z-score (avoid division by zero)
                zscore = np.abs(
                    (battery_data[col] - mean) / (std + 1e-6)
                )

                # Flag high Z-scores
                anomaly_mask = zscore > 3.0

                for idx, is_anomaly in anomaly_mask.items():
                    if is_anomaly:
                        row = battery_data.loc[idx]
                        self.anomalies.append({
                            "timestamp": row["timestamp"],
                            "battery_id": row["battery_id"],
                            "cell_id": row["cell_id"],
                            "anomaly_type": f"{col}_deviation",
                            "severity": "warning",
                            "value": round(row[col], 3),
                            "zscore": round(float(zscore[idx]), 2),
                            "method": "zscore",
                        })

    def _rate_of_change_detection(self, df):
        """Detect anomalies based on rate of change."""
        for battery_id in df["battery_id"].unique():
            for cell_id in df[df["battery_id"] == battery_id]["cell_id"].unique():
                cell_data = df[
                    (df["battery_id"] == battery_id) & (df["cell_id"] == cell_id)
                ].sort_values("timestamp").copy()

                for col in ["voltage", "current", "temperature", "soc"]:
                    if col not in cell_data.columns:
                        continue

                    # Calculate rate of change per minute
                    cell_data["time_diff"] = cell_data["timestamp"].diff().dt.total_seconds() / 60
                    cell_data[f"{col}_diff"] = cell_data[col].diff()
                    cell_data[f"{col}_rate"] = cell_data[f"{col}_diff"] / (cell_data["time_diff"] + 1e-6)

                    # Detect rapid changes
                    if col == "soc":
                        threshold = 5  # 5% per minute
                    elif col == "voltage":
                        threshold = 0.5  # 0.5V per minute
                    elif col == "temperature":
                        threshold = 10  # 10°C per minute
                    else:
                        threshold = 30  # 30A per minute

                    for idx, row in cell_data.iterrows():
                        if abs(row.get(f"{col}_rate", 0)) > threshold:
                            self.anomalies.append({
                                "timestamp": row["timestamp"],
                                "battery_id": battery_id,
                                "cell_id": cell_id,
                                "anomaly_type": f"{col}_rapid_change",
                                "severity": "warning",
                                "value": round(row[col], 3),
                                "rate": round(row[f"{col}_rate"], 2),
                                "method": "rate_of_change",
                            })

    def _state_imbalance_detection(self, df):
        """Detect cell-to-cell imbalances."""
        for battery_id in df["battery_id"].unique():
            battery_data = df[df["battery_id"] == battery_id]

            # Group by timestamp
            for timestamp in battery_data["timestamp"].unique():
                timestamp_data = battery_data[battery_data["timestamp"] == timestamp]

                # Check voltage imbalance
                voltage_std = timestamp_data["voltage"].std()
                voltage_mean = timestamp_data["voltage"].mean()

                if voltage_std > 0.1:  # > 0.1V imbalance
                    for idx, row in timestamp_data.iterrows():
                        if row["voltage"] < voltage_mean - 0.15 or row["voltage"] > voltage_mean + 0.15:
                            self.anomalies.append({
                                "timestamp": timestamp,
                                "battery_id": battery_id,
                                "cell_id": row["cell_id"],
                                "anomaly_type": "cell_imbalance",
                                "severity": "warning",
                                "value": round(row["voltage"], 3),
                                "pack_mean": round(voltage_mean, 3),
                                "method": "imbalance",
                            })


if __name__ == "__main__":
    from generators import TelemetryDataGenerator, MetadataGenerator
    from processing import DataProcessor

    # Generate test data
    meta_gen = MetadataGenerator()
    metadata_df = meta_gen.generate_metadata(num_batteries=5)

    tel_gen = TelemetryDataGenerator(seed=42)
    telemetry_df = tel_gen.generate_dataset(
        num_batteries=5,
        cells_per_battery=8,
        hours=6,
        anomaly_rate=0.15
    )

    # Process and detect
    processor = DataProcessor(metadata_df)
    processed_df = processor.process_telemetry(telemetry_df)

    detector = AnomalyDetector(metadata_df)
    anomalies_df = detector.detect_anomalies(processed_df)

    print(f"Detected {len(anomalies_df)} anomalies")
    print(anomalies_df.head(20))
    print(f"\nAnomaly types: {anomalies_df['anomaly_type'].unique()}")
