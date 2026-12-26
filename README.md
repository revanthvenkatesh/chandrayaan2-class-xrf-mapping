# Lunar X-ray Line Ratios from Chandayaan-2 CLASS
Weeks 1–2 (data cleaning, spectral fitting, error bars)

This project measures the **Mg/Si and Al/Si X-ray line-intensity ratios** of the lunar surface from spectra taken by the Chandrayaan-2 **CLASS** (Chandrayaan-2 Large Area Soft X-ray Spectrometer) instrument during solar flares. It covers:

1. turning raw detector channels into a calibrated energy axis and a clean set of flare spectra (Week 1);
2. fitting Mg, Al and Si fluorescence lines with a Poisson (Cash / C-stat) model, putting honest error bars on the ratios, and testing for Ca-Kα (Week 2).

> **Important:** a fitted line ratio is a ratio of *detected X-ray line intensities*, not the rock's weight-percent abundance. The line intensities depend on the solar spectrum (a harder flare excites Si, K-edge 1.84 keV, more than Mg, 1.30 keV), the viewing geometry and the detector response.

---

## Repository contents

| File | What it is |
|---|---|
| `Planetary_Sciences.ipynb` | Week 1 notebook: calibration, data-quality screening, flare identification |
| `Planetary_Sciences_Week2.ipynb` | Week 2 notebook: χ² vs C-stat test bench, real-flare fits, covariance and bootstrap errors, Ca ΔC test, catalog export |
| `class_loader.py` | Low-level file reader for CLASS FITS/ASCII spectra and the Week 1 pack (provided) |
| `week2_helpers.py` | Week 2 loader: `class_sigma_kev`, `load_week2_pack`, `load_real_flares` (provided) |
| `CLASS_DATA_PAPER.ZIP` | ISRO's published CLASS data (R1 and R2 flares, master background, calibration spectra) |
| `week1_student_spectra.npz`, `week1_student_metadata.csv` | Week 1 observation pack: 250 spectra × 1024 channels, plus exposure, solar zenith angle and XSM flux |
| `week1_flare_catalog.csv` | Week 1 per-spectrum classification (flare flag, data quality, state) |
| `week1_clean_catalog.csv` | Clean, unshifted flares (9 columns), built at the start of Week 2 |
| `week2_testbench.npz`, `week2_testbench_truth.csv` | 50 simulated flares with known true ratios (Si from about 15 to 1000 counts) |
| `week2_ratios_catalog.csv` | **Main output**: fitted counts, ratios and errors per spectrum (21 columns) |

## Setup

Python 3.10+ with:

```bash
pip install numpy pandas scipy matplotlib astropy
```

(`astropy` is optional. `class_loader.py` falls back to a pure-Python FITS reader.)

The notebooks were written for Google Colab. To run them:

1. Put the files above (data, `class_loader.py`, `week2_helpers.py`) in the notebook's working directory.
2. Run `Planetary_Sciences.ipynb` (Week 1), then `Planetary_Sciences_Week2.ipynb`, with **Runtime → Restart session and run all**.
3. The Week 2 notebook first rebuilds `week1_clean_catalog.csv` from the raw Week 1 files, then writes `week2_ratios_catalog.csv` (runtime about 1 minute).

## Method

### Week 1: calibration and cleaning
- Energy axis from known calibration lines (Ti-Kα 4.511, Mn-Kα 5.899, Mn-Kβ 6.490 keV): **0.0272 keV per channel** for the 1024-channel pack.
- Screening of dropouts and of the gain-shifted Orbit 8 spectra, and flare identification (`flare_flag` in `week1_flare_catalog.csv`).
- The clean set keeps rows with `flare_flag == 1` and `data_quality == "ok"`.

### Week 2: fitting (0.9–2.2 keV window)
Expected counts per channel:

```
m = c0 + c1·(E − 1.5)  +  bg_scale · (bg_rate × exposure)  +  A_Mg·G(1.254) + A_Al·G(1.487) + A_Si·G(1.740)
```

- `G` is a Gaussian with the real CLASS width σ(E) = √(0.0483² + 0.000815·E) keV, parametrised by *total line counts* A.
- The background is **inside the model**, never subtracted, so the data stay raw Poisson counts.
- **χ² fit** (`scipy.optimize.curve_fit`, σ = √max(counts, 1)) and **C-stat fit** (`scipy.optimize.minimize`, SLSQP) are compared on the test bench. The χ² weights (1/observed counts) bias faint-line fits (Si under-fitted, so ratios too high); C-stat does not weight by the data and is much better, but not perfectly unbiased below about 45 Si counts.
- **Error bar A (covariance):** numerical Hessian of C at the best fit, cov = 2·H⁻¹, propagated to the ratio with the covariance term.
- **Error bar B (bootstrap):** 200 Poisson draws from the best-fit model, each refit, with `np.random.default_rng(1)`.
- **Ca-Kα test:** separate 3.0–4.5 keV window; ΔC = C(no Ca) − C(with Ca) at 3.691 keV. Threshold ΔC ≥ 9 (about 3σ for one extra parameter), checked on Ca-free simulations.

