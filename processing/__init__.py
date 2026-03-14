"""
Data processing pipeline for BMS telemetry data.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


class DataProcessor:
    """Processes and preprocesses BMS telemetry data."""

    def __init__(self, metadata_df):
        """
        Initialize the data processor.

        Args:
            metadata_df: DataFrame containing battery metadata
        """
        self.metadata_df = metadata_df
        self.metadata_dict = {
            row["battery_id"]: row
            for _, row in metadata_df.iterrows()
        }

    def process_telemetry(self, telemetry_df):
        """
        Process raw telemetry data with preprocessing steps.

        Args:
            telemetry_df: Raw telemetry DataFrame

        Returns:
            Processed telemetry DataFrame
        """
        # Make a copy to avoid modifying original
        df = telemetry_df.copy()

        # Ensure timestamp is datetime
        df["timestamp"] = pd.to_datetime(df["timestamp"])

        # Sort by timestamp
        df = df.sort_values("timestamp").reset_index(drop=True)

        # Add battery metadata
        df = self._join_metadata(df)

        # Compute rolling statistics
        df = self._compute_rolling_stats(df)

        # Add time-based features
        df = self._add_time_features(df)

        return df

    def _join_metadata(self, df):
        """Join telemetry data with battery metadata."""
        df = df.merge(
            self.metadata_df,
            on="battery_id",
            how="left"
        )
        return df

    def _compute_rolling_stats(self, df):
        """Compute rolling statistics for anomaly detection."""
        window = 12  # 12 * 5min = 1 hour rolling window

        # Group by battery and cell
        for group_col in ["battery_id", "cell_id"]:
            grouper = df.groupby(group_col)

            for col in ["voltage", "current", "temperature"]:
                if col in df.columns:
                    df[f"{col}_rolling_mean"] = grouper[col].transform(
                        lambda x: x.rolling(window=window, min_periods=1).mean()
                    )
                    df[f"{col}_rolling_std"] = grouper[col].transform(
                        lambda x: x.rolling(window=window, min_periods=1).std()
                    )

        return df

    def _add_time_features(self, df):
        """Add time-based features."""
        df["hour"] = df["timestamp"].dt.hour
        df["day"] = df["timestamp"].dt.day
        df["week"] = df["timestamp"].dt.isocalendar().week
        df["is_charging"] = df["current"] > 5
        df["is_discharging"] = df["current"] < -5

        return df

    def get_battery_info(self, battery_id):
        """Get metadata for a specific battery."""
        return self.metadata_dict.get(battery_id)

    def get_time_range(self, df):
        """Get time range of dataset."""
        return df["timestamp"].min(), df["timestamp"].max()


if __name__ == "__main__":
    from generators import TelemetryDataGenerator, MetadataGenerator

    # Test the processor
    meta_gen = MetadataGenerator()
    metadata_df = meta_gen.generate_metadata(num_batteries=5)

    tel_gen = TelemetryDataGenerator(seed=42)
    telemetry_df = tel_gen.generate_dataset(
        num_batteries=5,
        cells_per_battery=12,
        hours=24
    )

    processor = DataProcessor(metadata_df)
    processed_df = processor.process_telemetry(telemetry_df)

    print(f"Processed {len(processed_df)} records")
    print(processed_df.head())
    print(f"\nColumns: {list(processed_df.columns)}")
