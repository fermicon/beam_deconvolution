"""
Solar Drift Scan Data Infrastructure

This module provides data structures and utilities for loading and organizing
solar drift scan data files for beam width recovery analysis.

The raw data consists of float32 binary files containing total power measurements
integrated over 10 MHz bandwidth. Files follow a naming convention encoding SDR
gain settings.

Example usage:
    >>> from pathlib import Path
    >>> from solar_drift_data import Site, ScanMeta, load_scan, summarize_scans
    >>>
    >>> # Define observing site
    >>> site = Site(lat_deg=40.63, lon_deg=22.96, height_m=65.0)
    >>>
    >>> # Create scan metadata
    >>> meta = ScanMeta(
    ...     scan_id="scan_001",
    ...     file_path=Path("data/50_30_20_Gain_10_MHz.dat"),
    ...     start_utc="2025-06-18T09:15:00Z",
    ...     end_utc="2025-06-18T09:20:00Z",
    ...     rf_gain=50.0,
    ...     if_gain=30.0,
    ...     bb_gain=20.0
    ... )
    >>>
    >>> # Load scan data
    >>> scan = load_scan(meta)
    >>> print(f"Loaded {len(scan.raw)} samples at {scan.fs_hz:.2f} Hz")
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, List, Tuple

import numpy as np
from numpy.typing import NDArray
from astropy.time import Time
from astropy.coordinates import EarthLocation
import astropy.units as u


@dataclass(frozen=True)
class Site:
    """Observing site location information.

    Attributes:
        lat_deg: Site latitude in degrees
        lon_deg: Site longitude in degrees
        height_m: Site height above sea level in meters
    """
    lat_deg: float
    lon_deg: float
    height_m: float

    def to_astropy(self) -> EarthLocation:
        """Convert site coordinates to an astropy EarthLocation object.

        Returns:
            EarthLocation object representing the site coordinates
        """
        return EarthLocation(
            lat=self.lat_deg * u.deg,
            lon=self.lon_deg * u.deg,
            height=self.height_m * u.m
        )


@dataclass(frozen=True)
class ScanMeta:
    """Metadata for a single solar drift scan.

    Attributes:
        scan_id: Unique string identifier for the scan
        file_path: Path to the .dat binary data file
        start_utc: ISO 8601 format string for scan start time
        end_utc: ISO 8601 format string for scan end time
        rf_gain: RF gain setting (optional)
        if_gain: IF gain setting (optional)
        bb_gain: Baseband gain setting (optional)
        bw_mhz: Bandwidth in MHz (defaults to 10.0)
        notes: Operator remarks or additional information
    """
    scan_id: str
    file_path: Path
    start_utc: str
    end_utc: str
    rf_gain: Optional[float] = None
    if_gain: Optional[float] = None
    bb_gain: Optional[float] = None
    bw_mhz: float = 10.0
    notes: str = ""


@dataclass(frozen=True)
class ScanData:
    """Complete scan data including metadata, raw measurements, and time axis.

    Attributes:
        meta: ScanMeta instance with scan metadata
        raw: 1D numpy array of float32 raw power values
        t_s: 1D numpy array of float64 time in seconds from scan start
        mask: Boolean numpy array (True means keep sample)
        fs_hz: Inferred sampling rate in Hz
    """
    meta: ScanMeta
    raw: NDArray[np.float32]
    t_s: NDArray[np.float64]
    mask: NDArray[np.bool_]
    fs_hz: float


@dataclass(frozen=True)
class CalMeta:
    """Calibration metadata for matching to scans.

    Attributes:
        settings_key: String identifier for matching calibration to scans
        p_hot: Mean power on hot load
        p_cold: Mean power on cold sky
        t_hot_k: Hot load temperature in Kelvin (defaults to 290.0)
        t_cold_k: Cold sky temperature in Kelvin (defaults to 10.0)
    """
    settings_key: str
    p_hot: float
    p_cold: float
    t_hot_k: float = 290.0
    t_cold_k: float = 10.0


def parse_filename_settings(path: Path) -> Dict[str, float]:
    """Extract gain and bandwidth settings from filename.

    Expects filenames matching the pattern: RF_IF_BB_Gain_BW_MHz.dat
    where RF, IF, BB, and BW are numeric values.

    Args:
        path: Path object to the data file

    Returns:
        Dictionary with keys 'rf_gain', 'if_gain', 'bb_gain', 'bw_mhz'
        Returns empty dictionary if pattern does not match

    Examples:
        >>> parse_filename_settings(Path('50_30_20_Gain_10_MHz.dat'))
        {'rf_gain': 50.0, 'if_gain': 30.0, 'bb_gain': 20.0, 'bw_mhz': 10.0}

        >>> parse_filename_settings(Path('invalid_name.dat'))
        {}
    """
    filename = path.name

    # Pattern: RF_IF_BB_Gain_BW_MHz.dat
    # Each gain value can be integer or float
    pattern = r'^(\d+(?:\.\d+)?)_(\d+(?:\.\d+)?)_(\d+(?:\.\d+)?)_Gain_(\d+(?:\.\d+)?)_MHz\.dat$'

    match = re.match(pattern, filename)

    if match:
        rf_gain, if_gain, bb_gain, bw_mhz = match.groups()
        return {
            'rf_gain': float(rf_gain),
            'if_gain': float(if_gain),
            'bb_gain': float(bb_gain),
            'bw_mhz': float(bw_mhz)
        }

    return {}


def load_float32_dat(file_path: Path) -> NDArray[np.float32]:
    """Load binary .dat file containing float32 values.

    Args:
        file_path: Path to the binary data file

    Returns:
        1D numpy array of float32 values

    Raises:
        ValueError: If file is not 1D or contains fewer than 10 samples
        FileNotFoundError: If file does not exist
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Data file not found: {file_path}")

    # Read binary file as float32 array
    data = np.fromfile(file_path, dtype=np.float32)

    # Validate array is 1D (should always be true for fromfile)
    if data.ndim != 1:
        raise ValueError(
            f"Expected 1D array, got {data.ndim}D array from {file_path}"
        )

    # Validate minimum length
    if len(data) < 10:
        raise ValueError(
            f"Data file contains only {len(data)} samples, "
            f"minimum 10 required: {file_path}"
        )

    return data


