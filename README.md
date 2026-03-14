# Automated Battery Failure Root-Cause Analysis System

A comprehensive Python-based system for analyzing Battery Management System (BMS) telemetry data, detecting anomalies, and generating human-readable root-cause analysis reports using local LLM integration.

## 🎯 System Overview

The system operates in a six-step pipeline:

```
Data Generation → Data Processing → Anomaly Detection → Event Summarization → LLM Analysis → Report Generation
```

### Key Features

- **Synthetic Dataset Generation**: Creates realistic battery telemetry with injected anomalies
- **Multi-Method Anomaly Detection**: Threshold-based, Z-score, rate-of-change, and imbalance detection
- **Event Summarization**: Converts raw anomalies into structured, human-readable summaries
- **LLM Integration**: Uses local LM Studio for AI-powered root cause analysis
- **Comprehensive Reporting**: Generates PDF reports with visualizations and insights
- **Production-Ready Architecture**: Modular, configurable, and well-documented

## 📁 Project Structure

```
battery_analysis/
├── config/                 # Configuration settings
│   └── __init__.py
├── data/                   # Generated datasets (CSV)
├── generators/             # Dataset generators
│   ├── __init__.py
│   ├── telemetry_generator.py
│   ├── error_log_generator.py
│   └── metadata_generator.py
├── processing/             # Data processing pipeline
│   └── __init__.py
├── anomaly_detection/      # Anomaly detection engine
│   └── __init__.py
├── llm/                    # LM Studio API client
│   └── __init__.py
├── reports/                # Report generation
│   └── __init__.py
├── utils/                  # Utility modules
│   ├── __init__.py
│   └── event_summarizer.py
├── logs/                   # Execution logs
├── main.py                 # Main orchestration script
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── SETUP.md               # Setup instructions
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip or conda package manager

### Installation

1. Clone or download the project:
```bash
cd /Users/mac/Downloads/Projects/Automated-Root-Cause-Analysis
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

### Basic Usage

Run the complete analysis pipeline:

```bash
python main.py
```

This will:
1. Generate synthetic datasets (telemetry, error logs, metadata)
2. Process and preprocess the data
3. Detect anomalies using multiple methods
4. Summarize events into structured summaries
5. Generate PDF reports with charts and analysis

### Output Files

After execution, check the `reports/` directory for:
- `root_cause_report_BAT_XXX_*.pdf` - Detailed PDF reports per battery
- `analysis_summary_*.json` - JSON summary of all analyses
- `BAT_XXX_*.png` - Telemetry visualization charts
- Logs in `logs/` directory

## 🔧 Configuration

Edit `config/__init__.py` to customize:

```python
# Dataset generation
DATASET_CONFIG = {
    "num_batteries": 5,           # Number of battery packs to simulate
    "cells_per_battery": 12,      # Cells per pack
    "simulation_hours": 24,       # Simulation duration
    "anomaly_rate": 0.12,         # Proportion of records with anomalies
    "random_seed": 42,            # Seed for reproducibility
}

# LLM configuration
LLM_CONFIG = {
    "api_endpoint": "http://localhost:1234/v1/chat/completions",
    "timeout": 300,
    "temperature": 0.3,
    "max_tokens": 2000,
    "enabled": True,  # Set to False if LM Studio not available
}

# Report generation
REPORT_CONFIG = {
    "output_dir": OUTPUT_DIR,
    "generate_pdf": True,
    "generate_charts": True,
}
```

## 🧠 System Components

### 1. Synthetic Dataset Generator (`generators/`)

Generates three CSV files:

#### `telemetry_data.csv`
- 10,000+ records of battery telemetry
- Fields: timestamp, battery_id, cell_id, voltage, current, temperature, SOC, SOH, etc.
- Includes injected anomalies: voltage spikes, temperature spikes, current surges, SOC drops

#### `bms_error_logs.csv`
- Error logs correlated with telemetry anomalies
- Error codes: OVERVOLTAGE, UNDERVOLTAGE, OVERTEMP, OVERCURRENT, CELL_IMBALANCE, SENSOR_FAIL
- Severity levels: WARNING, CRITICAL

#### `battery_metadata.csv`
- Specifications for 5 battery packs
- Fields: battery_id, manufacturer, chemistry, capacity_ah, max_voltage, num_cells, etc.

### 2. Data Processing Pipeline (`processing/`)

