# Setup Instructions

Complete step-by-step guide to set up and run the Battery Failure Analysis System.

## System Requirements

- **OS**: Windows, macOS, or Linux
- **Python**: 3.8 or higher
- **RAM**: 4GB minimum (8GB recommended)
- **Disk Space**: 1GB for code and data
- **Optional**: LM Studio for LLM features (requires GPU or 4GB+ RAM)

## Installation Steps

### Step 1: Clone/Download the Project

```bash
# Navigate to your projects directory
cd /Users/mac/Downloads/Projects

# The project should already be at:
# /Users/mac/Downloads/Projects/Automated-Root-Cause-Analysis
```

### Step 2: Create a Virtual Environment

```bash
# Navigate to project directory
cd Automated-Root-Cause-Analysis

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
# venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install required packages
pip install -r requirements.txt
```

### Step 4: Verify Installation

```bash
# Test imports
python -c "import pandas; import numpy; import matplotlib; print('✓ Core packages installed')"

# Check project structure
ls -la  # or 'dir' on Windows
```

## Configuration

### Edit Configuration File

Open `config/__init__.py` and adjust settings as needed:

```python
# Dataset generation
DATASET_CONFIG = {
    "num_batteries": 5,           # Usually 5
    "cells_per_battery": 12,      # Usually 8-16
    "simulation_hours": 24,       # 24 for full day, 6 for testing
    "anomaly_rate": 0.12,         # 0.12 = 12% anomalies
    "random_seed": 42,            # For reproducibility
}

# LLM configuration
LLM_CONFIG = {
    "api_endpoint": "http://localhost:1234/v1/chat/completions",
    "enabled": True,  # Set to False if LM Studio not available
    # ... other settings
}
```

### Recommended Starting Configuration

For **testing** (fast, small output):
```python
DATASET_CONFIG = {
    "num_batteries": 2,
    "cells_per_battery": 8,
    "simulation_hours": 6,
    "anomaly_rate": 0.15,
}
LLM_CONFIG["enabled"] = False
```

For **full analysis** (comprehensive):
```python
DATASET_CONFIG = {
    "num_batteries": 5,
    "cells_per_battery": 12,
    "simulation_hours": 24,
    "anomaly_rate": 0.12,
}
LLM_CONFIG["enabled"] = True
```

## Running the System

### Option 1: Full Pipeline (Recommended)

```bash
# Run the complete analysis
python main.py
```

Expected output:
```
╔════════════════════════════════════════════════════════════════════════════╗
║                 AUTOMATED BATTERY FAILURE ROOT-CAUSE ANALYSIS SYSTEM        ║
╚════════════════════════════════════════════════════════════════════════════╝

================================================================================
STEP 1: GENERATING SYNTHETIC DATASETS
================================================================================
Generating battery metadata...
✓ Metadata saved: data/battery_metadata.csv (5 batteries)
Generating telemetry data...
✓ Telemetry saved: data/telemetry_data.csv (17280 records)
Generating error logs...
✓ Error logs saved: data/bms_error_logs.csv (87 errors)

[... more output ...]

================================================================================
EXECUTION COMPLETED
================================================================================
Total execution time: 45.23 seconds
Reports generated: 5
Output directory: /path/to/reports/
✓ System completed successfully!
```

### Option 2: Step-by-Step in Python

Create a test script `test_system.py`:

```python
from generators import TelemetryDataGenerator, MetadataGenerator
from processing import DataProcessor
from anomaly_detection import AnomalyDetector
from utils.event_summarizer import EventSummarizer

# Generate data
print("1. Generating datasets...")
meta_gen = MetadataGenerator()
metadata_df = meta_gen.generate_metadata(num_batteries=3)

tel_gen = TelemetryDataGenerator(seed=42)
telemetry_df = tel_gen.generate_dataset(num_batteries=3, hours=12)

print(f"   - Generated {len(telemetry_df)} telemetry records")

# Process data
print("\n2. Processing data...")
processor = DataProcessor(metadata_df)
processed_df = processor.process_telemetry(telemetry_df)

# Detect anomalies
print("\n3. Detecting anomalies...")
detector = AnomalyDetector(metadata_df)
anomalies_df = detector.detect_anomalies(processed_df)

print(f"   - Found {len(anomalies_df)} anomalies")

# Summarize
print("\n4. Summarizing events...")
summarizer = EventSummarizer()
summaries = summarizer.summarize_events(anomalies_df, metadata_df)

for battery_id, summary in summaries.items():
    print(f"\n   Battery {battery_id}:")
    print(f"   - Severity: {summary['severity_assessment']}")
    print(f"   - Events: {summary['event_count']}")
    for event in summary['events']:
        print(f"     • {event}")

print("\n✓ Complete!")
```

Run with:
```bash
python test_system.py
```

### Option 3: Interactive Jupyter Notebook

```bash
# Install Jupyter
pip install jupyter

# Create notebook
jupyter notebook

# Create cells:
# Cell 1: Imports
from generators import *
from processing import *
from anomaly_detection import *

# Cell 2: Generate data
...

# Cell 3: Analyze
...
```

## Using LM Studio for AI Analysis

### Step 1: Install LM Studio

1. Download from: https://lmstudio.ai/
2. Install on your machine
3. Launch the application

### Step 2: Download a Model

1. In LM Studio, go to "Search Models"
2. Search for: "Mistral 7B" or "Neural Chat 7B"
3. Click "Download"
4. Wait for download to complete

### Step 3: Start the API Server

