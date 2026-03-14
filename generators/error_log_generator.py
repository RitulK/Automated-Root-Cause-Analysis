"""
BMS error log generator that correlates with telemetry anomalies.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random


class ErrorLogGenerator:
    """Generates BMS error logs correlated with telemetry anomalies."""

    ERROR_CODES = {
        "BMS_ERR_OVERVOLTAGE": "Voltage exceeds maximum threshold",
        "BMS_ERR_UNDERVOLTAGE": "Voltage below minimum threshold",
        "BMS_ERR_OVERTEMP": "Temperature exceeds maximum threshold",
        "BMS_ERR_OVERCURRENT": "Current exceeds maximum threshold",
        "BMS_ERR_CELL_IMBALANCE": "Significant voltage imbalance between cells",
        "BMS_ERR_SENSOR_FAIL": "Sensor malfunction detected",
    }

    SEVERITY_LEVELS = ["WARNING", "CRITICAL"]

    def __init__(self, seed=42):
        """Initialize error log generator."""
        self.seed = seed
        np.random.seed(seed)
        random.seed(seed)

    def generate_errors_from_telemetry(self, telemetry_df, error_rate=0.08):
        """
        Generate error logs correlated with telemetry anomalies.

        Args:
            telemetry_df: DataFrame containing telemetry data
            error_rate: Proportion of anomalies that generate error logs

        Returns:
            DataFrame with error logs
        """
        errors = []

        # Identify anomalies in telemetry
        anomalies = self._identify_anomalies(telemetry_df)

        # Generate errors from anomalies
        for _, anomaly in anomalies.iterrows():
            if np.random.random() < error_rate:
                error = self._create_error_from_anomaly(anomaly, telemetry_df)
                if error:
                    errors.append(error)

        # Add random spontaneous errors
        num_spontaneous = int(len(anomalies) * 0.05)
        for _ in range(num_spontaneous):
            random_anomaly = anomalies.sample(1).iloc[0]
            error = self._create_spontaneous_error(random_anomaly)
            if error:
                errors.append(error)

        df_errors = pd.DataFrame(errors)
        return df_errors.sort_values("timestamp").reset_index(drop=True)

    def _identify_anomalies(self, telemetry_df):
        """Identify anomalies in telemetry data."""
        anomalies = []

        # Overvoltage detection
        overvoltage = telemetry_df[telemetry_df["voltage"] > 4.2]
        for _, row in overvoltage.iterrows():
            anomalies.append({
                "timestamp": row["timestamp"],
                "battery_id": row["battery_id"],
                "cell_id": row["cell_id"],
                "anomaly_type": "overvoltage",
                "voltage": row["voltage"],
                "temperature": row["temperature"],
                "current": row["current"],
            })

        # Overtemperature detection
        overtemp = telemetry_df[telemetry_df["temperature"] > 55]
        for _, row in overtemp.iterrows():
            anomalies.append({
                "timestamp": row["timestamp"],
                "battery_id": row["battery_id"],
                "cell_id": row["cell_id"],
                "anomaly_type": "overtemp",
                "voltage": row["voltage"],
                "temperature": row["temperature"],
                "current": row["current"],
            })

        # Overcurrent detection
        overcurrent = telemetry_df[telemetry_df["current"].abs() > 40]
        for _, row in overcurrent.iterrows():
            anomalies.append({
                "timestamp": row["timestamp"],
                "battery_id": row["battery_id"],
                "cell_id": row["cell_id"],
                "anomaly_type": "overcurrent",
                "voltage": row["voltage"],
                "temperature": row["temperature"],
                "current": row["current"],
            })

        return pd.DataFrame(anomalies) if anomalies else pd.DataFrame()

    def _create_error_from_anomaly(self, anomaly, telemetry_df):
        """Create an error log entry from an anomaly."""
        anomaly_type = anomaly["anomaly_type"]

        if anomaly_type == "overvoltage":
            error_code = "BMS_ERR_OVERVOLTAGE"
            severity = "CRITICAL" if anomaly["voltage"] > 4.4 else "WARNING"
        elif anomaly_type == "overtemp":
            error_code = "BMS_ERR_OVERTEMP"
            severity = "CRITICAL" if anomaly["temperature"] > 60 else "WARNING"
        elif anomaly_type == "overcurrent":
            error_code = "BMS_ERR_OVERCURRENT"
            severity = "CRITICAL" if abs(anomaly["current"]) > 50 else "WARNING"
        else:
            return None

        return {
            "timestamp": anomaly["timestamp"],
            "battery_id": anomaly["battery_id"],
            "cell_id": int(anomaly["cell_id"]),
            "error_code": error_code,
            "severity": severity,
            "error_description": self.ERROR_CODES[error_code],
            "voltage_at_error": round(anomaly["voltage"], 3),
            "temp_at_error": round(anomaly["temperature"], 2),
            "current_at_error": round(anomaly["current"], 2),
        }

    def _create_spontaneous_error(self, sample_anomaly):
        """Create a spontaneous error not directly from telemetry."""
        error_code = np.random.choice(
            list(self.ERROR_CODES.keys()),
            p=[0.3, 0.1, 0.25, 0.15, 0.15, 0.05]
        )

        severity = np.random.choice(
            self.SEVERITY_LEVELS,
            p=[0.6, 0.4]
        )

        offset_hours = np.random.randint(-12, 12)
        timestamp = sample_anomaly["timestamp"] + timedelta(hours=offset_hours)

        return {
            "timestamp": timestamp,
            "battery_id": sample_anomaly["battery_id"],
            "cell_id": int(sample_anomaly["cell_id"]),
            "error_code": error_code,
            "severity": severity,
            "error_description": self.ERROR_CODES[error_code],
            "voltage_at_error": round(np.random.uniform(3.0, 4.3), 3),
            "temp_at_error": round(np.random.uniform(20, 65), 2),
            "current_at_error": round(np.random.uniform(-50, 50), 2),
        }


if __name__ == "__main__":
    # For testing
    from telemetry_generator import TelemetryDataGenerator

    tel_gen = TelemetryDataGenerator(seed=42)
    telemetry_df = tel_gen.generate_dataset()

    error_gen = ErrorLogGenerator(seed=42)
    errors_df = error_gen.generate_errors_from_telemetry(telemetry_df)

    print(f"Generated {len(errors_df)} error logs")
    print(errors_df.head())