**DataProcessor class** performs:
- Timestamp parsing and sorting
- Metadata joining
- Rolling statistics computation (mean, std)
- Time-based feature engineering

### 3. Anomaly Detection Engine (`anomaly_detection/`)

**AnomalyDetector class** uses multiple methods:

1. **Threshold-Based Detection**
   - Voltage limits: 3.0V - 4.2V
   - Temperature limits: 20°C - 60°C
   - Current limits: ±50A
   - SOH limits: >85%

2. **Z-Score Detection**
   - Flags deviations >3 standard deviations
   - Applied to voltage, current, temperature

3. **Rate-of-Change Detection**
   - Detects rapid changes in SOC, voltage, temperature
   - Identifies fast charging patterns

4. **State Imbalance Detection**
   - Cell-to-cell voltage imbalance monitoring
   - Flags >0.1V discrepancies

### 4. Event Summarization (`utils/event_summarizer.py`)

**EventSummarizer class** converts anomalies into:
- Human-readable event descriptions
- Severity assessment (GREEN/YELLOW/RED)
- LLM-friendly prompts with complete context

### 5. LLM API Integration (`llm/`)

**LMStudioClient class** provides:
- Connection to local LM Studio instance
- Structured prompts for root-cause analysis
- Response parsing and structuring
- Error handling and timeouts

### 6. Report Generation (`reports/`)

**ReportGenerator class** creates:
- PDF reports with executive summaries
- Telemetry visualization charts (Voltage, Temperature, Current vs. Time)
- Anomaly breakdowns
- AI-generated root cause analysis
- Text-based fallback reports

## 📊 Data Flow

```
Raw BMS Data → Processing → Anomaly Detection → Event Summarization
                                                        ↓
                                                    LLM Analysis
                                                        ↓
                                                 Report Generation
```

## 🤖 LLM Integration (LM Studio)

### Setup LM Studio

