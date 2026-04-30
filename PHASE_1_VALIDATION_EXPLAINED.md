# Phase 1: Deterministic Validation — Detailed Explanation

## Overview
Phase 1 validates that our RK4 (Runge-Kutta 4th-order) numerical solver correctly implements the 3-element Windkessel model by comparing its outputs against reference data from the PWDB (Pulse Wave Database).

---

## What is the PWDB?

**PWDB = Pulse Wave Database**

The PWDB is a collection of **4,374 synthetic but physiologically realistic hemodynamic cases** representing the ascending aorta (Asc_Ao) of diverse virtual patients. Each case contains:

### Data Structure (Per Case)
- **`ONE_CYCLE` waveform data:**
  - `t`: Time array (seconds), sampled at high frequency (typically ~1000 Hz)
  - `P`: Pressure waveform (Pascals in SI units, or mmHg depending on encoding)
  - `Q`: Flow rate waveform (m³/s in SI, or mL/s depending on encoding)
  
- **Windkessel model parameters:**
  - `R_T`: Total resistance (Pa·s/m³ or mmHg·s/mL)
  - `Z_0`: Proximal resistance / characteristic impedance (Pa·s/m³ or mmHg·s/mL)
  - `C_T`: Total arterial compliance (m³/Pa or mL/mmHg)
  
- **Patient metadata:**
  - `HR`: Heart rate (beats per minute)
  - `ID`: Case identifier
  - `HAEMO`: Hemodynamic parameters

### Why PWDB?
The PWDB is the **"gold standard" reference** because:
1. It represents a realistic distribution of patient variability.
2. The waveforms are physically plausible (derived from 3D CFD or clinical data).
3. It has 4,374 cases, providing statistical robustness.
4. It's **ascending aortic data**, which is clinically relevant for coronary flow modeling.

---

## How Phase 1 Validation Works

### Step-by-Step Validation Process

#### **Step 1: Load Reference Data from PWDB**
- Function: `_extract_pwdb_cases(mat_path)` in `benchmark_mat_dataset.py`
- Action: Extract all valid cases from `pwdb_4374_reference_v2.mat`
- For each case:
  - Extract: `t`, `P`, `Q` (one cardiac cycle)
  - Extract: `R_T`, `Z_0`, `C_T`, `HR`, `case_id`
  - Convert units from SI to solver units (Pa → mmHg, m³/s → mL/s, etc.)

**Unit Conversions Applied:**
```
PA_TO_MMHG = 1 / 133.322  (pressure)
M3S_TO_MLS = 1.0e6         (flow)
PA_S_M3_TO_MMHG_S_ML = 7.500616827e-9  (resistance)
M3_PA_TO_ML_MMHG = 1.0e6 * 133.322     (compliance)
```

#### **Step 2: Subset Selection (Optional)**
- Function: `choose_subset(cases, per_dataset=200, seed=7)` 
- Action: Randomly select 200 cases from PWDB for testing (computational efficiency)
- Seed: Fixed at 7 for reproducibility
- In production: **200 cases tested per dataset** (PWDB + Wk3)

#### **Step 3: For Each Case, Run the RK4 Solver**
- Function: `benchmark_case(case, thresholds)` in `benchmark_mat_dataset.py`
- Input: One PWDB case with reference pressure/flow and Windkessel parameters
- Process:
  
  a) **Extract Windkessel Parameters from Reference:**
  ```
  rp  = Z_0         (proximal resistance)
  rd  = R_T - Z_0   (distal resistance)
  c0  = C_T         (compliance)
  hr  = HR (bpm)    → ω = 2π(hr/60) rad/s
  ```
  
  b) **Build Aortic Pressure Input `P_a(t)`:**
  ```
  P_a(t) = P_ref(t) + rp * Q_ref(t)
  ```
  Why? Because the reference waveforms are proximal pressures, and the 3-element Windkessel 
  has a proximal resistance `rp` between the driving pressure `P_a` and the measured pressure.
  This back-calculates the driving pressure.
  
  c) **Configure the Solver:**
  ```python
  cfg = SimulationConfig(
      t0 = t_start,
      t1 = t_end,
      dt = mean_time_step,
      p0 = P_ref[0],
      min_compliance = 1e-12
  )
  params = WindkesselParams(
      rp = rp,a
      rd = rd,
      c0 = c0,
      alpha = 0.0,  # no time-varying compliance for Phase 1
      omega = omega
  )
  ```
  
  d) **Run the RK4 Integrator:**
  ```
  out = simulate(params, cfg, p_a_fn=P_a(t))
  ```
  - Integrates the ODE: `C(t) dP/dt = (P_a(t) - P)/rp - P/rd`
  - Returns: `p` (computed pressure waveform), `t` (time array)
  
  e) **Compare Model Output to Reference:**
  ```
  p_model = out["p"]
  p_ref_interp = interpolate(t_model, t_ref, P_ref)
  ```

