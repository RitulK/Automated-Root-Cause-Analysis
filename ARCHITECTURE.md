# Architecture and Design Documentation

## System Architecture

The Battery Failure Root-Cause Analysis System follows a modular, pipeline-based architecture:

```
┌─────────────────────────────────────────────────────────────────────┐
│                         DATA GENERATION                             │
│  ┌─────────────────┬─────────────────┬──────────────────┐           │
│  │  Telemetry      │   Error Logs    │  Metadata        │           │
│  │  Generator      │   Generator     │  Generator       │           │
│  └────────┬────────┴────────┬────────┴────────┬─────────┘           │
│           │                 │                 │                     │
│           └─────────────────┼─────────────────┘                     │
│                             ▼                                       │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────┐
│                      DATA PROCESSING                                │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ • Parse timestamps                                          │   │
│  │ • Join metadata                                             │   │
│  │ • Compute rolling statistics                               │   │
│  │ • Add time-based features                                  │   │
│  └────────┬────────────────────────────────────────────────────┘   │
│           │                                                         │
│           ▼                                                         │
│  Processed DataFrame with features                                 │
└──────────────┬───────────────────────────────────────────────────────┘
               │
               ▼
┌────────────────────────────────────────────────────────────────────┐
│                   ANOMALY DETECTION                               │
│  ┌──────────────┬────────────────┬───────────┬─────────────────┐ │
│  │  Threshold   │  Z-Score       │  Rate of  │  Imbalance      │ │
│  │  Based       │  Analysis      │  Change   │  Detection      │ │
│  └──────┬───────┴────────┬───────┴─────┬─────┴────────┬────────┘ │
│         │                │             │              │          │
│         └────────────────┼─────────────┼──────────────┘          │
│                          ▼                                        │
│              Anomalies DataFrame                                  │
└──────────────┬───────────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                  EVENT SUMMARIZATION                           │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ • Aggregate anomalies by battery                          │ │
│  │ • Generate event descriptions                            │ │
│  │ • Assess severity (GREEN/YELLOW/RED)                     │ │
│  │ • Create LLM prompts                                     │ │
│  └────────┬───────────────────────────────────────────────────┘ │
│           │                                                     │
│           ▼                                                     │
│  Battery Summaries with events                                 │
└──────────────┬───────────────────────────────────────────────┬──┘
               │                                               │
               ▼                                               ▼
    ┌─────────────────────────────┐              ┌──────────────────┐
    │    LLM SERVER (LM STUDIO)    │              │  REPORT GENERATOR│
    │ • Receive prompt            │              │   • Charts       │
    │ • Analyze                   │              │   • PDF reports  │
    │ • Return analysis           │              │   • Summaries    │
    └────────╱────────────────────┘              └────┬─────────────┘
             │                                        │
             └────────────┬─────────────────────────┬─┘
                          │                         │
                          ▼                         ▼
                    ┌──────────────────────────────────────┐
                    │     OUTPUT FILES                     │
                    │ • PDF reports                        │
                    │ • JSON summaries                     │
                    │ • Visualizations                    │
                    │ • Logs                             │
                    └──────────────────────────────────────┘
```

## Module Interactions

### DataProcessor ↔ AnomalyDetector
```
DataProcessor
  │
  ├─ Joins metadata from MetadataGenerator
  ├─ Computes rolling statistics
  └─ Passes processed data → AnomalyDetector
     │
     └─ AnomalyDetector detects anomalies across 4 methods
        └─ Returns anomalies DataFrame
```

### EventSummarizer ↔ LMStudioClient
```
EventSummarizer
  │
  ├─ Receives anomalies DataFrame
  ├─ Creates battery summaries with contexts
  ├─ Generates detailed LLM prompts
  │
  └─ Prompt → LMStudioClient
     │
     ├─ Sends to local LM Studio instance
     ├─ Parses structured response
     └─ Returns analysis to EventSummarizer
```

### ReportGenerator ↔ All Modules
```
ReportGenerator receives:
  ├─ battery_summary (from EventSummarizer)
  ├─ telemetry_df (from DataProcessor)
  ├─ anomalies_df (from AnomalyDetector)
  └─ llm_analysis (from LMStudioClient)
     │
     ├─ Generates visualizations
     ├─ Structures content
     └─ Creates PDF report
```

## Data Flow Details