1. Download LM Studio from https://lmstudio.ai/
2. Install and launch the application
3. Download a model (recommended: Mistral 7B or similar)
4. Start the local API server (default: http://localhost:1234)

### Using the LLM

The system automatically:
1. Generates detailed analysis prompts based on detected anomalies
2. Sends prompts to the local LLM
3. Parses responses into structured sections:
   - Root Cause Explanation
   - Contributing Factors
   - Failure Progression
   - Recommended Actions
   - Preventive Measures

To disable LLM analysis, set in `config/__init__.py`:
```python
LLM_CONFIG["enabled"] = False
```

## 📈 Anomaly Detection Examples

### Example 1: Overvoltage Event
```
Detected: voltage = 4.35V (exceeds max 4.2V)
Method: Threshold-based
Severity: CRITICAL
Analysis: Cell charging system may be faulty, charger controller malfunction, or BMS calibration error
```

### Example 2: Temperature Spike
```
Detected: temperature = 58°C (exceeds max 60°C)
Method: Threshold-based + Rate-of-change
Severity: WARNING (critical if >65°C)
Analysis: Inadequate cooling, fast charging, internal resistance issue
```

### Example 3: Cell Imbalance
```
Detected: Cell 3 voltage = 3.95V, Cell 8 voltage = 3.65V (diff = 0.30V)
Method: Imbalance detection
Severity: WARNING
Analysis: Potential cell degradation, balancing circuit failure, or measurement error
```

## 🔍 Executing Step-by-Step

You can also run the system components individually:

```python
from generators import TelemetryDataGenerator, MetadataGenerator
from processing import DataProcessor
from anomaly_detection import AnomalyDetector
from utils.event_summarizer import EventSummarizer

# 1. Generate data
meta_gen = MetadataGenerator()
metadata_df = meta_gen.generate_metadata(num_batteries=5)

tel_gen = TelemetryDataGenerator(seed=42)
telemetry_df = tel_gen.generate_dataset(num_batteries=5, hours=24)

# 2. Process data
processor = DataProcessor(metadata_df)
processed_df = processor.process_telemetry(telemetry_df)

# 3. Detect anomalies
detector = AnomalyDetector(metadata_df)
anomalies_df = detector.detect_anomalies(processed_df)

# 4. Summarize events
summarizer = EventSummarizer()
summaries = summarizer.summarize_events(anomalies_df, metadata_df)

# 5. Generate reports
from reports import ReportGenerator
report_gen = ReportGenerator()
for battery_id, summary in summaries.items():
    report_gen.generate_report(battery_id, summary, processed_df, anomalies_df)
```

## 📚 Technical Details

### Anomaly Scoring

Severity assessment considers:
- Number of critical anomalies (overvoltage: 30 pts, overtemp: 25 pts, overcurrent: 20 pts)
- Percentage of affected cells (>50%: 25 pts)
- Cell imbalance frequency (>5 events: 15 pts)

**Scoring:**
- Score >= 60: RED (critical)
- Score >= 30: YELLOW (warning)
- Score < 30: GREEN (normal)

### Rolling Statistics

Default 12-sample rolling window (60 minutes with 5-minute intervals):
- Used for Z-score anomaly detection
- Helps identify deviations from local trends
- Adaptive to changing operational patterns

### Dataset Characteristics

- **Batteries**: 5 packs with different manufacturers and chemistries
- **Cells per battery**: 8-16 cells
- **Time range**: 24 hours simulation
- **Sampling**: 5-minute intervals = 288 records per cell per battery
- **Total records**: ~288 × 12 × 5 = 17,280 telemetry records
- **Anomaly rate**: ~12% of records contain anomalies

## ⚙️ Optional Features and Extensions

### 1. Isolation Forest Anomaly Detection
```python
from sklearn.ensemble import IsolationForest

iso_forest = IsolationForest(contamination=0.1, random_state=42)
anomaly_scores = iso_forest.fit_predict(processed_df[['voltage', 'current', 'temperature']])
```

### 2. Advanced Visualization Dashboard
```bash
pip install streamlit plotly
# Create streamlit app for interactive analysis
```

### 3. Battery Failure Probability Scoring
Use anomaly frequency and severity to estimate failure probability over time.

### 4. RAG (Retrieval-Augmented Generation)
Integrate battery documentation and error code manuals for enhanced LLM context.

### 5. Vector Database Integration
Store battery diagnostics and use semantic search for similar failure patterns.

## 🐛 Troubleshooting

### Issue: "LM Studio connection failed"
**Solution**: 
- Ensure LM Studio is running and accessible at `http://localhost:1234`
- Check firewall settings
- Set `LLM_CONFIG["enabled"] = False` in config to skip LLM analysis

### Issue: "reportlab not found"
**Solution**:
```bash
pip install reportlab
```
System will generate text reports if reportlab is unavailable.

### Issue: "High memory usage during dataset generation"
**Solution**:
- Reduce `num_batteries` or `cells_per_battery` in config
- Reduce `simulation_hours` for shorter simulation

### Issue: "pandas DataFrame is empty"
**Solution**:
- Check CSV files in `data/` directory
- Verify dataset generation completed successfully
- Check config settings for reasonable parameters

## 📋 Module Reference

### `generators/telemetry_generator.py`
- `TelemetryDataGenerator.generate_dataset()` - Generate telemetry with anomalies

### `generators/error_log_generator.py`
- `ErrorLogGenerator.generate_errors_from_telemetry()` - Generate correlated error logs

### `processing/__init__.py`
- `DataProcessor.process_telemetry()` - Full preprocessing pipeline

### `anomaly_detection/__init__.py`
- `AnomalyDetector.detect_anomalies()` - Multi-method anomaly detection

### `utils/event_summarizer.py`
- `EventSummarizer.summarize_events()` - Create event summaries
- `EventSummarizer.generate_prompt_for_llm()` - Create LLM prompts

### `llm/__init__.py`
- `LMStudioClient.analyze_battery_failure()` - Send request to LLM
- `LMStudioClient.extract_structured_analysis()` - Parse LLM response

### `reports/__init__.py`
- `ReportGenerator.generate_report()` - Generate PDF reports

## 📝 License

This project is provided as-is for educational and research purposes.

## 🤝 Contributing

To extend or modify the system:

1. Create new detector classes in `anomaly_detection/`
2. Add visualization functions in `reports/`
3. Extend configuration in `config/__init__.py`
4. Update documentation accordingly

## 📧 Support

For issues or questions, check:
- Execution logs in `logs/` directory
- Output JSON summaries in `reports/`
- Console output during execution

## ✨ Future Enhancements

- Real-time streaming data support
- Database backend for telemetry storage
- Web-based dashboard interface
- Multi-model LLM support
- Predictive maintenance scoring
- Cloud deployment options
- Integration with BMS hardware APIs
