# Quick Reference Guide

## Getting Started (5 Minutes)

### 1. Install and Setup
```bash
cd Automated-Root-Cause-Analysis
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Run the System
```bash
python main.py
```

### 3. Check Results
```bash
open reports/  # On macOS
# or
explorer reports\  # On Windows
# or
nautilus reports/  # On Linux
```

## Common Tasks

### Run with Different Configuration

#### Quick Test (5 minutes)
```python
# Edit config/__init__.py
DATASET_CONFIG = {
    "num_batteries": 2,
    "cells_per_battery": 8,
    "simulation_hours": 6,
    "anomaly_rate": 0.15,
    "random_seed": 42,
}
LLM_CONFIG["enabled"] = False  # Skip LLM
```

#### Full Analysis (45 minutes)
```python
# Edit config/__init__.py
DATASET_CONFIG = {
    "num_batteries": 5,
    "cells_per_battery": 12,
    "simulation_hours": 24,
    "anomaly_rate": 0.12,
    "random_seed": 42,
}
LLM_CONFIG["enabled"] = True  # Include LLM
```

### Generate Only Specific Components

```python
# Just generate data
from generators import *

meta_gen = MetadataGenerator()
metadata_df = meta_gen.generate_metadata()
metadata_df.to_csv("battery_metadata.csv", index=False)

tel_gen = TelemetryDataGenerator()
telemetry_df = tel_gen.generate_dataset()
telemetry_df.to_csv("telemetry_data.csv", index=False)


# Just detect anomalies
from processing import DataProcessor
from anomaly_detection import AnomalyDetector
import pandas as pd

telemetry_df = pd.read_csv("telemetry_data.csv")
metadata_df = pd.read_csv("battery_metadata.csv")

processor = DataProcessor(metadata_df)
processed_df = processor.process_telemetry(telemetry_df)

detector = AnomalyDetector(metadata_df)
anomalies_df = detector.detect_anomalies(processed_df)

print(f"Found {len(anomalies_df)} anomalies")
```

### Custom Anomaly Threshold

```python
# Edit config/__init__.py to change thresholds
ANOMALY_CONFIG = {
    "voltage_spike_threshold": 4.3,  # Instead of 4.2
    "temperature_spike_threshold": 50,  # Instead of 55
    "overcurrent_threshold": 60,  # Instead of 50
    "soc_drop_threshold": 15,  # Instead of 10
    "zscore_threshold": 2.5,  # Instead of 3.0
}
```

### Filter Results by Severity

```python
import pandas as pd
import json

# Load analysis summary
with open("reports/analysis_summary_*.json") as f:
    summary = json.load(f)

# Get critical batteries
critical = [b for b, s in summary.items() 
            if s['analysis']['severity'] == 'RED']

print(f"Critical batteries: {critical}")
```

### Analyze Specific Battery

```python
import pandas as pd

# Load data
telemetry_df = pd.read_csv("data/telemetry_data.csv")
metadata_df = pd.read_csv("data/battery_metadata.csv")

# Filter for one battery
battery_data = telemetry_df[telemetry_df['battery_id'] == 'BAT_001']

# Get metadata
battery_info = metadata_df[metadata_df['battery_id'] == 'BAT_001'].iloc[0]

print(f"Battery: {battery_info.to_dict()}")
print(f"Telemetry records: {len(battery_data)}")
print(f"Max voltage: {battery_data['voltage'].max()}")
print(f"Max temperature: {battery_data['temperature'].max()}")
```

## Code Examples

### Example 1: Custom Detector

```python
from anomaly_detection import AnomalyDetector
import numpy as np

class CustomDetector(AnomalyDetector):
    def _custom_soc_drop_detection(self, df):
        """Detect rapid SOC drops"""
        for battery_id in df['battery_id'].unique():
            battery_data = df[df['battery_id'] == battery_id].copy()
            
            battery_data['soc_diff'] = battery_data.groupby('cell_id')['soc'].diff()
            
            drops = battery_data[battery_data['soc_diff'] < -10]  # 10% drop
            
            for idx, row in drops.iterrows():
                self.anomalies.append({
                    'timestamp': row['timestamp'],
                    'battery_id': battery_id,
                    'cell_id': row['cell_id'],
                    'anomaly_type': 'soc_rapid_drop',
                    'severity': 'warning',
                    'value': row['soc_diff'],
                    'method': 'custom',
                })