### Stage 1: Data Generation
```
TelemetryDataGenerator:
  Input: Configuration (num_batteries, cells, hours, anomaly_rate)
  Process:
    - Create timestamp sequence (5-min intervals)
    - For each battery and cell:
      - Generate normal patterns (voltage, current, temp)
      - Compute derived values (power, SOC, SOH)
      - Inject anomalies (12% of records)
  Output: DataFrame (~17K rows × 12 columns)

ErrorLogGenerator:
  Input: Telemetry DataFrame
  Process:
    - Identify anomalies from telemetry
    - Create correlated error logs
    - Add spontaneous errors
  Output: DataFrame (~100 rows × 8 columns)

MetadataGenerator:
  Input: Configuration
  Process:
    - Generate battery specifications
    - Randomly select from manufacturer/chemistry options
  Output: DataFrame (5 rows × 9 columns)
```

### Stage 2: Data Processing
```
DataProcessor:
  Input: Raw telemetry DataFrame + Metadata
  Process:
    1. Parse timestamps to datetime
    2. Sort by battery, cell, timestamp
    3. Merge with metadata (left join)
    4. Compute rolling mean/std (12-sample window):
       - voltage_rolling_mean
       - voltage_rolling_std
       - current_rolling_mean
       - ... (6 features total)
    5. Add time features:
       - hour, day, week
       - is_charging (current > 5A)
       - is_discharging (current < -5A)
  Output: Enhanced DataFrame (~17K rows × 24 columns)
```

### Stage 3: Anomaly Detection
```
AnomalyDetector.detect_anomalies():
  
  Method 1: Threshold-Based
    - Check each measurement against limits
    - voltage < min or > max
    - temperature > threshold
    - current > |threshold|
    - soh < minimum
  
  Method 2: Z-Score
    - For each battery/cell group:
      - Calculate Z = |value - rolling_mean| / rolling_std
      - Flag if Z > 3.0
  
  Method 3: Rate-of-Change
    - For each cell:
      - Calculate time derivatives
      - Flag if rate > threshold
  
  Method 4: Imbalance Detection
    - For each timestamp and battery:
      - Compare cell voltages
      - Flag if imbalance > 0.15V
  
  Output: DataFrame (anomalies × 9 columns)
```

### Stage 4: Event Summarization
```
EventSummarizer:
  Input: Anomalies DataFrame + Metadata
  
  Process:
    1. Group anomalies by battery
    2. Count anomalies by type
    3. Generate event descriptions:
       - "Voltage spike to 4.35V (12 occurrences)"
       - "Temperature spike to 52C (8 occurrences)"
    4. Calculate affected cells percentage
    5. Assess severity:
       - RED: score >= 60
       - YELLOW: score >= 30
       - GREEN: score < 30
    6. Create LLM prompt with:
       - Battery info
       - Max limits
       - Detected events
       - Analysis requirements
  
  Output: Dict[battery_id→summary]
```

### Stage 5: LLM Analysis (Optional)
```
LMStudioClient:
  Input: Prompt from EventSummarizer
  
  Process:
    1. Format request (OpenAI-compatible format)
    2. Send to local LM Studio API
    3. Handle response/error
    4. Parse response sections:
       - Root cause explanation
       - Contributing factors
       - Failure progression
       - Recommended actions
       - Preventive measures
  
  Output: Dict with analysis or error
```

### Stage 6: Report Generation
```
ReportGenerator:
  Input: Summary + Telemetry + Anomalies + (Optional) LLM Analysis
  
  Process:
    1. Generate three charts:
       - Voltage vs. Time
       - Temperature vs. Time
       - Current vs. Time
    2. Mark anomalies on charts
    3. Create PDF with:
       - Executive summary
       - Detected events
       - Anomaly table
       - Embedded charts
       - LLM analysis (if available)
  
  Output: PDF file
```

## Design Patterns

### 1. Pipeline Pattern
Each stage consumes output from previous stage:
```
Data → Process → Detect → Summarize → Report
```

### 2. Strategy Pattern (Anomaly Detection)
Multiple detection strategies used in parallel:
```
AnomalyDetector:
  - _threshold_based_detection()
  - _zscore_detection()
  - _rate_of_change_detection()
  - _state_imbalance_detection()
```

### 3. Factory Pattern (Data Generation)
Generators create appropriate datasets:
```
TelemetryDataGenerator → telemetry_df
ErrorLogGenerator → error_logs_df
MetadataGenerator → metadata_df
```

### 4. Adapter Pattern (LLM Integration)
LMStudioClient adapts LLM API to system format:
```
LM Studio API → LMStudioClient → Structured analysis
```