1. In LM Studio, go to "Local Server"
2. Select the model from dropdown
3. Click "Start Server"
4. You should see: "Server is running on port 1234"

### Step 4: Enable in Configuration

```python
# In config/__init__.py:
LLM_CONFIG["enabled"] = True
LLM_CONFIG["api_endpoint"] = "http://localhost:1234/v1/chat/completions"
```

### Step 5: Run the System

```bash
python main.py
```

The system will now include AI-generated root cause analysis in the reports.

## Output Files

After execution, check these locations:

### Data Files
```
data/
├── telemetry_data.csv          # Generated telemetry data
├── bms_error_logs.csv          # Generated error logs
└── battery_metadata.csv        # Battery specifications
```

### Reports
```
reports/
├── root_cause_report_BAT_001_20240314_120000.pdf    # PDF reports
├── root_cause_report_BAT_002_20240314_120015.pdf
├── analysis_summary_20240314_120000.json            # Summary JSON
├── BAT_001_voltage_chart.png                        # Visualization charts
├── BAT_001_temperature_chart.png
└── BAT_001_current_chart.png
```

### Logs
```
logs/
└── battery_analysis_20240314_120000.log    # Execution logs
```

## Interpreting Results

### Report Structure

Each PDF report contains:

1. **Executive Summary**
   - Battery specifications
   - Severity level (GREEN/YELLOW/RED)
   - Number of affected cells
   - Analysis timestamp

2. **Detected Events**
   - Human-readable event descriptions
   - Specific parameter values
   - Occurrence counts

3. **Anomaly Breakdown**
   - Table showing each anomaly type and frequency

4. **Visualizations**
   - Voltage vs. Time chart
   - Temperature vs. Time chart
   - Current vs. Time chart
   - Red X markers show detected anomalies

5. **Root Cause Analysis** (if LLM enabled)
   - AI-generated explanation
   - Contributing factors
   - Recommended actions

### JSON Summary

The `analysis_summary_*.json` file contains machine-readable results:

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
        "overtemp": 8,
        "voltag_rapid_change": 5
      }
    },
    "llm_analysis": true
  }
}
```

## Troubleshooting

### Problem: ImportError - No module named 'pandas'

**Solution:**
```bash
pip install pandas numpy matplotlib reportlab requests scikit-learn
```

### Problem: Connection refused at localhost:1234

**Solution:**
- LM Studio is not running
- Port 1234 is blocked
- LM Studio using different port

**Fix:**
```python
# In config/__init__.py:
LLM_CONFIG["enabled"] = False  # Disable LLM features
```

### Problem: "No such file or directory: data/telemetry_data.csv"

**Solution:**
- Data generation failed
- Check logs in `logs/` directory
- Ensure sufficient disk space
- Try with reduced `DATASET_CONFIG` in config

### Problem: Out of memory

**Solution:**
Reduce dataset size in `config/__init__.py`:
```python
DATASET_CONFIG = {
    "num_batteries": 2,
    "cells_per_battery": 4,
    "simulation_hours": 6,
    "anomaly_rate": 0.10,
}
```

### Problem: Reports not generated

**Solution:**
1. Ensure `reportlab` is installed: `pip install reportlab`
2. Check write permissions in `reports/` directory
3. Check `logs/` for error messages
4. System will generate text reports if PDF fails

## Advanced Usage

### Custom Anomaly Detection

Create `custom_detector.py`:

```python
from anomaly_detection import AnomalyDetector

class CustomDetector(AnomalyDetector):
    def detect_anomalies(self, telemetry_df):
        # Add custom detection logic
        pass
```

### Batch Processing Multiple Configurations

```bash
# Run with different configurations
for anomaly_rate in 0.05 0.10 0.15 0.20; do
    sed -i "s/anomaly_rate\": 0\.[0-9]*/anomaly_rate\": $anomaly_rate/" config/__init__.py
    python main.py
done
```

### Export for External Analysis

```python
import json

# After running main.py, extract data:
summaries = json.load(open('reports/analysis_summary_*.json'))

# Use for further analysis
for battery_id, data in summaries.items():
    print(f"{battery_id}: {data['analysis']['severity']}")
```

## Performance Benchmarks

On a typical laptop (2020 MacBook Pro, 16GB RAM, M1):

| Configuration | Time | Memory | Storage | Notes |
|---|---|---|---|---|
| 2 batteries, 8 cells, 6 hours | 15s | 200MB | 10MB | Quick test |
| 5 batteries, 12 cells, 24 hours | 45s | 500MB | 25MB | Standard |
| 10 batteries, 16 cells, 48 hours | 120s | 1.2GB | 50MB | Large analysis |

## Next Steps After Initial Setup

1. **Understand the Data**: Review generated CSV files in `data/`
2. **Check a Report**: Open PDF in `reports/` directory
3. **Review Logs**: Check `logs/` for system details
4. **Customize Config**: Adjust parameters for your use case
5. **Extend the System**: Add custom detectors or visualizations
6. **Integrate with LLM**: Set up LM Studio for AI analysis

## Getting Help

- Check execution logs in `logs/` directory
- Review this documentation
- Examine README.md for technical details
- Check inline code comments in each module

## Verification Checklist

After setup, verify:
- [ ] Virtual environment activated
- [ ] All packages installed (`pip list`)
- [ ] Project structure intact (run `ls -la`)
- [ ] Configuration file tested
- [ ] Test execution completed without errors
- [ ] Output files generated in `reports/`
- [ ] (Optional) LM Studio running on localhost:1234

You're ready to use the system!
