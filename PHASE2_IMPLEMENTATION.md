# Phase 2: Surrogate-Based Waveform Uncertainty Quantification

## Overview

Phase 2 implements output-focused uncertainty quantification using Polynomial Chaos Expansion (PCE) surrogates to efficiently characterize pressure and flow waveform variability due to input parameter uncertainty.

**Goal:** Quantify how parametric uncertainty (Rp, Rd, C₀, α) propagates to predicted waveforms and scalar clinical outputs (FFR, SBP, DBP).

---

## Architecture

### 1. Surrogate Generation (`surrogate_generation.py`)

**Purpose:** Build a design-of-experiments dataset for PCE training.

**Key components:**
- **Sobol/LHS sampling**: Generate quasi-random samples in parameter space using low-discrepancy sequences
  - Sobol: Better space-filling than random; ideal for smooth surrogates
  - LHS: Latin Hypercube; fallback if Sobol shows issues
- **Design set size**: 750–1000 samples (user configurable)
- **Solver execution**: Run full coronary cycle simulation for each sample
- **Output extraction**: Collect scalar metrics (Q_mean, P_sys, P_dia, P_mean, FFR) for each sample

**Outputs:**
```
outputs/
├── uq_design_set.csv           # Design matrix + outputs (750 x 11)
├── uq_design_samples.npy       # Raw scaled samples
├── uq_design_metadata.json     # Sampling metadata
└── uq_design_failed_idx.npy    # Failed sample indices (if any)
```

**Column mapping (uq_design_set.csv):**
- **Inputs:** radius_mm, r0, compliance, hr, p_mean (5 params)
- **Outputs:** q_mean_ml_min, p_sys, p_dia, p_mean_out, ffr, q_mean_normalized (6 metrics)

---

### 2. UQ Analysis (`uq_analysis.py`)

**Purpose:** Train PCE surrogate and compute uncertainty quantification statistics.

**Key components:**

#### PCE Surrogate Training
- **Polynomial degree:** 3 (default; tunable)
- **Basis:** Hermite polynomials (best for Gaussian-like distributions)
- **Fitting method:** Least-squares collocation
- **Basis size:** ~56 terms for 5-dimensional input, degree 3
- **Training samples:** All design set samples

#### Uncertainty Quantification
- **MC sampling:** 10,000 samples from prior distributions
- **Surrogate prediction:** Evaluate PCE at MC samples (cheap)
- **Statistics computed:**
  - Mean, median, std
  - Percentiles (5th, 25th, 75th, 95th)
  - Bounds (min, max)

#### Sensitivity Analysis
- **Method:** Rank-based Spearman correlation
- **Interpretation:** Which input most correlates with output variability?
- **Visualization:** Sensitivity bar charts by output

**Outputs:**
```
outputs/
├── uq_surrogate_results.json   # UQ statistics + sensitivities + variances
├── uq_mc_predictions.csv       # 10k MC predictions (for external analysis)
└── uq_summary.png              # Summary visualization (6 subplots)
```

---

## Workflow

### Step 1: Generate Design Set

```bash
python src/surrogate_generation.py 750 sobol
```

**Parameters:**
- `n_samples` (750): Number of design points
- `method` ("sobol"): Sampling technique

**Time:** ~5–15 minutes (depending on system and solver speed)

**Output:** `outputs/uq_design_set.csv` (750 rows × 11 columns)

### Step 2: Train Surrogate + Compute UQ

```bash
python src/uq_analysis.py
```

**Steps:**
1. Load design set
2. Train PCE surrogate
3. Generate 10k MC samples from prior distributions
4. Evaluate surrogate at MC samples
5. Compute statistics
6. Create visualizations

**Time:** ~1–2 minutes

**Output:** Summary JSON + CSV + PNG

### Combined: Full Pipeline

```bash
python src/phase2_pipeline.py \
  --n-samples 750 \
  --method sobol \
  --seed 42 \
  --output-dir outputs
```

**Optional flags:**
- `--skip-design`: Use existing design set (skip Step 1)
- `--quiet`: Suppress progress messages

**Time:** ~10–20 minutes total

---

## Output Interpretation

### `uq_surrogate_results.json`

Structure:
```json
{
  "uq_stats": {
    "q_mean_ml_min": {
      "mean": 245.3,
      "std": 35.2,
      "p5": 185.4,
      "p95": 305.2,
      ...
    },
    "p_sys": { ... },
    ...
  },
  "sensitivities": {
    "q_mean_ml_min": {
      "radius_mm": { "spearman_rho": 0.42, "p_value": 1e-8 },
      "r0": { "spearman_rho": -0.18, "p_value": 0.003 },
      ...
    },
    ...
  },
  "variances": { ... },
  "surrogate_config": { ... }
}
```

