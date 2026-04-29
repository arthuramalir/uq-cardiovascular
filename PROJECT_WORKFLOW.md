# Complete Project Workflow: Three Phases

## Project Summary

**Title:** Risk-Aware Cardiovascular Modeling via Rare Event Simulation  
**Objective:** Transform a deterministic coronary Windkessel model into a risk-aware tool that quantifies the probability of rare clinical events.

**Approach:** Three sequential phases building from validation → UQ → reliability analysis

---

# PHASE 1: DETERMINISTIC VALIDATION

## Goal
Verify that the RK4 numerical solver correctly implements the 3-element Windkessel ODE before proceeding to uncertainty analysis.

## Process

### Input Data
- **PWDB (Pulse Wave Database):** 4,374 synthetic ascending aortic pressure and flow waveforms
- **Reference Parameters:** For each case: $R_T$, $Z_0$, $C_T$, HR, and one cardiac cycle of $P(t)$ and $Q(t)$

### Validation Steps
1. **Load** reference waveforms from `pwdb_4374_reference_v2.mat`
2. **Extract** Windkessel parameters: $R_p = Z_0$, $R_d = R_T - Z_0$, $C_0 = C_T$
3. **Reconstruct** aortic driving pressure: $P_a(t) = P_{ref}(t) + R_p \cdot Q_{ref}(t)$
4. **Run RK4 Solver** with extracted parameters on the reconstructed driving pressure
5. **Compare** solver output pressure to reference pressure
6. **Compute Metrics:**
   - RMSE, MAE, correlation coefficient
   - Systolic/diastolic/mean pressure errors
   - Phase lag, amplitude error
7. **Check Acceptance Thresholds:**
   - RMSE ≤ 5.0 mmHg
   - |Systolic Error| ≤ 8.0 mmHg
   - |Diastolic Error| ≤ 5.0 mmHg
   - |Mean Pressure Error| ≤ 3.0 mmHg
   - |Phase Lag| ≤ 0.03 s
   - |Amplitude Error| ≤ 5.0 mmHg

### Command
```bash
python src/benchmark_mat_dataset.py \
  --dataset-dir dataset_simulatedpressurenbloodflows \
  --subset-per-dataset 200 \
  --seed 7 \
  --out-dir outputs
```

### Output Files
- `outputs/mat_case_index.csv` — All ~4,714 cases with metadata
- `outputs/mat_benchmark_metrics.csv` — Per-case validation metrics
- `outputs/mat_benchmark_summary.json` — Aggregated results

### Key Results
| Metric | Value |
|--------|-------|
| **PWDB Pass Rate** | **100%** (200/200 cases) |
| **Median RMSE** | **1.83 mmHg** |
| **Median Mean Pressure Error** | **1.12 mmHg** |
| **Median Correlation** | **0.990** |
| **Conclusion** | ✅ Solver is validated and ready for UQ |

### Mathematical Background

**3-Element Windkessel ODE:**
$$C(t)\frac{dP(t)}{dt} = \frac{P_a(t)-P(t)}{R_p} - \frac{P(t)}{R_d}$$

**RK4 Integration (one time step from $t_n$ to $t_{n+1} = t_n + \Delta t$):**
$$\begin{aligned}
k_1 &= F(P_n,t_n)\\
k_2 &= F\big(P_n + \tfrac{\Delta t}{2}k_1, t_n + \tfrac{\Delta t}{2}\big)\\
k_3 &= F\big(P_n + \tfrac{\Delta t}{2}k_2, t_n + \tfrac{\Delta t}{2}\big)\\
k_4 &= F(P_n + \Delta t\,k_3, t_n + \Delta t)\\
P_{n+1} &= P_n + \tfrac{\Delta t}{6}(k_1 + 2k_2 + 2k_3 + k_4)
\end{aligned}$$

where $F(P,t) = \frac{1}{C(t)}\left(\frac{P_a(t)-P}{R_p} - \frac{P}{R_d}\right)$

### Key Files
- **Validation Code:** `src/benchmark_mat_dataset.py`
- **Solver Code:** `src/windkessel_solver.py`
- **Reference Data:** `dataset_simulatedpressurenbloodflows/pwdb_4374_reference_v2.mat`

---

# PHASE 2: SURROGATE-BASED UNCERTAINTY QUANTIFICATION (UQ)

## Goal
Build a fast Polynomial Chaos Expansion (PCE) surrogate of the Windkessel model and characterize how uncertain inputs propagate through to outputs.

## Process

### 2.1 Design Phase: Sobol Sampling

**Objective:** Generate a space-filling design to train the surrogate efficiently

**Steps:**
1. Define 5 uncertain input parameters:
   - $R_p$ (proximal resistance, mmHg·s/mL)
   - $R_d$ (distal resistance, mmHg·s/mL)
   - $C_0$ (compliance, mL/mmHg)
   - $HR$ (heart rate, bpm)
   - $P_{mean}$ (mean aortic pressure, mmHg)

