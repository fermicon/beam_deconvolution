# Solar Drift Scan Data Infrastructure Guide

## Overview

This guide explains the data infrastructure for loading and organizing solar drift scan data files for beam width recovery analysis using hierarchical Bayesian methods.

The infrastructure provides:
- Structured data classes for sites, scan metadata, and scan data
- Binary data file loading (.dat files with float32 values)
- Time axis construction from ISO 8601 timestamps
- Filename parsing for gain settings
- Data summarization utilities

## Table of Contents

1. [Quick Start](#quick-start)
2. [Data Classes](#data-classes)
3. [File Format](#file-format)
4. [Manifest Format](#manifest-format)
5. [Usage Examples](#usage-examples)
6. [Google Colab Usage](#google-colab-usage)
7. [API Reference](#api-reference)

---

## Quick Start

### Google Colab (Recommended for Quick Testing)

1. Upload `solar_drift_data_infrastructure.ipynb` to Google Colab
2. Run the cells in order
3. Upload your manifest JSON file when prompted
4. Upload your .dat binary data files when prompted
5. View the loaded scan summaries and statistics

### Python Script Usage

```python
from pathlib import Path
from solar_drift_data import Site, ScanMeta, load_scan, summarize_scans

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
    bb_gain=20.0,
    bw_mhz=10.0,
    notes="Clear sky conditions"
)

# Load scan data
scan = load_scan(meta)

# Access data
print(f"Samples: {len(scan.raw)}")
print(f"Sampling rate: {scan.fs_hz:.3f} Hz")
print(f"Duration: {scan.t_s[-1]:.2f} seconds")
```

---

## Data Classes

### Site

Represents the observing site location.

```python
@dataclass(frozen=True)
class Site:
    lat_deg: float      # Latitude in degrees
    lon_deg: float      # Longitude in degrees
    height_m: float     # Height above sea level in meters

    def to_astropy(self) -> EarthLocation:
        """Convert to astropy EarthLocation object"""
```

**Example:**
```python
site = Site(lat_deg=40.63000, lon_deg=22.95806, height_m=65.0)
earth_loc = site.to_astropy()
```

### ScanMeta

Metadata for a single solar drift scan.

```python
@dataclass(frozen=True)
class ScanMeta:
    scan_id: str                    # Unique identifier
    file_path: Path                 # Path to .dat file
    start_utc: str                  # ISO 8601 start time
    end_utc: str                    # ISO 8601 end time
    rf_gain: Optional[float] = None # RF gain setting
    if_gain: Optional[float] = None # IF gain setting
    bb_gain: Optional[float] = None # Baseband gain setting
    bw_mhz: float = 10.0           # Bandwidth in MHz
    notes: str = ""                 # Operator remarks
```

**Example:**
```python
meta = ScanMeta(
    scan_id="scan_001",
    file_path=Path("data/50_30_20_Gain_10_MHz.dat"),
    start_utc="2025-06-18T09:15:00Z",
    end_utc="2025-06-18T09:20:00Z",
    rf_gain=50.0,
    if_gain=30.0,
    bb_gain=20.0
)
```

### ScanData

Complete scan data including raw measurements and computed time axis.

```python
@dataclass(frozen=True)
class ScanData:
    meta: ScanMeta                    # Scan metadata
    raw: NDArray[np.float32]         # Raw power values
    t_s: NDArray[np.float64]         # Time in seconds from start
    mask: NDArray[np.bool_]          # Sample validity mask
    fs_hz: float                      # Sampling rate in Hz
```

### CalMeta

Calibration metadata for matching to scans.

```python
@dataclass(frozen=True)
class CalMeta:
    settings_key: str               # Identifier for matching
    p_hot: float                    # Mean power on hot load
    p_cold: float                   # Mean power on cold sky
    t_hot_k: float = 290.0         # Hot load temperature (K)
    t_cold_k: float = 10.0         # Cold sky temperature (K)
```

---

## File Format

### Binary Data Files (.dat)

- **Format**: Raw binary, little-endian float32
- **Structure**: Contiguous 1D array, no headers
- **Content**: Total power measurements integrated over bandwidth
- **Naming Convention**: `RF_IF_BB_Gain_BW_MHz.dat`
  - RF: RF gain value (integer or float)
  - IF: IF gain value (integer or float)
  - BB: Baseband gain value (integer or float)
  - BW: Bandwidth in MHz (integer or float)

**Examples:**
- `50_30_20_Gain_10_MHz.dat` → RF=50, IF=30, BB=20, BW=10 MHz
- `45.5_28_15.2_Gain_20_MHz.dat` → RF=45.5, IF=28, BB=15.2, BW=20 MHz

**Reading in Python:**
```python
import numpy as np
data = np.fromfile("50_30_20_Gain_10_MHz.dat", dtype=np.float32)
```

---

## Manifest Format

The scan manifest is a JSON file containing an array of scan metadata objects.

### Required Fields

- `scan_id`: Unique string identifier
- `file_path`: Path to .dat file (relative or absolute)
- `start_utc`: Start time in ISO 8601 format with timezone
- `end_utc`: End time in ISO 8601 format with timezone

### Optional Fields

- `rf_gain`: RF gain (if not provided, parsed from filename)
- `if_gain`: IF gain (if not provided, parsed from filename)
- `bb_gain`: Baseband gain (if not provided, parsed from filename)
- `bw_mhz`: Bandwidth in MHz (defaults to 10.0)
- `notes`: Operator remarks or additional information

### Example Manifest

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
  },
  {
    "scan_id": "scan_002",
    "file_path": "data/45_28_18_Gain_10_MHz.dat",
    "start_utc": "2025-06-18T10:30:00Z",
    "end_utc": "2025-06-18T10:35:00Z",
    "rf_gain": null,
    "if_gain": null,
    "bb_gain": null,
    "bw_mhz": 10.0,
    "notes": "Gains parsed from filename"
  }
]
```

---

## Usage Examples

### Example 1: Loading a Single Scan

```python
from pathlib import Path
from solar_drift_data import ScanMeta, load_scan

# Create metadata
meta = ScanMeta(
    scan_id="test_scan",
    file_path=Path("data/50_30_20_Gain_10_MHz.dat"),
    start_utc="2025-06-18T09:15:00Z",
    end_utc="2025-06-18T09:20:00Z",
    rf_gain=50.0,
    if_gain=30.0,
    bb_gain=20.0
)

# Load scan
scan = load_scan(meta)

# Access data
print(f"Loaded {len(scan.raw)} samples")
print(f"Sampling rate: {scan.fs_hz:.3f} Hz")
print(f"Duration: {scan.t_s[-1]:.2f} seconds")
print(f"Power range: [{scan.raw.min():.2f}, {scan.raw.max():.2f}]")
```

### Example 2: Loading from Manifest

```python
import json
from pathlib import Path
from solar_drift_data import ScanMeta, load_scan, summarize_scans, parse_filename_settings

# Load manifest
with open("manifest.json", "r") as f:
    manifest_data = json.load(f)

# Parse manifest into ScanMeta objects
scan_metas = []
for entry in manifest_data:
    file_path = Path(entry['file_path'])

    # Parse filename settings if gains not provided
    filename_settings = parse_filename_settings(file_path)

    meta = ScanMeta(
        scan_id=entry['scan_id'],
        file_path=file_path,
        start_utc=entry['start_utc'],
        end_utc=entry['end_utc'],
        rf_gain=entry.get('rf_gain') or filename_settings.get('rf_gain'),
        if_gain=entry.get('if_gain') or filename_settings.get('if_gain'),
        bb_gain=entry.get('bb_gain') or filename_settings.get('bb_gain'),
        bw_mhz=entry.get('bw_mhz', 10.0),
        notes=entry.get('notes', '')
    )
    scan_metas.append(meta)

# Load all scans
scans = [load_scan(meta) for meta in scan_metas]

# Generate summary
summaries = summarize_scans(scans)
for summary in summaries:
    print(f"{summary['scan_id']}: {summary['N']} samples, "
          f"{summary['fs_hz']:.2f} Hz, {summary['duration_s']:.1f} s")
```

### Example 3: Parsing Filename Settings

```python
from pathlib import Path
from solar_drift_data import parse_filename_settings

# Valid filenames
settings1 = parse_filename_settings(Path("50_30_20_Gain_10_MHz.dat"))
print(settings1)
# Output: {'rf_gain': 50.0, 'if_gain': 30.0, 'bb_gain': 20.0, 'bw_mhz': 10.0}

settings2 = parse_filename_settings(Path("45.5_28_15.2_Gain_20_MHz.dat"))
print(settings2)
# Output: {'rf_gain': 45.5, 'if_gain': 28.0, 'bb_gain': 15.2, 'bw_mhz': 20.0}

# Invalid filename
settings3 = parse_filename_settings(Path("invalid_name.dat"))
print(settings3)
# Output: {}
```

### Example 4: Creating Test Data

```python
import numpy as np
from pathlib import Path

# Create a simple test data file
test_data = np.random.randn(6000).astype(np.float32) + 100.0
test_data.tofile("test_scan.dat")

# Create corresponding metadata
from solar_drift_data import ScanMeta, load_scan

meta = ScanMeta(
    scan_id="test",
    file_path=Path("test_scan.dat"),
    start_utc="2025-06-18T12:00:00Z",
    end_utc="2025-06-18T12:05:00Z"  # 5 minutes = 300 seconds
)

# Load and verify
scan = load_scan(meta)
print(f"Expected sampling rate: {6000/300:.2f} Hz")
print(f"Computed sampling rate: {scan.fs_hz:.2f} Hz")
```

---

## Google Colab Usage

### Step-by-Step Guide

1. **Upload Notebook**
   - Upload `solar_drift_data_infrastructure.ipynb` to Google Colab
   - Or open directly from GitHub/Drive

2. **Run Setup Cells**
   - Install astropy (if needed)
   - Import required libraries
   - Define data classes and functions

3. **Initialize Site**
   ```python
   site = Site(lat_deg=40.63000, lon_deg=22.95806, height_m=65.0)
   ```

4. **Upload Manifest**
   - Run the upload cell
   - Select your manifest JSON file
   - Manifest is automatically parsed

5. **Upload Data Files**
   - Run the data upload cell
   - Select all .dat files
   - Files are saved to temporary directory

6. **Load and Analyze**
   - Run the loading cells
   - View scan summaries
   - Examine statistics

### Colab-Specific Features

The Colab notebook includes:
- Automatic file upload widgets
- Pretty-printed summaries
- Statistical analysis
- Error reporting
- Filename parser testing

---

## API Reference

### Functions

#### `parse_filename_settings(path: Path) -> Dict[str, float]`

Extract gain and bandwidth settings from filename.

**Parameters:**
- `path`: Path object to the data file

**Returns:**
- Dictionary with keys `'rf_gain'`, `'if_gain'`, `'bb_gain'`, `'bw_mhz'`
- Empty dictionary if pattern does not match

---

#### `load_float32_dat(file_path: Path) -> NDArray[np.float32]`

Load binary .dat file containing float32 values.

**Parameters:**
- `file_path`: Path to the binary data file

**Returns:**
- 1D numpy array of float32 values

**Raises:**
- `FileNotFoundError`: If file does not exist
- `ValueError`: If file is not 1D or contains fewer than 10 samples

---

#### `infer_time_axis(meta: ScanMeta, n: int) -> Tuple[NDArray[np.float64], float]`

Construct time axis from scan start/end times and sample count.

**Parameters:**
- `meta`: ScanMeta instance containing start_utc and end_utc
- `n`: Number of samples in the scan

**Returns:**
- Tuple of `(time_array, sampling_rate)` where:
  - `time_array`: 1D array of times in seconds from scan start
  - `sampling_rate`: Sampling rate in Hz

**Raises:**
- `ValueError`: If duration is not positive or if timestamps are invalid

---

#### `load_scan(meta: ScanMeta) -> ScanData`

Load complete scan data from metadata specification.

**Parameters:**
- `meta`: ScanMeta instance with file path and timing information

**Returns:**
- ScanData instance with loaded raw data, time axis, and mask

**Raises:**
- `FileNotFoundError`: If data file does not exist
- `ValueError`: If data file is invalid or timing is inconsistent

---

#### `summarize_scans(scans: List[ScanData]) -> List[Dict]`

Generate summary statistics for a list of scans.

**Parameters:**
- `scans`: List of ScanData instances

**Returns:**
- List of dictionaries containing:
  - `scan_id`: Scan identifier
  - `file_path`: Path to data file as string
  - `N`: Number of samples
  - `fs_hz`: Sampling rate in Hz
  - `duration_s`: Total scan duration in seconds

---

## Troubleshooting

### Common Issues

**Issue: "Data file not found"**
- Check that file paths in manifest are correct
- Use absolute paths or ensure relative paths are correct
- In Colab, ensure files are uploaded to the temp directory

**Issue: "Failed to parse timestamps"**
- Ensure timestamps are in ISO 8601 format
- Include timezone (e.g., 'Z' for UTC)
- Format: `YYYY-MM-DDTHH:MM:SSZ`

**Issue: "Non-positive duration"**
- Verify start_utc is before end_utc
- Check for typos in timestamps
- Ensure timezone is correct

**Issue: "Expected 1D array"**
- Verify .dat file is raw binary float32
- Check file hasn't been corrupted
- Ensure no headers or metadata in file

**Issue: "Minimum 10 samples required"**
- Check that data file is not empty or truncated
- Verify file was written correctly
- Check file size: should be 4 * n_samples bytes

---

## Verification Results Template

When running verification, document results as follows:

### Number of Scans Loaded
- Total scans in manifest: X
- Successfully loaded: Y
- Failed to load: Z

### Scan Summaries Table

| Scan ID | N Samples | Fs (Hz) | Duration (s) |
|---------|-----------|---------|--------------|
| scan_001 | 6000 | 20.000 | 300.00 |
| scan_002 | 4500 | 15.000 | 300.00 |

### Parsing Warnings
- List any warnings about filename parsing
- Note any missing gain settings
- Document any unusual configurations

### Load Errors
- List scans that failed to load
- Include error messages
- Suggest remediation steps

### Open Issues
- File format ambiguities encountered
- Edge cases discovered
- Potential improvements identified

---

## Next Steps

After successfully loading data, the typical workflow continues with:

1. **Calibration**: Apply calibration using CalMeta to convert raw power to temperature
2. **RFI Mitigation**: Use mask array to flag and remove interference
3. **Solar Position**: Calculate solar position using site coordinates and time
4. **Beam Fitting**: Apply hierarchical Bayesian model to recover beam parameters

---

## Dependencies

- Python 3.8+
- numpy
- astropy
- dataclasses (built-in for Python 3.7+)
- typing (built-in)

Install dependencies:
```bash
pip install numpy astropy
```

---

## License

This code is part of the beam deconvolution project for solar drift scan analysis.

---

## Contact

For questions or issues, please refer to the project repository or contact the development team.