# Use custom detector
detector = CustomDetector(metadata_df)
anomalies_df = detector.detect_anomalies(processed_df)
```

### Example 2: Visualization

```python
import matplotlib.pyplot as plt
import pandas as pd

# Load data
telemetry = pd.read_csv("data/telemetry_data.csv")
anomalies = pd.read_csv("reports/detected_anomalies.csv")

# Filter battery
battery_data = telemetry[telemetry['battery_id'] == 'BAT_001']
battery_anomalies = anomalies[anomalies['battery_id'] == 'BAT_001']

# Plot
fig, axes = plt.subplots(3, 1, figsize=(12, 10))

# Voltage
axes[0].plot(battery_data['timestamp'], battery_data['voltage'], alpha=0.7)
overvolt = battery_anomalies[battery_anomalies['anomaly_type'] == 'overvoltage']
axes[0].scatter(overvolt['timestamp'], overvolt['value'], color='red', s=100, marker='x')
axes[0].set_ylabel('Voltage (V)')
axes[0].set_title('BAT_001: Telemetry Analysis')
axes[0].grid()

# Temperature
axes[1].plot(battery_data['timestamp'], battery_data['temperature'], alpha=0.7)
overtemp = battery_anomalies[battery_anomalies['anomaly_type'] == 'overtemp']
axes[1].scatter(overtemp['timestamp'], overtemp['value'], color='red', s=100, marker='x')
axes[1].set_ylabel('Temperature (°C)')
axes[1].grid()

# Current
axes[2].plot(battery_data['timestamp'], battery_data['current'], alpha=0.7)
axes[2].set_ylabel('Current (A)')
axes[2].set_xlabel('Time')
axes[2].grid()

plt.tight_layout()
plt.savefig('battery_analysis.png', dpi=150)
plt.show()
```

### Example 3: Data Export

```python
import pandas as pd
import json

# Load all data
telemetry = pd.read_csv("data/telemetry_data.csv")
metadata = pd.read_csv("data/battery_metadata.csv")

# Create summary statistics
summary = {}

for battery_id in metadata['battery_id'].unique():
    bat_data = telemetry[telemetry['battery_id'] == battery_id]
    
    summary[battery_id] = {
        'num_records': len(bat_data),
        'voltage': {
            'min': float(bat_data['voltage'].min()),
            'max': float(bat_data['voltage'].max()),
            'mean': float(bat_data['voltage'].mean()),
        },
        'temperature': {
            'min': float(bat_data['temperature'].min()),
            'max': float(bat_data['temperature'].max()),
            'mean': float(bat_data['temperature'].mean()),
        },
        'soc': {
            'min': float(bat_data['soc'].min()),
            'max': float(bat_data['soc'].max()),
            'mean': float(bat_data['soc'].mean()),
        },
    }

# Export
with open('battery_summary.json', 'w') as f:
    json.dump(summary, f, indent=2)

print("Summary exported to battery_summary.json")
```

### Example 4: Batch Processing

```python
import subprocess
import os
from datetime import datetime

configurations = [
    {"anomaly_rate": 0.05, "simulation_hours": 12},
    {"anomaly_rate": 0.10, "simulation_hours": 24},
    {"anomaly_rate": 0.15, "simulation_hours": 48},
]

for config in configurations:
    print(f"\nRunning with config: {config}")
    
    # Update config
    with open("config/__init__.py", "r") as f:
        content = f.read()
    
    # Replace values (simple approach)
    content = content.replace(
        'f"anomaly_rate": {DATASET_CONFIG["anomaly_rate"]}',
        f'f"anomaly_rate": {config["anomaly_rate"]}'
    )
    
    # Run main.py
    result = subprocess.run(["python", "main.py"], capture_output=True)
    
    print(f"Completed at {datetime.now().strftime('%H:%M:%S')}")
    
    # Check output
    if result.returncode == 0:
        print("✓ Success")
    else:
        print("✗ Failed")
        print(result.stderr.decode())
```

## Troubleshooting Commands

```bash
# Check Python version
python --version

# Verify packages
pip list | grep -E "pandas|numpy|matplotlib"

# Test imports
python -c "from generators import *; from processing import *; print('✓ Imports OK')"

