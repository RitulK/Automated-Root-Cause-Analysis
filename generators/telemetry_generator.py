"""
Synthetic BMS telemetry data generator with realistic patterns and injected anomalies.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random


class TelemetryDataGenerator:
    """Generates realistic BMS telemetry data with injected anomalies."""

    def __init__(self, seed=42):
        """
        Initialize the telemetry generator.

        Args:
            seed: Random seed for reproducibility
        """
        self.seed = seed
        np.random.seed(seed)
        random.seed(seed)

    def generate_dataset(
        self,
        num_batteries=5,
        cells_per_battery=12,
        hours=24,
        anomaly_rate=0.15,
    ):
        """
        Generate comprehensive telemetry dataset.

        Args:
            num_batteries: Number of battery packs to simulate
            cells_per_battery: Number of cells per battery
            hours: Duration of simulation in hours
            anomaly_rate: Proportion of records with anomalies (0-1)

        Returns:
            DataFrame with telemetry data
        """
        data = []
        
        # Generate timesteps (5-minute intervals)
        start_time = datetime.now() - timedelta(hours=hours)
        num_records = int((hours * 60) / 5)
        
        timestamps = [
            start_time + timedelta(minutes=5 * i) 
            for i in range(num_records)
        ]

        for battery_id in range(1, num_batteries + 1):
            for cell_id in range(1, cells_per_battery + 1):
                # Initialize cell state
                soc = 80.0  # Start at 80% SOC
                soh = 95.0  # Start at 95% SOH
                temp_drift = 0.0
                
                for timestamp in timestamps:
                    # Normal behavior
                    voltage = self._normal_voltage(cell_id)
                    current = self._normal_current()
                    temperature = self._normal_temperature() + temp_drift
                    internal_resistance = np.random.normal(5.0, 1.0)
                    
                    # SOC change based on current
                    soc = max(0, min(100, soc - (current / 100.0) * (5.0 / 60.0)))
                    
                    # SOH degrades slightly over time
                    soh = max(80, soh - 0.00001)
                    
                    # Ambient temperature variation
                    ambient_temp = 25 + 10 * np.sin(
                        (timestamp.hour / 24.0) * 2 * np.pi
                    ) + np.random.normal(0, 2.0)
                    
                    # Power calculation
                    power = voltage * current
                    
                    # Charge cycle estimation
                    charge_cycle = int(battery_id * 100 + (100 - soh) * 5)
                    
                    # Inject anomalies
                    is_anomaly = np.random.random() < anomaly_rate
                    
                    if is_anomaly:
                        anomaly_type = np.random.choice(
                            ["voltage_spike", "temp_spike", "current_surge", "soc_drop"],
                            p=[0.3, 0.3, 0.25, 0.15]
                        )
                        
                        if anomaly_type == "voltage_spike":
                            voltage = np.random.uniform(4.25, 4.5)
                        elif anomaly_type == "temp_spike":
                            temperature = np.random.uniform(55, 70)
                            temp_drift += 5
                        elif anomaly_type == "current_surge":
                            current = np.random.uniform(45, 55)
                        elif anomaly_type == "soc_drop":
                            soc = max(0, soc - np.random.uniform(5, 15))
                    
                    # Reset drift over time
                    temp_drift = max(0, temp_drift - 0.1)
                    
                    data.append({
                        "timestamp": timestamp,
                        "battery_id": f"BAT_{battery_id:03d}",
                        "cell_id": cell_id,
                        "voltage": round(voltage, 3),
                        "current": round(current, 2),
                        "temperature": round(temperature, 2),
                        "soc": round(soc, 2),
                        "soh": round(soh, 2),
                        "internal_resistance": round(internal_resistance, 3),
                        "charge_cycle": charge_cycle,
                        "power": round(power, 2),
                        "ambient_temp": round(ambient_temp, 2),
                    })

        df = pd.DataFrame(data)
        return df.sort_values(["battery_id", "cell_id", "timestamp"]).reset_index(drop=True)

    def _normal_voltage(self, cell_id):
        """Generate normal voltage within safe range."""
        base = 3.7
        noise = np.random.normal(0, 0.05)
        return np.clip(base + noise, 3.0, 4.15)

    def _normal_current(self):
        """Generate normal current within safe range."""
        return np.random.normal(0, 10.0)

    def _normal_temperature(self):
        """Generate normal temperature within safe range."""
        return np.random.normal(30, 5.0)


if __name__ == "__main__":
    generator = TelemetryDataGenerator(seed=42)
    df = generator.generate_dataset(
        num_batteries=5,
        cells_per_battery=12,
        hours=24,
        anomaly_rate=0.12
    )
    
    print(f"Generated {len(df)} telemetry records")
    print(df.head())
    print(f"\nDataset shape: {df.shape}")
    print(f"Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