def infer_time_axis(meta: ScanMeta, n: int) -> Tuple[NDArray[np.float64], float]:
    """Construct time axis from scan start/end times and sample count.

    Args:
        meta: ScanMeta instance containing start_utc and end_utc
        n: Number of samples in the scan

    Returns:
        Tuple of (time_array, sampling_rate) where:
            - time_array: 1D array of times in seconds from scan start
            - sampling_rate: Sampling rate in Hz

    Raises:
        ValueError: If duration is not positive or if timestamps are invalid
    """
    # Parse ISO format timestamps using astropy
    try:
        t_start = Time(meta.start_utc, format='isot', scale='utc')
        t_end = Time(meta.end_utc, format='isot', scale='utc')
    except Exception as e:
        raise ValueError(
            f"Failed to parse timestamps for scan {meta.scan_id}: {e}"
        )

    # Compute duration in seconds
    duration_s = (t_end - t_start).to(u.s).value

    # Validate positive duration
    if duration_s <= 0:
        raise ValueError(
            f"Scan {meta.scan_id} has non-positive duration: {duration_s} seconds. "
            f"Start: {meta.start_utc}, End: {meta.end_utc}"
        )

    # Compute sampling interval and rate
    # For n samples spanning duration_s, we have n-1 intervals
    sampling_interval_s = duration_s / (n - 1)
    sampling_rate_hz = 1.0 / sampling_interval_s

    # Create time array from 0 to duration_s
    time_array = np.linspace(0.0, duration_s, n, dtype=np.float64)

    return time_array, sampling_rate_hz


def load_scan(meta: ScanMeta) -> ScanData:
    """Load complete scan data from metadata specification.

    Args:
        meta: ScanMeta instance with file path and timing information

    Returns:
        ScanData instance with loaded raw data, time axis, and mask

    Raises:
        ValueError: If data file is invalid or timing is inconsistent
        FileNotFoundError: If data file does not exist
    """
    # Load raw binary data
    raw_data = load_float32_dat(meta.file_path)
    n_samples = len(raw_data)

    # Construct time axis
    time_array, sampling_rate = infer_time_axis(meta, n_samples)

    # Initialize mask as all True (keep all samples initially)
    mask = np.ones(n_samples, dtype=np.bool_)

    return ScanData(
        meta=meta,
        raw=raw_data,
        t_s=time_array,
        mask=mask,
        fs_hz=sampling_rate
    )


def summarize_scans(scans: List[ScanData]) -> List[Dict]:
    """Generate summary statistics for a list of scans.

    Args:
        scans: List of ScanData instances

    Returns:
        List of dictionaries containing summary information for each scan:
            - scan_id: Scan identifier
            - file_path: Path to data file as string
            - N: Number of samples
            - fs_hz: Sampling rate in Hz
            - duration_s: Total scan duration in seconds
    """
    summaries = []

    for scan in scans:
        duration_s = scan.t_s[-1] - scan.t_s[0] if len(scan.t_s) > 0 else 0.0

        summaries.append({
            'scan_id': scan.meta.scan_id,
            'file_path': str(scan.meta.file_path),
            'N': len(scan.raw),
            'fs_hz': scan.fs_hz,
            'duration_s': duration_s
        })

    return summaries


if __name__ == "__main__":
    # Example usage demonstration
    print("Solar Drift Scan Data Infrastructure")
    print("=" * 80)

    # Test filename parser
    print("\nTesting filename parser:")
    test_files = [
        "50_30_20_Gain_10_MHz.dat",
        "45.5_28_15.2_Gain_20_MHz.dat",
        "invalid_filename.dat"
    ]

    for filename in test_files:
        result = parse_filename_settings(Path(filename))
        print(f"  {filename}: {result if result else 'No match'}")

    # Test site creation
    print("\nTesting site creation:")
    site = Site(lat_deg=40.63000, lon_deg=22.95806, height_m=65.0)
    print(f"  Site: {site}")
    print(f"  Astropy location: {site.to_astropy()}")

    print("\nModule loaded successfully!")
    print("=" * 80)