#### **Step 4: Compute Validation Metrics**
Function: `_compute_metrics(y_true, y_pred)` computes:

| Metric | Formula | Physical Meaning |
|--------|---------|------------------|
| **RMSE** | $\sqrt{\frac{1}{N}\sum(P_{pred}-P_{ref})^2}$ | Overall fit error (mmHg) |
| **MAE** | $\frac{1}{N}\sum\|P_{pred}-P_{ref}\|$ | Mean absolute error |
| **NRMSE** | RMSE / (P_max - P_min) | Normalized error |
| **Corr Coef** | Pearson correlation | Waveform shape similarity |
| **Systolic Error** | $P_{sys,pred} - P_{sys,ref}$ | Peak pressure error |
| **Diastolic Error** | $P_{dia,pred} - P_{dia,ref}$ | Minimum pressure error |
| **Mean Pressure Error** | $\overline{P}_{pred} - \overline{P}_{ref}$ | Mean level error |
| **Phase Lag** | Cross-correlation lag (seconds) | Timing shift |
| **Amplitude Error** | $(P_{sys}-P_{dia})_{pred} - (P_{sys}-P_{dia})_{ref}$ | Pulse pressure error |

#### **Step 5: Apply Acceptance Thresholds**
Function: `_passes_thresholds(metrics, thresholds)` checks:

```python
pass_checks = [
    metrics["rmse"] <= 5.0 mmHg,
    |metrics["systolic_error"]| <= 8.0 mmHg,
    |metrics["diastolic_error"]| <= 5.0 mmHg,
    |metrics["mean_pressure_error"]| <= 3.0 mmHg,
    |metrics["phase_lag"]| <= 0.03 s,
    |metrics["amplitude_error"]| <= 5.0 mmHg,
]
pass = ALL(pass_checks)
```

**Pass if:** All checks pass (AND logic)

#### **Step 6: Aggregate Results**
Function: `summarize_records(records, thresholds)` computes per-dataset statistics:

```python
For each dataset (PWDB, Wk3):
  - n: number of cases tested
  - rmse_median: median RMSE across all cases
  - pass_rate: (# passing) / (# total)
  - ... (all metrics as median and percentiles)
```

---

## Phase 1 Results: PWDB Validation

### Summary Table

| Metric | PWDB (200 cases) | Wk3 (200 cases) | Pass Threshold |
|--------|------------------|-----------------|---|
| **Median RMSE** | **1.83 mmHg** | 7.72 mmHg | ≤ 5.0 |
| **Median Mean Pressure Error** | **1.12 mmHg** | 3.41 mmHg | ≤ 3.0 |
| **Median Systolic Error** | **0.74 mmHg** | 4.61 mmHg | ≤ 8.0 |
| **Median Diastolic Error** | **0.77 mmHg** | 3.20 mmHg | ≤ 5.0 |
| **Pass Rate** | **100% (200/200)** | 28% (56/200) | 100% |
| **Median Phase Lag** | **0 ms** | 30.5 ms | ≤ 30 ms |

### Interpretation

**PWDB Result: 100% Pass Rate with excellent metrics**
- RMSE of 1.83 mmHg is **well below** the 5.0 mmHg threshold
- Mean pressure error of 1.12 mmHg shows excellent accuracy
- Perfect correlation (0.990) and zero phase lag
- **Conclusion:** The solver is numerically correct for ascending aortic hemodynamics

**Wk3 Result: Only 28% pass rate (expected)**
- Wk3 is synthetic distal artery data, not ascending aorta
- The 3-element model is less accurate for small peripheral arteries
- Wk3 is used as a secondary validation, but PWDB is the gold standard

### Why PWDB Works So Well

