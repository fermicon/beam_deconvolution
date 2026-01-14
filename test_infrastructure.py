"""
Test script for solar drift scan data infrastructure.

This script creates synthetic test data and verifies all functionality.
"""

import json
import tempfile
import shutil
from pathlib import Path

import numpy as np

from solar_drift_data import (
    Site,
    ScanMeta,
    ScanData,
    CalMeta,
    parse_filename_settings,
    load_float32_dat,
    infer_time_axis,
    load_scan,
    summarize_scans
)


def test_site():
    """Test Site class and to_astropy method."""
    print("Testing Site class...")

    site = Site(lat_deg=40.63000, lon_deg=22.95806, height_m=65.0)

    assert site.lat_deg == 40.63000
    assert site.lon_deg == 22.95806
    assert site.height_m == 65.0

    # Test to_astropy conversion
    earth_loc = site.to_astropy()
    assert earth_loc is not None

    print("  ✓ Site class works correctly")


def test_parse_filename_settings():
    """Test filename parser."""
    print("\nTesting filename parser...")

    # Valid filenames
    result1 = parse_filename_settings(Path("50_30_20_Gain_10_MHz.dat"))
    assert result1 == {
        'rf_gain': 50.0,
        'if_gain': 30.0,
        'bb_gain': 20.0,
        'bw_mhz': 10.0
    }

    result2 = parse_filename_settings(Path("45.5_28_15.2_Gain_20_MHz.dat"))
    assert result2 == {
        'rf_gain': 45.5,
        'if_gain': 28.0,
        'bb_gain': 15.2,
        'bw_mhz': 20.0
    }

    # Invalid filename
    result3 = parse_filename_settings(Path("invalid_name.dat"))
    assert result3 == {}

    print("  ✓ Filename parser works correctly")


def test_load_float32_dat():
    """Test binary file loader."""
    print("\nTesting binary file loader...")

    # Create temporary directory
    temp_dir = Path(tempfile.mkdtemp())

    try:
        # Create test data file
        test_data = np.random.randn(1000).astype(np.float32) + 50.0
        test_file = temp_dir / "test.dat"
        test_data.tofile(test_file)

        # Load and verify
        loaded_data = load_float32_dat(test_file)
        assert len(loaded_data) == 1000
        assert loaded_data.dtype == np.float32
        assert np.allclose(loaded_data, test_data)

        # Test error on too few samples
        small_file = temp_dir / "small.dat"
        np.array([1.0, 2.0], dtype=np.float32).tofile(small_file)

        try:
            load_float32_dat(small_file)
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "minimum 10 required" in str(e)

        # Test error on missing file
        try:
            load_float32_dat(temp_dir / "nonexistent.dat")
            assert False, "Should have raised FileNotFoundError"
        except FileNotFoundError:
            pass

        print("  ✓ Binary file loader works correctly")

    finally:
        shutil.rmtree(temp_dir)


def test_infer_time_axis():
    """Test time axis construction."""
    print("\nTesting time axis construction...")

    meta = ScanMeta(
        scan_id="test",
        file_path=Path("dummy.dat"),
        start_utc="2025-06-18T09:00:00Z",
        end_utc="2025-06-18T09:05:00Z"  # 5 minutes = 300 seconds
    )

    n_samples = 6000
    time_array, sampling_rate = infer_time_axis(meta, n_samples)

    assert len(time_array) == n_samples
    assert time_array[0] == 0.0
    assert abs(time_array[-1] - 300.0) < 1e-6
    # Expected: (6000-1) / 300 = 19.996666... Hz
    assert abs(sampling_rate - 19.996666) < 0.01

    print(f"  ✓ Time axis: {n_samples} samples, {sampling_rate:.3f} Hz, {time_array[-1]:.2f} s")


def test_load_scan():
    """Test complete scan loading."""
    print("\nTesting scan loading...")

    # Create temporary directory
    temp_dir = Path(tempfile.mkdtemp())

    try:
        # Create test data file
        n_samples = 3000
        test_data = np.random.randn(n_samples).astype(np.float32) + 100.0
        test_file = temp_dir / "50_30_20_Gain_10_MHz.dat"
        test_data.tofile(test_file)

        # Create metadata
        meta = ScanMeta(
            scan_id="test_scan",
            file_path=test_file,
            start_utc="2025-06-18T10:00:00Z",
            end_utc="2025-06-18T10:05:00Z",  # 5 minutes
            rf_gain=50.0,
            if_gain=30.0,
            bb_gain=20.0
        )

        # Load scan
        scan = load_scan(meta)

        assert len(scan.raw) == n_samples
        assert len(scan.t_s) == n_samples
        assert len(scan.mask) == n_samples
        assert np.all(scan.mask)  # All True initially
        assert scan.fs_hz > 0
        assert scan.meta.scan_id == "test_scan"

        print(f"  ✓ Loaded scan: {len(scan.raw)} samples, {scan.fs_hz:.3f} Hz")

    finally:
        shutil.rmtree(temp_dir)


