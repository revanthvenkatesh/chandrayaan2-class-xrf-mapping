import os
import struct
import zipfile
import numpy as np
import pandas as pd

# Reference K-alpha / K-beta X-ray line energies (keV)
XRF_LINES_KEV = {
    "O":     0.525,
    "Na":    1.041,
    "Mg":    1.254,
    "Al":    1.487,
    "Si":    1.740,
    "Ca_Ka": 3.691,
    "Ca_Kb": 4.013,
    "Ti_Ka": 4.511,
    "Mn_Ka": 5.899,
    "Mn_Kb": 6.490,
    "Fe_Ka": 6.404,
}


def extract_class_zip(zip_path="CLASS_DATA_PAPER.ZIP", extract_dir="class_data"):
    """Unzip CLASS_DATA_PAPER.ZIP if needed and return the data_repository path."""
    repo_dir = os.path.join(extract_dir, "data_repository")
    if not os.path.isdir(repo_dir):
        if not os.path.isfile(zip_path):
            raise FileNotFoundError(
                f"Could not find '{zip_path}'. Upload it to your working directory first."
            )
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)
    return repo_dir


def _read_class_fits_pure(filepath):
    """Pure-Python fallback reader for CLASS OGIP BINTABLE FITS files (1I, 1D)."""
    with open(filepath, "rb") as f:
        raw = f.read()

    pos = 0
    header = {}
    for _ in range(2):  # HDU 0 (Primary), then HDU 1 (SPECTRUM)
        header = {}
        while pos < len(raw):
            block = raw[pos : pos + 2880]
            pos += 2880
            done = False
            for i in range(0, 2880, 80):
                card = block[i : i + 80].decode("ascii", errors="replace")
                if card.startswith("END     "):
                    done = True
                    break
                if "=" in card:
                    key = card.split("=")[0].strip()
                    val = card.split("=")[1].split("/")[0].strip().strip("'").strip()
                    header[key] = val
            if done:
                break

    nrows = int(header["NAXIS2"])
    channels = np.empty(nrows, dtype=np.int32)
    counts = np.empty(nrows, dtype=np.float64)
    for i in range(nrows):
        channels[i], counts[i] = struct.unpack(">hd", raw[pos + i * 10 : pos + (i + 1) * 10])
    return header, channels, counts


def load_class_spectrum(filepath):
    """
    Load a raw Chandrayaan-2 CLASS spectrum (.fits, .pha, or _t1.txt).

    Returns
    -------
    dict with keys:
        'channels' : 1D int32 array of detector channel indices
        'counts'   : 1D float64 array of photon counts per channel
        'meta'     : dict with filename, n_channels, exposure_s, header_gain_ev,
                     start_utc, and end_utc
    """
    ext = os.path.splitext(filepath)[1].lower()
    meta = {
        "filename": os.path.basename(filepath),
        "exposure_s": np.nan,
        "header_gain_ev": np.nan,
        "start_utc": "",
        "end_utc": "",
    }

    if ext in (".fits", ".pha"):
        try:
            from astropy.io import fits
            with fits.open(filepath) as hdul:
                hdr = hdul[1].header
                tbl = hdul[1].data
                channels = np.asarray(tbl["CHANNEL"], dtype=np.int32)
                counts = np.asarray(tbl["COUNTS"], dtype=np.float64)
                meta["exposure_s"] = float(hdr.get("EXPOSURE", np.nan))
                meta["header_gain_ev"] = float(hdr.get("GAIN", np.nan))
                meta["start_utc"] = str(hdr.get("STARTIME", ""))
                meta["end_utc"] = str(hdr.get("ENDTIME", ""))
        except ImportError:
            hdr, channels, counts = _read_class_fits_pure(filepath)
            meta["exposure_s"] = float(hdr.get("EXPOSURE", np.nan))
            meta["header_gain_ev"] = float(hdr.get("GAIN", np.nan))
            meta["start_utc"] = str(hdr.get("STARTIME", ""))
            meta["end_utc"] = str(hdr.get("ENDTIME", ""))
    else:
        rows = []
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 2:
                    try:
                        rows.append((int(float(parts[0])), float(parts[1])))
                    except ValueError:
                        continue
        arr = np.asarray(rows, dtype=np.float64)
        channels = arr[:, 0].astype(np.int32)
        counts = arr[:, 1]

    meta["n_channels"] = int(len(channels))
    return {
        "channels": channels,
        "counts": counts,
        "meta": meta,
    }


def load_real_benchmarks(repo_dir):
    """Load the 4 real CLASS FITS files and 2 Fe-55 calibration files from CLASS_DATA_PAPER.ZIP."""
    paths = {
        "R1_flare_29may_16s":  os.path.join(repo_dir, "290520", "ch2_cla_scd_all_time_added_20200529T104532257-20200529T104548257.fits"),
        "R1_bg_29may_8s":      os.path.join(repo_dir, "290520", "ch2_cla_l1_20200529T100116257_20200529T100124257.fits"),
        "R2_flare_18nov_368s": os.path.join(repo_dir, "181120", "ch2_cla_scd_all_time_added_20191118T125848000-20191118T130504000.fits"),
        "R2_bg_all_441ks":     os.path.join(repo_dir, "181120", "background_allevents.fits"),
        "calib_preflight":     os.path.join(repo_dir, "CALIBRATION_SPECTRA", "SCD_0_11_added_t1.txt"),
        "calib_postflight":    os.path.join(repo_dir, "CALIBRATION_SPECTRA", "ch2_cla_scd_all_time_added_0-38_t1.txt"),
    }
    return {name: load_class_spectrum(p) for name, p in paths.items()}


def load_week1_pack(pack_dir="week1_pack"):
    """
    Load the Week 1 observation pack (raw channels, counts, real references, and telemetry).
    """
    npz_path = os.path.join(pack_dir, "week1_student_spectra.npz")
    csv_path = os.path.join(pack_dir, "week1_student_metadata.csv")
    npz = np.load(npz_path)
    meta_df = pd.read_csv(csv_path)

    counts = npz["counts"]
    channels = npz["channels"]
    assert counts.shape == (len(meta_df), len(channels)), (
        f"Shape mismatch: counts={counts.shape}, metadata rows={len(meta_df)}"
    )

    return {
        "counts": counts,
        "channels": channels,
        "real_r1_counts": npz["real_r1_counts"],
        "real_r2_counts": npz["real_r2_counts"],
        "real_bg_rate": npz["real_bg_rate"],
        "metadata": meta_df,
    }