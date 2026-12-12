# chandrayaan2-class-xrf-mapping

Elemental mapping of the lunar surface from Chandrayaan-2 CLASS X-ray fluorescence (XRF) spectra.

CLASS measures the X-rays that the Moon's surface emits when the Sun illuminates it. The strength of the Mg, Al and Si lines in those spectra tells us which elements are present. This project calibrates the detector, cleans a set of 250 spectra, and sorts them into flare and non-flare observations.

## Status

- **Done:** energy calibration, spectrum cleaning, and flare / non-flare classification.
- **In progress:** elemental abundance mapping.

## Repository contents

| File | Description |
|---|---|
| `Planetary_Sciences.ipynb` | Analysis notebook, written for Google Colab |
| `week1_flare_catalog.csv` | Output catalog: one row per spectrum (250 rows, 10 columns) |

The input data is not stored in this repo (see "How to run").

## What the notebook does

**1. Calibration and real spectra**
- Plots six real benchmark spectra: two flares, two backgrounds, and pre-flight and post-flight calibration.
- Finds the Ti-Kα, Mn-Kα and Mn-Kβ calibration peaks and fits a linear energy calibration (gain and offset) for both calibration files.
- Applies the calibration to a real flare spectrum and marks the O, Mg, Al, Si and Ca lines.

**2. Cleaning and classifying 250 spectra**
- Explores the metadata (XSM flux, solar zenith angle, orbit, exposure) and plots heatmaps of the 1–2 keV band.
- Finds corrupt spectra and the energy-shifted orbit, then repairs the shift with `np.roll`.
- Scores Mg, Al and Si for every spectrum using a sideband continuum and a Poisson significance score, `excess / sqrt(continuum)`.
- Classifies each spectrum as `night`, `quiet_day`, `weak_flare`, `strong_flare` or `corrupt`.
- Tests the `score_lines()` function on the four real benchmark spectra and diagnoses a failure case (spectrum 39, a missed flare).

## Results

| Item | Result |
|---|---|
| Corrupt spectra | 2 (`CLASS_W1_0042`, `CLASS_W1_0137`) |
| Shifted spectra | 4, all in orbit 8, repaired by rolling back 4 channels |
| Line threshold | 10σ per line; a flare needs at least 2 of the 3 lines (Mg, Al, Si) above it |
| Night | Solar zenith angle above 90° (XSM flux is not used) |
| Strong / weak split | Si score above 40σ counts as a strong flare |

Spectrum classification (250 spectra):

| State | Count |
|---|---|
| strong_flare | 79 |
| quiet_day | 67 |
| night | 64 |
| weak_flare | 38 |
| corrupt | 2 |

## Catalog format

`week1_flare_catalog.csv` columns:

| Column | Meaning |
|---|---|
| `spec_id` | Spectrum ID (`CLASS_W1_0000` to `CLASS_W1_0249`) |
| `orbit_id` | Orbit number (1–10) |
| `data_quality` | `ok`, `shifted` (repaired) or `corrupt` |
| `state` | `night`, `quiet_day`, `weak_flare`, `strong_flare` or `corrupt` |
| `flare_flag` | 1 if a flare was detected, else 0 |
| `mg_score`, `al_score`, `si_score` | Line significance in σ (empty for corrupt rows) |
| `n_lines_detected` | Number of lines above threshold (0–3) |
| `notes` | Free text, for example "repaired shift" |

## How to run

1. Open `Planetary_Sciences.ipynb` in Google Colab.
2. Upload the input files to the Colab working directory: `class_loader.py`, `CLASS_DATA_PAPER.ZIP`, `week1_student_spectra.npz` and `week1_student_metadata.csv`.
3. Run the cells from top to bottom. The last cells write `week1_flare_catalog.csv`.

Requires Python 3 with `numpy`, `pandas` and `matplotlib`.

## Data

Chandrayaan-2 CLASS and XSM data from ISRO.
