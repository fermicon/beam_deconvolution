# Solar Drift Scan Beam Deconvolution

Hierarchical Bayesian pipeline for recovering antenna beam width from solar drift scans.

## Overview

This project implements a data infrastructure and analysis pipeline for solar drift scan observations. The goal is to recover antenna beam parameters using hierarchical Bayesian methods applied to total power measurements as the sun drifts across the antenna beam.

## Project Structure

```
beam_deconvolution/
├── solar_drift_data.py              # Core Python module
├── solar_drift_data_infrastructure.ipynb  # Google Colab notebook
├── test_infrastructure.py           # Automated test suite
├── example_manifest.json            # Example scan manifest
├── DATA_INFRASTRUCTURE_GUIDE.md     # Comprehensive documentation
├── VERIFICATION_RESULTS.md          # Test results and verification
└── README.md                        # This file
```

## Quick Start

### Google Colab (Recommended)

1. Upload `solar_drift_data_infrastructure.ipynb` to Google Colab
2. Run cells in order to install dependencies and load functions
3. Upload your manifest JSON and .dat files when prompted
4. View scan summaries and statistics

### Python Script

```python
from pathlib import Path
from solar_drift_data import Site, ScanMeta, load_scan

# Define observing site
site = Site(lat_deg=40.63000, lon_deg=22.95806, height_m=65.0)

# Create scan metadata
meta = ScanMeta(
    scan_id="scan_001",
    file_path=Path("data/50_30_20_Gain_10_MHz.dat"),
    start_utc="2025-06-18T09:15:00Z",
    end_utc="2025-06-18T09:20:00Z",
    rf_gain=50.0,
    if_gain=30.0,
    bb_gain=20.0
)

# Load scan
scan = load_scan(meta)
print(f"Loaded {len(scan.raw)} samples at {scan.fs_hz:.2f} Hz")
```

## Features

### Data Infrastructure (Subtask 1) ✓

- **Data Classes**: Site, ScanMeta, ScanData, CalMeta
- **Binary Loading**: Read float32 .dat files
- **Time Axis Construction**: ISO 8601 timestamp parsing
- **Filename Parsing**: Extract gain settings from filenames
- **Manifest Support**: JSON format for scan metadata
- **Summarization**: Generate scan statistics

### Future Subtasks

- **Calibration**: Convert raw power to temperature units
- **RFI Mitigation**: Identify and flag interference
- **Solar Position**: Calculate sun position for each scan
- **Beam Fitting**: Hierarchical Bayesian parameter recovery

## Data Format

### Binary Data Files (.dat)

Raw binary files containing float32 values (little-endian):
- Total power measurements
- Integrated over bandwidth (default 10 MHz)
- Contiguous 1D array, no headers

Filename convention: `RF_IF_BB_Gain_BW_MHz.dat`

Example: `50_30_20_Gain_10_MHz.dat`

### Manifest File (JSON)

```json
[
  {
    "scan_id": "scan_001",
    "file_path": "data/50_30_20_Gain_10_MHz.dat",
    "start_utc": "2025-06-18T09:15:00Z",
    "end_utc": "2025-06-18T09:20:00Z",
    "rf_gain": 50.0,
    "if_gain": 30.0,
    "bb_gain": 20.0,
    "bw_mhz": 10.0,
    "notes": "Clear sky conditions"
  }
]
```

## Installation

```bash
pip install numpy astropy
```

## Testing

Run the automated test suite:

```bash
python test_infrastructure.py
```

All 12 tests should pass:
- Site class and astropy conversion
- Filename parser with various patterns
- Binary file loading and validation
- Time axis construction
- Complete scan loading
- Summarization utilities
- Full workflow integration

## Documentation

- **DATA_INFRASTRUCTURE_GUIDE.md**: Comprehensive user guide with examples
- **VERIFICATION_RESULTS.md**: Test results and validation
- **Docstrings**: All functions include detailed documentation

## Site Information

Default test site coordinates (Thessaloniki, Greece region):
- Latitude: 40.63000°
- Longitude: 22.95806°
- Height: 65.0 m

## Status

**Subtask 1**: Data Infrastructure and Ingestion ✓ Complete

- All required data classes implemented
- All required functions implemented
- Comprehensive testing completed
- Full documentation provided
- Google Colab notebook ready
- Standalone module ready

## Contributing

This project is part of a solar radio astronomy beam calibration effort.

## License

See project repository for license information.