## Output: `week2_ratios_catalog.csv`

| Columns | Meaning |
|---|---|
| `spec_id, orbit_id, source, exposure_s, xsm_flux_cps` | Metadata. `source` is `practice`, `R1` or `R2`; `orbit_id` and `xsm_flux_cps` are NaN for R1 and R2 |
| `fit_ok` | 1 if converged, line amplitudes > 0 and line variances finite and positive (see policy below) |
| `mg_counts, mg_err, al_counts, al_err, si_counts, si_err` | Fitted line counts and covariance 1σ errors |
| `mg_si, mg_si_err_cov, mg_si_err_boot` | Mg/Si ratio with covariance and bootstrap errors |
| `al_si, al_si_err_cov, al_si_err_boot` | Al/Si ratio with covariance and bootstrap errors |
| `delta_C_ca, ca_detected` | Ca-Kα ΔC and a 0/1 detection flag (ΔC ≥ 9) |
| `notes` | Boundary hits, failed Hessians, anomalies |

## Results

All numbers below come from running `Planetary_Sciences_Week2.ipynb` top to bottom on the supplied data (115 rows: 113 practice + R1 + R2; 114 with `fit_ok = 1`).

Real ISRO benchmark flares (fitted detected **counts** vs ISRO's response-corrected **flux** ratios; bootstrap σ in brackets):

| Flare | Mg/Si (this work) | Mg/Si (ISRO) | Al/Si (this work) | Al/Si (ISRO) |
|---|---|---|---|---|
| R1 (16 s) | 0.249 ± 0.035 cov (0.032 boot) | 0.163 – 0.199 | 1.182 ± 0.076 cov (0.079 boot) | 0.782 – 0.853 |
| R2 (368 s) | 0.680 ± 0.171 cov (0.199 boot) | 0.741 | 0.755 ± 0.193 cov (0.184 boot) | 0.556 |

R2 agrees with ISRO within errors. R1 differs by more than its small error bars, and Al/Si is about 40 % high in R1. The likely cause is that ISRO's values are corrected for the detector's energy-dependent efficiency and ours are not (not yet tested).

Other results:
- **Test bench (50 flares):** for the faintest quarter (true Si 15–42 counts), the median fitted/true Mg/Si is 1.35 for χ² and 1.18 for C-stat (worst case 10.9× vs 2.5×). χ² under-fits the Si counts (median 0.68 of truth, C-stat 0.93), so the ratios are biased **high**. Above about 45 Si counts both fitters are accurate to a few per cent.
- **Covariance vs bootstrap:** for 11 healthy fits (Si ≈ 60–1800 counts) the two error bars agree within 0.86–1.10 (Mg/Si) and 0.96–1.21 (Al/Si). Nuisance parameters (`bg_scale`, `c0`) at a bound do not spoil them. A *line amplitude* at 0 does (CLASS_W1_0185).
- **Ca-Kα:** ΔC ≥ 9 gives a 0.35 % false-alarm rate on 1130 Ca-free simulations. 90 of 113 practice flares exceed it (100 % above 10⁴ cps, 57 % below); R1 ΔC = 453, R2 ΔC ≈ 0. The simulations do not test model mismatch (linear continuum, no Ca-Kβ in the window).
- **Trend:** Mg/Si against log10(XSM flux): slope −0.059 ± 0.053 (N = 112), consistent with flat. Mg/Si and Al/Si are anti-correlated (r = −0.68).

## `fit_ok` policy

`fit_ok = 1` only if the optimizer converged, all three line amplitudes are above 0, and the line variances from the Hessian are finite and positive. Fits with `bg_scale` or `c0` pinned at a bound stay `fit_ok = 1` but say so in `notes` (101 of 113 practice fits do this; the background template is small and flat, so it is nearly degenerate with `c0`). Currently one row has `fit_ok = 0`: CLASS_W1_0185 (Mg amplitude at 0). Its Mg/Si is best read as an upper limit.

## Data sources and credits

- Chandrayaan-2 CLASS data and calibration: ISRO, "Chandrayaan-2 Large Area Soft X-ray Spectrometer (CLASS): Calibration, in-flight performance and first results".
- Statistics background: XSPEC and Sherpa documentation on the C-statistic.
