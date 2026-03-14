"""
Configuration settings for the Battery Failure Analysis System.
"""

import os
from datetime import datetime

# Project paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "reports")
LOG_DIR = os.path.join(PROJECT_ROOT, "logs")

# Create directories if they don't exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# Dataset generation settings
DATASET_CONFIG = {
    "num_batteries": 5,
    "cells_per_battery": 12,
    "simulation_hours": 24,
    "anomaly_rate": 0.12,
    "random_seed": 42,
}

# Data preprocessing settings
PROCESSING_CONFIG = {
    "rolling_window": 12,  # 5 min intervals * 12 = 60 min window
}

# Anomaly detection settings
ANOMALY_CONFIG = {
    "voltage_spike_threshold": 4.2,
    "temperature_spike_threshold": 55,
    "overcurrent_threshold": 50,
    "soc_drop_threshold": 10,
    "zscore_threshold": 3.0,
}

# LM Studio API settings
LLM_CONFIG = {
    "api_endpoint": "http://127.0.0.1:1234/v1/chat/completions",
    "timeout": 300,
    "temperature": 0.3,
    "max_tokens": 2000,
    "enabled": True,  # Set to False if LM Studio is not available
}

# Report generation settings
REPORT_CONFIG = {
    "output_dir": OUTPUT_DIR,
    "generate_pdf": True,
    "generate_charts": True,
}

# Logging settings
LOGGING_CONFIG = {
    "level": "INFO",
    "log_file": os.path.join(LOG_DIR, f"battery_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
}

# File paths
TELEMETRY_CSV = os.path.join(DATA_DIR, "telemetry_data.csv")
ERROR_LOG_CSV = os.path.join(DATA_DIR, "bms_error_logs.csv")
METADATA_CSV = os.path.join(DATA_DIR, "battery_metadata.csv")
