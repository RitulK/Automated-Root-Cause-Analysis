"""
Battery metadata generator with realistic specifications.
"""

import pandas as pd
import numpy as np


class MetadataGenerator:
    """Generates battery metadata and specifications."""

    MANUFACTURERS = ["LG Chem", "Samsung SDI", "CATL", "BYD", "Tesla"]
    CHEMISTRIES = ["Li-ion", "LFP", "NMC", "NCA"]

    def __init__(self):
        """Initialize metadata generator."""
        pass

    def generate_metadata(self, num_batteries=5):
        """
        Generate battery metadata.

        Args:
            num_batteries: Number of battery packs to generate metadata for

        Returns:
            DataFrame with battery metadata
        """
        data = []

        for battery_id in range(1, num_batteries + 1):
            # Randomly select battery specs
            Chemistry = np.random.choice(self.CHEMISTRIES)
            manufacturer = np.random.choice(self.MANUFACTURERS)
            
            # Set nominal voltage based on chemistry
            if Chemistry == "LFP":
                nominal_voltage = 3.2
                max_voltage = 3.65
                min_voltage = 2.5
            else:  # Li-ion, NMC, NCA variants
                nominal_voltage = 3.7
                max_voltage = 4.2
                min_voltage = 3.0

            # Generate capacity
            capacity_ah = np.random.choice([50, 75, 100, 120])
            
            # Number of cells
            num_cells = np.random.choice([8, 10, 12, 14, 16])

            data.append({
                "battery_id": f"BAT_{battery_id:03d}",
                "manufacturer": manufacturer,
                "chemistry": Chemistry,
                "capacity_ah": capacity_ah,
                "nominal_voltage": nominal_voltage,
                "max_voltage": max_voltage,
                "min_voltage": min_voltage,
                "max_temp": 60,
                "num_cells": num_cells,
            })

        return pd.DataFrame(data)


if __name__ == "__main__":
    generator = MetadataGenerator()
    df = generator.generate_metadata(num_batteries=5)

    print(f"Generated metadata for {len(df)} batteries")
    print(df)