2. Assign distributions (e.g., Uniform or Normal)

3. Generate 750 Sobol low-discrepancy samples in 5D parameter space
   - Sobol ensures space-filling coverage
   - Better convergence than Monte Carlo

**Output:** `uq_design_set.csv` with 750 sample parameter sets

### 2.2 Surrogate Training: PCE

**Objective:** Train a fast polynomial surrogate from 750 solver runs

**Steps:**
1. **Run Solver 750 times:** Execute `windkessel_solver.py` with each Sobol sample
   - Input: Each of 750 parameter sets
   - Output: Scalar outputs per case:
     - $Q_{mean}$ (mean coronary flow, mL/min)
     - $P_{sys}$ (systolic pressure, mmHg)
     - $P_{dia}$ (diastolic pressure, mmHg)
     - $FFR$ (fractional flow reserve proxy)

2. **Fit PCE Model (degree 3):**
   $$\hat{Y}(X) = \sum_{\alpha \in \mathcal{A}} c_\alpha \Psi_\alpha(X)$$
   
   - $X$ = input parameters (5D vector)
   - $\Psi_\alpha$ = orthonormal polynomial basis (Legendre, Hermite, etc.)
   - $c_\alpha$ = regression coefficients (estimated via OLS)
   - Degree = 3 (truncated total degree)

3. **Validation:** Cross-check PCE against held-out solver evaluations

**Output:** PCE coefficients stored in `uq_surrogate_results.json`

### 2.3 UQ Propagation: Monte Carlo on Surrogate

**Objective:** Characterize output distributions and identify key parameter drivers

**Steps:**
1. **Sample Prior:** Draw $M = 10,000$ Monte Carlo samples from the parameter distributions

2. **Fast Evaluation:** Evaluate PCE surrogate $\hat{Y}(x^{(j)})$ for each of 10,000 samples
   - **Speed:** ~10,000 evaluations in seconds (vs. hours/days if running the solver)
   - **Speedup:** ~130× faster than direct Monte Carlo on solver

3. **Compute Statistics:**
   $$\mu_Y \approx \frac{1}{M}\sum_{j=1}^M \hat{Y}(x^{(j)})$$
   $$\sigma_Y^2 \approx \frac{1}{M-1}\sum_{j=1}^M (\hat{Y}(x^{(j)}) - \mu_Y)^2$$
   $$P5, P50, P95 = \text{empirical percentiles}$$

4. **Sensitivity Analysis:** Compute Spearman rank correlations
   $$\rho(X_i, Y) = \text{Spearman correlation between input } i \text{ and output } Y$$

**Output:** `uq_surrogate_results.json` with statistics and sensitivities

### Command
```bash
python src/main.py --profile=uq_surrogate
```

### Key Results

| Output | Mean | Std | p5 | p95 | Top Driver |
|--------|------|-----|----|----|-----------|
| $Q_{mean}$ (mL/min) | 3189 | 1117 | 1575 | 5193 | $p_{mean}$ (ρ=0.726) |
| $P_{sys}$ (mmHg) | 84.4 | 7.1 | 73.4 | 96.5 | $p_{mean}$ (ρ=0.888) |
| $P_{dia}$ (mmHg) | 76.3 | 8.3 | 62.9 | 90.0 | $p_{mean}$ (ρ=0.760) |
| $FFR$ proxy | 0.848 | 0.049 | 0.760 | 0.917 | $radius$ (ρ=0.561) |

### Interpretation
- **Efficiency Gain:** Achieved 130× speedup vs. direct Monte Carlo
- **Mean pressure dominates:** $P_{mean}$ is the #1 driver for flow and pressure outputs
- **FFR is geometry-driven:** Vessel radius and distal resistance are top drivers
- **Ready for Phase 3:** Surrogate is fast and accurate enough for rare-event sampling

### Mathematical Background

**Polynomial Chaos Basis:** For each multi-index $\alpha = (\alpha_1, \ldots, \alpha_5)$:
$$\Psi_\alpha(X) = \psi_{\alpha_1}(X_1) \cdots \psi_{\alpha_5}(X_5)$$
where $\psi_k$ are orthonormal univariate polynomials.

**Sobol Indices (Variance Decomposition):**
$$S_i = \frac{\text{Var}[\mathbb{E}[Y|X_i]]}{\text{Var}[Y]} \quad \text{(first-order effect of } X_i \text{)}$$

### Key Files
- **UQ Code:** `src/reliability.py` (functions for PCE training and UQ)
- **Driver Code:** `src/drivers.py` (parameter sampling)
- **Main Orchestration:** `src/main.py`

