# Lunar X-ray Line Ratios from Chandrayaan-2 CLASS
Weeks 1-3: data cleaning, spectral fitting with error bars, and machine learning at low signal

This project measures the **Mg/Si and Al/Si X-ray line-intensity ratios** of the lunar surface from spectra taken by the Chandrayaan-2 **CLASS** (Chandrayaan-2 Large Area Soft X-ray Spectrometer) instrument during solar flares.

- **Week 1:** turn detector channels into an energy axis, screen bad data and find the flare spectra.
- **Week 2:** fit the Mg, Al and Si lines with a Poisson (C-stat) model, put error bars on the ratios and test for Ca-Kα.
- **Week 3:** classify flares and predict ratios with machine learning, and compare against the Week 2 fitter.

> **Important:** a fitted line ratio is a ratio of *detected X-ray line intensities*, not the rock's weight-percent abundance. It also depends on the solar spectrum, the viewing geometry and the detector response.

## Repository contents

| File | What it is |
|---|---|
| `Planetary_Sciences_Week1.ipynb` | Calibration, data-quality screening, flare identification |
| `Planetary_Sciences_Week2.ipynb` | χ² vs C-stat test, real-flare fits, covariance and bootstrap errors, Ca test |
| `Planetary_Sciences_Week3.ipynb` | Classification, Poisson simulator, neural network, head-to-head benchmark |
| `class_loader.py`, `week2_helpers.py`, `week3_helpers.py` | Provided file loaders |
| `CLASS_DATA_PAPER.ZIP` | Published CLASS data (R1 and R2 flares, background, calibration spectra) |
| `week1_student_spectra.npz`, `week1_student_metadata.csv` | 250 practice spectra and their observing information |
| `week2_testbench.npz`, `week2_testbench_truth.csv` | 50 simulated flares with known ratios |
| `week3_train_spectra.npz`, `week3_train_truth.csv` | 3000 labelled spectra (600 underlying spectra with noisy copies) |
| `week3_blind_low_snr.npz`, `week3_blind_metadata.csv` | 150 faint spectra without answers |
| `week1_flare_catalog.csv` | **Week 1 output:** classification of every spectrum |
| `week1_clean_catalog.csv` | Clean, unshifted flares (built by the Week 2 notebook) |
| `week2_ratios_catalog.csv` | **Week 2 output:** fitted counts, ratios and errors (21 columns) |
| `week3_blind_predictions.csv` | **Week 3 output:** network and C-stat ratios for the blind set |

## Running it

```bash
pip install numpy pandas scipy matplotlib scikit-learn jupyter
```

`astropy` is optional. Keep all files in one folder and run the notebooks in order (Week 1, 2, 3) with *Restart and run all*. They also run in Google Colab after uploading the files. Week 3 takes about a minute on a normal CPU. Small differences in the last decimals are possible with other library versions.

## Week 1: calibration and cleaning
- Calibration lines (Ti-Kα 4.511, Mn-Kα 5.899, Mn-Kβ 6.490 keV) give 0.0137 keV per channel for the 2048-channel files. The lunar files have 1024 channels, so their scale is twice that: 0.0274 keV per channel (0.0272 is used from Week 2 on).
- 2 corrupt spectra (indices 42 and 137).
- 6 spectra in orbit 8 are shifted by 4 channels (180, 181, 182, 184, 185, 188). Bright ones show it in the Si peak; faint ones only in the high-channel instrumental spikes.
- Flare rule: at least two of Mg, Al, Si more than 10σ above a sideband continuum.
- Result: 79 strong flares, 39 weak, 66 quiet day, 64 night, 2 corrupt. 112 clean flares go to Week 2.

## Week 2: fitting (0.9-2.2 keV)

```
m = c0 + c1·(E − 1.5) + bg_scale · (bg_rate × exposure) + A_Mg·G(1.254) + A_Al·G(1.487) + A_Si·G(1.740)
```

- `G` is a Gaussian of CLASS width σ(E) = √(0.0483² + 0.000815·E) keV. The background is inside the model, never subtracted.
- Errors: covariance from a numerical Hessian, and a 200-draw Poisson bootstrap for selected spectra.
- Ca-Kα: ΔC test in a 3.0-4.5 keV window, threshold ΔC ≥ 9.

| Flare | Mg/Si (this work) | Mg/Si (ISRO) | Al/Si (this work) | Al/Si (ISRO) |
|---|---|---|---|---|
| R1 (16 s) | 0.249 ± 0.035 | 0.163-0.199 | 1.182 ± 0.076 | 0.782-0.853 |
| R2 (368 s) | 0.680 ± 0.171 | 0.741 | 0.755 ± 0.193 | 0.556 |

- All 112 practice flares fit successfully. Many have `bg_scale` or `c0` at a bound, recorded in `notes`.
- On the test bench, the faintest quarter (15-42 Si counts) has a median fitted/true Mg/Si of 1.35 with χ² and 1.18 with C-stat.
- Ca is detected in 90 of 112 practice flares and in R1, not in R2.
- Mg/Si against log10(XSM flux) has slope −0.059 ± 0.053, consistent with flat.

## Week 3: machine learning

**Splits:** whole orbits are held out for classification. The simulator batches use separate random seeds, so noisy copies never cross between training and testing.

**Simulator parameter ranges**

| Parameter | Range |
|---|---|
| Si line counts | 10-1000, log-uniform |
| Mg/Si, Al/Si | 0.3-1.5, 0.3-1.2 |
| Background scale | 0.8-1.2 |
| Exposure | the values among the training flares (8-128 s) |
| Continuum level and slope | 5th-95th percentile of fits to bright training flares |

**Flare vs non-flare, held-out orbits**

| Method | Accuracy |
|---|---|
| MLP | 96.5% |
| KNN (k = 5) | 93.0% |
| Week 1 rule | 64.1% |

The MLP wrongly calls the very long (441,000 s) real background a flare; KNN and the rule miss the weak real flare R2.

**Ratio prediction, mean absolute error on the simulator test batch (Mg/Si)**

| True Si counts | Network | C-stat |
|---|---|---|
| < 30 | 0.25 | 0.58 |
| 30-80 | 0.20 | 0.35 |
| 80-200 | 0.12 | 0.14 |
| > 200 | 0.067 | 0.062 |

C-stat failed on 7.5% of this batch (28% below 30 counts); errors are compared only where it succeeded. The network is better for faint flares, but its bias grows when the continuum is outside the training range, where C-stat adapts.

## Limitations
- Practice, test-bench and training spectra are simulated. R1 and R2 are the only real flares.
- Ratios are not corrected for detector efficiency, the likely reason Al/Si is above the published value for R1.
- The blind predictions cannot be scored here.

## Data sources
- Chandrayaan-2 CLASS data and calibration: ISRO, "Chandrayaan-2 Large Area Soft X-ray Spectrometer (CLASS): Calibration, in-flight performance and first results".
- Statistics background: XSPEC and Sherpa documentation on the C-statistic.
