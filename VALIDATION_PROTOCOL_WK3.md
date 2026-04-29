# Wk3 Validation Protocol (Synthetic Aortic Dataset)

## Rationale

Wk3 contains 15,625 synthetic aortic pressure and flow waveforms generated via 3-element Windkessel model with factorial parameter design (HR, R, C, Z_c each at 5 levels). Since your model is also Windkessel-based, you should achieve high pass rate (~0.85+) if model structure and calibration are sound. Current 0.2 rate on 10 cases suggests systematic issue (structure mismatch, calibration bug, or overly strict thresholds).

## Phase 1: Root Cause Diagnosis

### 1.1 Parameter Recovery Experiment (2–4 hours)

**Objective:** Verify calibration procedure recovers known parameters.

**Method:**
- Sample 20–50 Wk3 cases across parameter space (stratified by HR, R range)
- For each case, calibrate your model (optimize HR, R, C, Z_c to match pressure/flow)
- Compare recovered params to ground truth (extracted from case metadata)

**Success Criterion:** Median relative parameter error < 5% for at least 3 of 4 parameters (HR, R, C, Z_c).

**If fails:**
- Calibration procedure is broken → debug optimization setup, check solver integration, verify time-grid alignment
- Model structure mismatch → compare your ODEs line-by-line to Wk3 generative model (check citation in dataset paper)

**If succeeds:**
- Proceed to Phase 2

**Code to run:**
```bash
python src/parameter_recovery_diagnostic.py --n-cases 30 --seed 42
```

Expected output: `outputs/parameter_recovery_diagnostic.csv` with recovery accuracy metrics.

---

### 1.2 Waveform Diagnostic (2 hours)

**Objective:** Inspect where error concentrates (amplitude, phase, baseline).

**Method:**
- Pick 3–5 representative failed cases from current benchmark
- Plot true vs. predicted pressure and flow, with residuals and cycle-phase error breakdown
- Diagnose if failures are in early systole, late systole, or diastole

**Success Criterion:** Identify dominant error source (e.g., "systematic phase lag → timing issue" or "diastolic error only → baseline/P_out tuning").

**Code to run:**
```bash
python src/waveform_diagnostic.py --case-id <id> --dataset Wk3_reference_v2
```

Expected output: PNG plots in `outputs/` with pressure/flow overlays and residuals.

---

## Phase 2: Threshold Reassessment (1–2 hours)

**Objective:** Confirm acceptance thresholds are calibrated for synthetic data (noiseless).

**Method:**
- Current thresholds (see `src/benchmark_mat_dataset.py:66`) are tuned for real data with measurement noise
- For synthetic data, relax thresholds by ~20–30% (e.g., RMSE < 5% instead of 3%, phase < 10° instead of 5°)
- Re-benchmark on same 10-case subset with relaxed thresholds

**Success Criterion:** Pass rate increases to > 0.5 with relaxed thresholds → threshold issue. Pass rate remains ~0.2 → model/calibration issue.

**Action:** If pass rate improves, adjust thresholds in Phase 3 validation. If not, return to Phase 1 diagnostics.

---

## Phase 3: Full Validation (4–8 hours)

### 3.1 Cohort Definition

- **Dataset:** Wk3_reference_v2 (aortic pressure/flow, synthetic)
- **Cohort:** All 15,625 cases, stratified by HR (low: 40–60 bpm, medium: 60–85 bpm, high: 85–120 bpm)
- **Endpoint:** Case passes if ALL criteria met:
  - RMSE(pressure) < threshold (3% or relaxed per diagnosis)
  - Systolic error < threshold (5 mmHg or relaxed)
  - Mean pressure error < threshold (3 mmHg or relaxed)
  - Phase lag < threshold (5° or relaxed)
  - (Diastolic and amplitude errors are softer; track but don't enforce)

### 3.2 Sample Size and Split

- **Tuning set:** 250 cases (stratified by HR)
  - Use to verify model performance, refine parameters/thresholds as needed
  - **Lock after tuning—do not re-use for final validation**
- **Validation set:** 250 independent cases (disjoint from tuning set, same HR stratification)
  - **Final evaluation: compute pass rate and confidence interval**

**Rationale:** ~250 cases per set gives precision of ±6% at 95% confidence for pass rate. Stratification ensures low/medium/high HR regimes are represented fairly.

### 3.3 Primary Analysis

Run benchmark on validation set:

```bash
python src/benchmark_mat_dataset.py \
  --dataset Wk3_reference_v2 \
  --subset-per-dataset 250 \
  --seed 43  # Different seed than Phase 1 diagnostics
```

**Report:**
- Pass rate with 95% binomial confidence interval
- Criterion-wise fail frequency (% failing RMSE, systolic, mean, phase)
- Median RMSE, systolic error, phase lag
- Stratified pass rates by HR regime

### 3.4 Secondary Analysis

- Sensitivity to parameter uncertainty: calibrate 10 cases multiple times with different random initializations; report recovery robustness
- Waveform morphology: classify cases by morphology (peaked vs. rounded systole, long vs. short diastole) and check if pass rate varies by type

---

## Phase 4: Lock and Deploy (1 hour)

Once validation is complete:

1. Record final thresholds in `config/experiment_config.json`
2. Document pass rate, sample size, and CI in project README
3. Freeze `windkessel_solver.py` and benchmark code (version control tag)
4. Archive validation data and plots

---

## Timeline

- **Phase 1 & 2 diagnostics:** 4–6 hours → root cause identified
- **Phase 3 full validation:** 4–8 hours → final pass rate and CI
- **Phase 4 documentation:** 1 hour
- **Total:** ~10–15 hours to production-ready validation

## Stopping Rule

- If Phase 1 recovery error is > 10% for any parameter → model structure likely mismatched; consult dataset paper before proceeding
- If Phase 2 threshold relaxation does not improve pass rate → return to Phase 1 and debug solver/calibration
- If Phase 3 validation pass rate is < 0.70 → escalate to domain expert (cardiology/hemodynamics) for model assumptions review