### Output Files
- `outputs/uq_design_set.csv` — 750 Sobol samples
- `outputs/uq_surrogate_results.json` — PCE coefficients and UQ stats
- `outputs/uq_surrogate_metrics.csv` — Per-sample outputs from solver runs

---

# PHASE 3: RARE-EVENT RELIABILITY ANALYSIS

## Goal
Estimate the probability that the model produces an extreme clinical event (inadequate coronary flow) using Subset Simulation for computational efficiency.

## Process

### 3.1 Define the Failure Event

**Failure Criterion:**
$$F = \{X : Q_{mean}(X) < 150 \text{ mL/min}\}$$

**Interpretation:** Coronary flow is critically low (inadequate perfusion)

**Probability to Estimate:**
$$p_f = \mathbb{P}(Q_{mean} < 150) = \int \mathbf{1}_F(x) \pi(x) dx$$

### 3.2 Subset Simulation Algorithm

**Problem:** Direct Monte Carlo would need ~10 million samples to accurately estimate $p_f \approx 10^{-7}$ (inefficient)

**Solution:** Decompose into intermediate events with higher probabilities

**Subset Simulation Steps:**

1. **Initial Sampling (Level 0):**
   - Sample $N = 2000$ from prior distribution
   - Evaluate $Q_{mean}$ for each (using PCE surrogate, fast!)
   - Sort by $Q_{mean}$ value
   - Define threshold $b_1$ such that ~50% are below: $b_1 \approx \text{median}(Q_{mean})$
   - Acceptance rate: $p_1 \approx 0.5$