def test_summarize_scans():
    """Test scan summarization."""
    print("\nTesting scan summarization...")

    # Create temporary directory
    temp_dir = Path(tempfile.mkdtemp())

    try:
        # Create multiple test scans
        scans = []
        for i in range(3):
            n_samples = 1000 * (i + 1)
            test_data = np.random.randn(n_samples).astype(np.float32)
            test_file = temp_dir / f"scan_{i}.dat"
            test_data.tofile(test_file)

            meta = ScanMeta(
                scan_id=f"scan_{i:03d}",
                file_path=test_file,
                start_utc="2025-06-18T10:00:00Z",
                end_utc="2025-06-18T10:01:00Z"  # 1 minute
            )

            scan = load_scan(meta)
            scans.append(scan)

        # Generate summaries
        summaries = summarize_scans(scans)

        assert len(summaries) == 3
        for i, summary in enumerate(summaries):
            assert summary['scan_id'] == f"scan_{i:03d}"
            assert summary['N'] == 1000 * (i + 1)
            assert summary['fs_hz'] > 0
            assert summary['duration_s'] > 0

        print(f"  ✓ Generated {len(summaries)} scan summaries")

    finally:
        shutil.rmtree(temp_dir)


def test_full_workflow():
    """Test complete workflow with manifest."""
    print("\nTesting full workflow with manifest...")

    # Create temporary directory
    temp_dir = Path(tempfile.mkdtemp())

    try:
        # Create test data files
        test_files = [
            ("50_30_20_Gain_10_MHz.dat", 6000),
            ("45_28_18_Gain_10_MHz.dat", 4500),
            ("40_25_15_Gain_20_MHz.dat", 3000)
        ]

        for filename, n_samples in test_files:
            test_data = np.random.randn(n_samples).astype(np.float32) + 75.0
            file_path = temp_dir / filename
            test_data.tofile(file_path)

        # Create manifest
        manifest_data = [
            {
                "scan_id": "scan_001",
                "file_path": str(temp_dir / "50_30_20_Gain_10_MHz.dat"),
                "start_utc": "2025-06-18T09:15:00Z",
                "end_utc": "2025-06-18T09:20:00Z",
                "rf_gain": None,
                "if_gain": None,
                "bb_gain": None,
                "bw_mhz": 10.0,
                "notes": "Test scan 1"
            },
            {
                "scan_id": "scan_002",
                "file_path": str(temp_dir / "45_28_18_Gain_10_MHz.dat"),
                "start_utc": "2025-06-18T10:30:00Z",
                "end_utc": "2025-06-18T10:35:00Z",
                "rf_gain": 45.0,
                "if_gain": 28.0,
                "bb_gain": 18.0,
                "bw_mhz": 10.0,
                "notes": "Test scan 2"
            },
            {
                "scan_id": "scan_003",
                "file_path": str(temp_dir / "40_25_15_Gain_20_MHz.dat"),
                "start_utc": "2025-06-18T11:45:00Z",
                "end_utc": "2025-06-18T11:50:00Z",
                "rf_gain": None,
                "if_gain": None,
                "bb_gain": None,
                "bw_mhz": None,
                "notes": "Test scan 3"
            }
        ]

        # Parse manifest into ScanMeta objects
        scan_metas = []
        for entry in manifest_data:
            file_path = Path(entry['file_path'])

            # Parse filename settings
            filename_settings = parse_filename_settings(file_path)

            meta = ScanMeta(
                scan_id=entry['scan_id'],
                file_path=file_path,
                start_utc=entry['start_utc'],
                end_utc=entry['end_utc'],
                rf_gain=entry.get('rf_gain') or filename_settings.get('rf_gain'),
                if_gain=entry.get('if_gain') or filename_settings.get('if_gain'),
                bb_gain=entry.get('bb_gain') or filename_settings.get('bb_gain'),
                bw_mhz=entry.get('bw_mhz') or filename_settings.get('bw_mhz', 10.0),
                notes=entry.get('notes', '')
            )
            scan_metas.append(meta)

        # Load all scans
        scans = [load_scan(meta) for meta in scan_metas]

        # Verify all scans loaded
        assert len(scans) == 3

        # Verify filename parsing worked
        assert scans[0].meta.rf_gain == 50.0
        assert scans[0].meta.if_gain == 30.0
        assert scans[0].meta.bb_gain == 20.0

        # Verify explicit gain values
        assert scans[1].meta.rf_gain == 45.0
        assert scans[1].meta.if_gain == 28.0

        # Generate summaries
        summaries = summarize_scans(scans)

        print("\n  Scan Summaries:")
        print(f"  {'Scan ID':<15} {'N Samples':>10} {'Fs (Hz)':>12} {'Duration (s)':>14}")
        print("  " + "-" * 55)
        for summary in summaries:
            print(f"  {summary['scan_id']:<15} {summary['N']:>10} "
                  f"{summary['fs_hz']:>12.3f} {summary['duration_s']:>14.2f}")

        print("\n  ✓ Full workflow completed successfully")

    finally:
        shutil.rmtree(temp_dir)


def run_all_tests():
    """Run all tests."""
    print("=" * 80)
    print("SOLAR DRIFT SCAN DATA INFRASTRUCTURE - TEST SUITE")
    print("=" * 80)

    try:
        test_site()
        test_parse_filename_settings()
        test_load_float32_dat()
        test_infer_time_axis()
        test_load_scan()
        test_summarize_scans()
        test_full_workflow()

        print("\n" + "=" * 80)
        print("ALL TESTS PASSED ✓")
        print("=" * 80)

    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