## Configuration Hierarchy

```
config/__init__.py
├─ DATASET_CONFIG
│  ├─ num_batteries
│  ├─ cells_per_battery
│  ├─ simulation_hours
│  ├─ anomaly_rate
│  └─ random_seed
│
├─ PROCESSING_CONFIG
│  └─ rolling_window
│
├─ ANOMALY_CONFIG
│  ├─ voltage_spike_threshold
│  ├─ temperature_spike_threshold
│  ├─ overcurrent_threshold
│  ├─ soc_drop_threshold
│  └─ zscore_threshold
│
├─ LLM_CONFIG
│  ├─ api_endpoint
│  ├─ timeout
│  ├─ temperature
│  ├─ max_tokens
│  └─ enabled
│
├─ REPORT_CONFIG
│  ├─ output_dir
│  ├─ generate_pdf
│  └─ generate_charts
│
└─ LOGGING_CONFIG
   ├─ level
   └─ log_file
```

## Extension Points

### 1. Add New Anomaly Detection Method
```python
# In anomaly_detection/__init__.py
class AnomalyDetector:
    def _isolation_forest_detection(self, df):
        """New detection method using Isolation Forest"""
        from sklearn.ensemble import IsolationForest
        # Implementation
```

### 2. Add Custom Visualization
```python
# In reports/__init__.py
class ReportGenerator:
    def _generate_custom_chart(self, data):
        """Generate SOH degradation chart"""
        # Implementation
```

### 3. Add New EventType
```python
# In utils/event_summarizer.py
def _create_battery_summary():
    if "custom_anomaly" in anomaly_counts:
        events.append(f"Custom event detected: {count} times")
```

## Error Handling Strategy

```
Main Error Categories:
├─ Data Errors
│  ├─ FileNotFoundError → Log + Continue
│  ├─ DataFrameEmpty → Log + Skip battery
│  └─ InvalidData → Log + Skip record
│
├─ Processing Errors
│  ├─ ComputationError → Log + Use default
│  ├─ OutOfMemory → Log + Fail gracefully
│  └─ NumericalError → Log + Skip feature
│
├─ LLM Errors
│  ├─ ConnectionError → Log + Continue without analysis
│  ├─ TimeoutError → Log + Retry or skip
│  └─ InvalidResponse → Log + Parse fallback
│
└─ Report Errors
   ├─ PDFGenerationError → Generate text report
   ├─ ChartError → Skip visualization
   └─ WriteError → Log + Continue
```

## Performance Considerations

### Memory Usage
- Telemetry DF: ~17K rows × 24 cols = 10MB
- Anomalies DF: ~500 rows × 9 cols = 0.5MB
- Rolling statistics: multiplies columns by 2
- Charts in memory: ~10MB each

### Time Complexity
```
Data Generation: O(n_batteries × n_cells × n_timesteps)
Processing: O(n_records × n_columns)
Anomaly Detection: O(n_records × n_methods)
Summarization: O(n_batteries × n_anomalies)
Report Generation: O(n_batteries × n_charts)
```

### Optimization Strategies
1. Use groupby() for vectorized operations
2. Avoid nested loops (use vectorized anomaly detection)
3. Cache rolling statistics
4. Parallelize chart generation
5. Stream data if dataset too large

## Testing Strategy

```
Unit Tests:
├─ TelemetryDataGenerator.test_output_shape()
├─ AnomalyDetector.test_threshold_detection()
├─ EventSummarizer.test_severity_scoring()
└─ ReportGenerator.test_pdf_creation()

Integration Tests:
├─ Full pipeline with small dataset
├─ Data consistency checks
├─ Output validation
└─ Error handling verification

Performance Tests:
├─ Time benchmarks
├─ Memory profiling
└─ Scalability tests
```

## Security Considerations

- No credentials stored in code
- API endpoint configurable
- Input validation for file paths
- Safe DataFrame operations
- Logging without sensitive data
- Read-only data acquisition

## Future Architecture Improvements

1. **Streaming Support**
   - Process data in chunks
   - Update reports incrementally

2. **Database Backend**
   - Store telemetry in time-series DB
   - Query historical data

3. **Distributed Processing**
   - Parallelize anomaly detection
   - Use Dask for large datasets

4. **API Service**
   - REST API for system access
   - WebSocket for real-time updates

5. **Caching Layer**
   - Cache processed results
   - Avoid recomputation