2. **Level 1:**
   - Subsample from the $\approx 1000$ cases that satisfied $Q_{mean} < b_1$
   - Use MCMC (Metropolis) to generate $N = 2000$ conditional samples from the failure region
   - Define new threshold $b_2$ such that $p_0 \approx 0.5$ of Level 1 samples are below
   - Conditional acceptance rate: $p_2 = \frac{\# \text{below } b_2}{2000} \approx 0.5$

3. **Levels 2–7:** Repeat cascading process
   - Each level focuses on the tail more tightly
   - Sample size per level: 2000 (constant)
   - Target acceptance rate: $p_0 \approx 0.5$ (tunable)

4. **Final Level (Level 7):**
   - Generate 2000 conditional samples
   - **1487 satisfy $Q_{mean} < 150$** (final failure threshold)
   - Estimate: $(1487/2000) \approx 0.744$ of the Level 7 population is in failure

**Failure Probability Estimate:**
$$\hat{p}_f = \prod_{j=1}^7 \hat{p}_j = 0.564 \times 0.520 \times 0.473 \times \cdots \times 0.744 = 7.435 \times 10^{-7}$$

### 3.3 Sensitivity Analysis in Rare-Event Region

**Objective:** Identify which parameters drive the rare event

**Method:** Compute Spearman correlations between inputs and outputs in the final-level failure population

**Results (7 levels, 2000 samples/level):**

| Driver | Spearman ρ | Interpretation |
|--------|-----------|-----------------|
| **Vessel Radius** | **+0.438** | **#1 driver:** Small vessels → low flow |
| **Mean Pressure** | **+0.391** | **#2 driver:** Low mean pressure → low flow |
| **Downstream Resistance** | **-0.167** | Weak effect: Load on the system |
| Compliance | ≈ 0 | Negligible in failure region |
| Heart Rate | ≈ 0 | Negligible in failure region |

### Command
```bash
python src/main.py --profile=rare_event_coronary_flow
```

### Key Results

| Metric | Value |
|--------|-------|
| **Rare-Event Probability** | $p_f = 7.435 \times 10^{-7}$ |
| **Odds Ratio** | 1 in 1.35 million |
| **Subset Simulation Levels** | 7 (cascaded thresholds) |
| **Total Evaluations** | 14,000 (2000 per level) |
| **Computational Efficiency** | ~14k evals vs. ~10M direct MC |
| **Speedup vs. Direct MC** | ~700× |

### Output Files
- `outputs/rare_event_coronary_flow/rare_event_summary.json` — Final probability estimate, level data, sensitivities
- `outputs/rare_event_coronary_flow/rare_event_samples.csv` — Final-level sample parameters and outputs
- `outputs/rare_event_coronary_flow/pf_convergence.png` — Plot of convergence
- `outputs/rare_event_coronary_flow/q_mean_histogram.png` — Distribution of $Q_{mean}$ in failure region

### Mathematical Background

**Subset Simulation Decomposition:**
$$p_f = \prod_{j=1}^m p_j, \quad p_j = \mathbb{P}(F_j | F_{j-1})$$

where $F_0 = \Omega$ (entire space) and $F_m = F$ (failure region).

**MCMC Sampling (Metropolis):** At each level, seed from survivors and propose new samples via:
$$X^* = X + \sigma \cdot \mathcal{N}(0, 1)$$
with acceptance probability based on moving deeper into the failure region.

### Key Files
- **Subset Simulation:** `src/reliability.py`
- **Failure Definition:** `src/failure.py`
- **Main Driver:** `src/main.py`

---

## Full Project Workflow: Command Sequence

### Phase 1: Validation
```bash
# Validate solver against PWDB
python src/benchmark_mat_dataset.py \
  --dataset-dir dataset_simulatedpressurenbloodflows \
  --subset-per-dataset 200 \
  --seed 7 \
  --out-dir outputs
```
**Expected Output:** 100% pass rate on PWDB

### Phase 2: UQ & Surrogate
```bash
# Build surrogate and propagate uncertainty
python src/main.py --profile=uq_surrogate --seed=42
```
**Expected Output:** `uq_surrogate_results.json` with statistics and sensitivities

### Phase 3: Rare-Event Analysis
```bash
# Estimate rare-event probability
python src/main.py --profile=rare_event_coronary_flow --seed=123
```
**Expected Output:** `rare_event_summary.json` with $p_f = 7.435 \times 10^{-7}$

---

## Project Outputs & Artifacts

### Locked References (for reproducibility)
- `outputs/reference_numbers_table.csv` — Human-readable table of all key results
- `outputs/analysis_artifact_lock.json` — SHA-256 checksums of all output files

### Phase 1 Artifacts
- `outputs/mat_benchmark_summary.json` — Validation results (100% pass rate on PWDB)

### Phase 2 Artifacts
- `outputs/uq_surrogate_results.json` — PCE coefficients, output statistics, sensitivities
- `outputs/uq_design_set.csv` — 750 Sobol samples used for training

### Phase 3 Artifacts
- `outputs/rare_event_coronary_flow/rare_event_summary.json` — Probability estimate, level data
- `outputs/rare_event_coronary_flow/rare_event_samples.csv` — Final-level samples

---

## Key Insights

1. **Phase 1 (Validation):** ✅ **100% pass rate on PWDB**
   - Solver is numerically correct for ascending aortic hemodynamics

2. **Phase 2 (UQ):** ✅ **Mean pressure dominates, 130× speedup**
   - PCE surrogate enables fast uncertainty propagation
   - Identified key sensitivity drivers

3. **Phase 3 (Rare-Event):** ✅ **pf = 7.435 × 10⁻⁷ (1 in 1.35 million)**
   - Subset Simulation efficiently finds the needle in the haystack
   - Vessel geometry is the #1 driver of rare events

---

## How to Extend This Project

### Clinical Validation
- Compare model predictions with actual patient outcomes
- Calibrate input distributions from patient data

### Waveform-Level UQ
- Extend UQ from scalar outputs (Q_mean) to entire pressure/flow waveforms
- Higher-dimensional uncertainty quantification

### Multi-Site Modeling
- Extend from ascending aorta to coronary arteries (left main, LAD, LCx, RCA)
- Multi-scale hemodynamic modeling

### Personalized Risk Stratification
- Use posterior samples to identify high-risk patient phenotypes
- Bayesian inverse problem: calibrate model to individual patient data

---

## Configuration & Parameters

### Phase 1 Thresholds (Validation)
```
RMSE ≤ 5.0 mmHg
|Systolic Error| ≤ 8.0 mmHg
|Diastolic Error| ≤ 5.0 mmHg
|Mean Pressure Error| ≤ 3.0 mmHg
|Phase Lag| ≤ 0.03 s
|Amplitude Error| ≤ 5.0 mmHg
```

### Phase 2 Parameters (UQ)
```
Design Size: 750 Sobol samples
PCE Degree: 3
MC Samples: 10,000 (for statistics)
```

### Phase 3 Parameters (Reliability)
```
Subset Simulation Levels: 7
Samples per Level: 2000
Target Acceptance Rate: ~0.5 (per level)
Failure Threshold: Q_mean < 150 mL/min
```

---

## Reproducibility

All results are locked to specific code versions and parameter sets. To reproduce:

```bash
# Exact reproduction
python src/benchmark_mat_dataset.py --seed=7  # Phase 1
python src/main.py --profile=uq_surrogate --seed=42  # Phase 2
python src/main.py --profile=rare_event_coronary_flow --seed=123  # Phase 3
```

Outputs are saved with SHA-256 checksums in `outputs/analysis_artifact_lock.json`.

---

## Contact & References

- **Project:** Risk-Aware Cardiovascular Modeling via Rare Event Simulation
- **Author:** [Your Name]
- **Institution:** Columbia University
- **Course:** FEM II, Spring 2026

### Key Papers/Methods
- Subset Simulation: Au & Beck (2001)
- Polynomial Chaos: Xiu & Karniadakis (2002)
- Windkessel Modeling: Stergiopulos et al. (1992)