**Interpretation:**
- **Mean ± Std:** Central tendency and spread
- **p5, p95:** 90% confidence interval
- **Spearman rho:** Correlation strength (-1 to 1)
  - |rho| > 0.3: Moderate influence
  - |rho| > 0.5: Strong influence

### `uq_summary.png`

**Layout (2 rows × 3 columns):**
- **Row 1:** Distribution of each scalar output (Q_mean, P_sys, P_dia)
- **Row 2:** Sensitivity rankings (which input dominates each output?)

---

## Model Assumptions

### Input Distributions (Frozen)

From [Li et al., CFD study]:
- **Rp (proximal resistance):** ~10% of R_total, distributed normally
- **Rd, C₀, α:** Normal / Lognormal distributions (see `reliability.py:DistributionConfig`)

### Parametric Range

| Parameter | Mean | Bounds | Distribution |
|-----------|------|--------|--------------|
| radius_mm | 1.5 | [0.4, 3.0] | Normal (σ=0.25) |
| r0 | 0.5 | [0.02, 5.0] | Lognormal (σ_log=0.3) |
| compliance | 0.002 | [2e-4, 2e-2] | Lognormal (σ_log=0.25) |
| hr | 70 | [40, 140] | Normal (σ=10) |
| p_mean | 95 | [60, 170] | Normal (σ=10) |

### Model Structure

- **ODE:** C(t) dP/dt = Q_in - Q_out
- **Time-varying compliance:** C(t) = C₀(1 + α sin(ωt))
- **Nonlinear microvascular resistance:** R_d(Q) = r₀(1 + α/(Q + ε))

---

## Validation & Diagnostics

### Design Set Quality

Check `uq_design_metadata.json`:
```json
{
  "n_completed": 745,
  "n_failed": 5,
  "method": "sobol",
  "param_names": ["radius_mm", "r0", "compliance", "hr", "p_mean"]
}
```

**Acceptable failure rate:** < 1% (a few failed samples are normal)

### PCE Accuracy

Train/test split (optional refinement):
```python
# In uq_analysis.py, after training:
y_pred_train = surrogate.predict(X_design)
rmse_train = np.sqrt(np.mean((y_true - y_pred_train)**2))
```

If RMSE is large relative to output std, increase polynomial degree or design set size.

### Surrogate Validation

To validate PCE against held-out test samples:
```bash
# Reserve 10% of design set for testing
n_test = int(0.1 * len(design_df))
design_train = design_df.iloc[:-n_test]
design_test = design_df.iloc[-n_test:]

# Train on 90%, evaluate on 10%
surrogate = train_pce_surrogate(design_train, ...)
y_pred = surrogate.predict(design_test[["radius_mm", ...]].values)
```

---

## Next Steps (Phase 2 Refinement)

1. **Waveform-level UQ** (optional):
   - Extend to full P(t), Q(t) time series
   - Compute percentile envelopes over cardiac cycle
   - FPCA decomposition of waveform modes

2. **Confidence bands**:
   - Compute simultaneous confidence regions over time
   - Account for correlation structure across cycle

3. **Sensitivity expansion**:
   - Time-resolved Sobol indices: S_i(t) over cycle
   - Identify which parameters drive systole vs. diastole variation

4. **Rare-event alignment** (for Phase 3):
   - Define rare-event threshold based on clinical criteria
   - Cross-check rare-event probabilities from Subset Simulation with surrogate-based estimates

---

## Files Reference

| File | Purpose |
|------|---------|
| `surrogate_generation.py` | Design set generation + solver execution |
| `uq_analysis.py` | PCE training + UQ computation |
| `phase2_pipeline.py` | Orchestration script (run this) |
| `config/experiment_config.json` | Model + simulation parameters |
| `requirements.txt` | Dependencies (includes `chaospy`) |

---

## Troubleshooting

### Error: `ModuleNotFoundError: No module named 'chaospy'`

**Fix:**
```bash
pip install -r requirements.txt
```

### Error: `Design set not found`

**Fix:** Run Step 1 first:
```bash
python src/surrogate_generation.py 750 sobol
```

### PCE training slow / memory error

**Fix:** Reduce design set size:
```bash
python src/surrogate_generation.py 500 sobol
```

### Few failed samples in design set

**Normal.** Solver occasionally fails for extreme parameter combinations. Acceptable if < 10 failures out of 750 samples.

---

## References

- **PCE method:** Xiu & Karniadakis (2002), "The Wiener-Askey polynomial chaos for stochastic differential equations"
- **Sobol sequence:** Sobol' (1967), "On the distribution of points in a cube and the approximate evaluation of integrals"
- **Clinical metrics:**
  - FFR: Fractional Flow Reserve (benchmark ≈ 0.75)
  - SBP/DBP: Systolic/Diastolic blood pressure
  - Q_mean: Mean coronary flow (mL/min)