# Check file permissions
ls -la data/
ls -la reports/

# View logs
tail -f logs/battery_analysis_*.log

# Clean up old reports
rm -rf reports/*.pdf reports/*.png

# Check disk space
df -h .

# Monitor memory during execution
top  # macOS/Linux
# or
taskmgr  # Windows
```

## Performance Optimization

### For Large Datasets

```python
# In config/__init__.py - Reduce dataset
DATASET_CONFIG = {
    "num_batteries": 3,
    "cells_per_battery": 6,
    "simulation_hours": 12,
    "anomaly_rate": 0.10,
}

# In main.py - Process in chunks
def process_in_chunks(df, chunk_size=1000):
    for i in range(0, len(df), chunk_size):
        yield df.iloc[i:i+chunk_size]
```

### Disable Unnecessary Features

```python
# In config/__init__.py
REPORT_CONFIG = {
    "generate_pdf": False,  # Skip PDF generation
    "generate_charts": False,  # Skip charts
}

LLM_CONFIG["enabled"] = False  # Skip LLM
```

### Parallel Processing

```bash
# Run multiple analyses in parallel
python -c "from generators import *; MetadataGenerator().generate_metadata(5)" &
python -c "from generators import *; TelemetryDataGenerator().generate_dataset()" &
python -c "from generators import *; ErrorLogGenerator().generate_errors_from_telemetry()" &

wait  # Wait for all to complete
```

## Common Errors and Solutions

| Error | Cause | Solution |
|-------|-------|----------|
| `ModuleNotFoundError: No module named 'pandas'` | Package not installed | `pip install pandas` |
| `ConnectionRefusedError` at localhost:1234 | LM Studio not running | Start LM Studio or disable in config |
| `FileNotFoundError: telemetry_data.csv` | Data not generated | Run `python main.py` first |
| `MemoryError` | Dataset too large | Reduce `num_batteries` or `simulation_hours` |
| `Permission denied: reports/` | Directory not writable | Check file permissions or create directory |

## File Formats

### CSV Files

**telemetry_data.csv**:
```
timestamp,battery_id,cell_id,voltage,current,temperature,soc,soh,internal_resistance,charge_cycle,power,ambient_temp
2024-03-14 00:00:00,BAT_001,1,3.742,0.5,30.2,80.0,95.0,5.1,100,1.87,25.1
```

**battery_metadata.csv**:
```
battery_id,manufacturer,chemistry,capacity_ah,nominal_voltage,max_voltage,min_voltage,max_temp,num_cells
BAT_001,LG Chem,Li-ion,100,3.7,4.2,3.0,60,12
```

### JSON Summary Format

```json
{
  "BAT_001": {
    "battery_info": {
      "id": "BAT_001",
      "manufacturer": "LG Chem",
      "chemistry": "Li-ion",
      "capacity_ah": 100,
      "num_cells": 12
    },
    "analysis": {
      "affected_cells": 3,
      "affected_cells_percentage": 25.0,
      "total_anomalies": 47,
      "severity": "YELLOW",
      "anomaly_types": {
        "overvoltage": 12,
        "overtemp": 8
      }
    }
  }
}
```

## Command Reference

| Command | Function |
|---------|----------|
| `python main.py` | Run full analysis |
| `python -c "from generators import *; ..."` | Run individual component |
| `python -m pytest` | Run tests (if configured) |
| `pip install -r requirements.txt --upgrade` | Upgrade packages |
| `python -m pip show pandas` | Check package version |

## Environment Variables

```bash
# Set custom output directory
export BATTERY_REPORTS_DIR=/path/to/reports

# Set logging level
export LOG_LEVEL=DEBUG

# Disable LLM (set to 0)
export ENABLE_LLM=0
```

## Performance Tips

1. **Use SSD** - Faster file I/O
2. **Close other apps** - More available RAM
3. **Small dataset first** - Test with 2 batteries
4. **Disable charts** - Saves time
5. **Use recent Python** - Better performance

## Next Steps

- [ ] Run the system once
- [ ] Review the generated reports
- [ ] Check the JSON summary
- [ ] Modify a configuration parameter
- [ ] Re-run to see changes
- [ ] Integrate LM Studio for AI analysis
- [ ] Extend with custom detectors
- [ ] Deploy to your environment