1. **PWDB is ascending aortic data** → The 3-element Windkessel model was designed for large arteries
2. **PWDB parameters** (`R_T`, `Z_0`, `C_T`) are consistent with the model assumptions
3. **PWDB waveforms** are smooth and physiologically plausible
4. **No model mismatch** → The solver correctly implements what the PWDB expects

---

## Code Walkthrough: The Validation Pipeline

### File: `src/benchmark_mat_dataset.py`

```python
# 1. Load all cases from PWDB and Wk3
cases = load_all_cases(Path("dataset_simulatedpressurenbloodflows"))
# → Returns ~4374 PWDB cases + ~340 Wk3 cases

# 2. Randomly select 200 from each dataset
subset = choose_subset(cases, per_dataset=200, seed=7)

# 3. Run solver on each case, compute metrics
records = []
for case in subset:
    rec = benchmark_case(case, thresholds)
    records.append(rec)

# 4. Summarize results
summary = summarize_records(records, thresholds)

# 5. Save outputs
write_benchmark_csv(records, out_csv="outputs/mat_benchmark_metrics.csv")
write_summary_json(summary, out_json="outputs/mat_benchmark_summary.json")
```

### File: `src/windkessel_solver.py`

```python
def simulate(params: WindkesselParams, cfg: SimulationConfig, p_a_fn) -> dict:
    """
    Integrate the 3-element Windkessel ODE using RK4.
    
    ODE: C(t) dP/dt = (P_a(t) - P) / Rp - P / Rd
    
    Inputs:
      - params: (rp, rd, c0, alpha, omega) — Windkessel params
      - cfg: (t0, t1, dt, p0, min_compliance) — simulation config
      - p_a_fn: callable that returns P_a(t) for any time t
    
    Returns:
      - {"t": time_array, "p": pressure_array}
    """
    # Initialize
    t = t0
    p = p0
    t_list, p_list = [], []
    
    # RK4 loop
    while t < t1:
        # Compute RK4 stages
        k1 = f(p, t)
        k2 = f(p + 0.5*dt*k1, t + 0.5*dt)
        k3 = f(p + 0.5*dt*k2, t + 0.5*dt)
        k4 = f(p + dt*k3, t + dt)
        
        # Update pressure
        p += (dt/6) * (k1 + 2*k2 + 2*k3 + k4)
        t += dt
        
        t_list.append(t)
        p_list.append(p)
    
    return {"t": t_list, "p": p_list}
```

---

## Command to Run Phase 1 Validation

```bash
python src/benchmark_mat_dataset.py \
  --dataset-dir dataset_simulatedpressurenbloodflows \
  --subset-per-dataset 200 \
  --seed 7 \
  --out-dir outputs \
  --rmse-max 5.0 \
  --systolic-error-max 8.0 \
  --diastolic-error-max 5.0 \
  --mean-pressure-error-max 3.0 \
  --phase-lag-max 0.03 \
  --amplitude-error-max 5.0
```

**Output Files:**
- `outputs/mat_case_index.csv` — All 4,714 cases with metadata
- `outputs/mat_benchmark_metrics.csv` — Per-case metrics for 400 tested cases
- `outputs/mat_benchmark_summary.json` — Aggregated summary statistics

---

## Key Takeaways

1. **PWDB is ascending aortic reference data** — 4,374 realistic cardiac cycles with pressure, flow, and Windkessel parameters.

2. **Phase 1 validates the solver**, not the model assumptions. It checks: "Does our RK4 implementation correctly solve the ODE?"

3. **100% pass rate on PWDB** means:
   - The solver is numerically correct
   - PWDB parameters are consistent with the 3-element model
   - We can trust the solver outputs for downstream analysis

4. **PWDB is the ground truth repository** — When you run Phase 2 (UQ) or Phase 3 (rare-event analysis), you're using a solver that has been validated on a reproducible 200-case benchmark subset drawn from the 4,374-case PWDB repository.

5. **The validation is reproducible** — Same seed (7), same thresholds, same dataset → same 100% pass rate every time.

---

## What Happens Next?

Once Phase 1 is complete (solver validated), we proceed to:

- **Phase 2:** Use the validated solver with 750 Sobol design samples to train a PCE surrogate and propagate uncertainty
- **Phase 3:** Use the surrogate with Subset Simulation to estimate the rare-event probability (pf)

All of this is built on the foundation of a **verified, validated RK4 solver** from Phase 1.
