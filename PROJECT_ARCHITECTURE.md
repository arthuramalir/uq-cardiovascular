# Project Organization Architecture

This document explains the clean, hierarchical organization of the cardiovascular reliability analysis project.

## Quick Start: What to Read?

- **Want to understand the solver?** → Read [src/core/coronary_model.py](../core/coronary_model.py) (~ 70 lines, the model)
- **Want to run Phase 1 validation?** → `python src/phase1_validation/benchmark_mat_dataset.py ...`
- **Want to run Phase 3 production?** → `python src/phase3_rare_events/run_production.py --profile production`
- **Want to understand how it's organized?** → This file

---

## Directory Structure

```
src/
├── __init__.py                              # Backward-compatible top-level exports
│
├── core/                                    # THE MAIN SOLVER - START HERE!
│   ├── __init__.py
│   ├── coronary_model.py                    # 0D model equations (70 lines)
│   ├── drivers.py                           # Hemodynamic driving functions
│   ├── simulation.py                        # Forward solver + integration
│   └── windkessel.py                        # Legacy RK4 reference implementation
│
├── config/                                  # Model configuration & failure criterion
│   ├── __init__.py
│   └── failure.py                           # FailureConfig, limit_state_function
│
├── solvers/                                 # Reliability & UQ algorithms
│   ├── __init__.py
│   ├── reliability.py                       # Subset Simulation, Prior MC, Importance Sampling
│   ├── surrogate_generation.py              # Design of experiments (Sobol, LHS)
│   └── uq_analysis.py                       # PCE training, MC propagation, sensitivities
│
├── phase1_validation/                       # Phase 1: Deterministic Validation
│   ├── __init__.py
│   ├── benchmark_mat_dataset.py             # PWDB/Wk3 reference benchmarking
│   ├── deterministic_benchmark.py           # Single-case validation tools
│   └── validation_pass.py                   # Quality gates & reproducibility tests
│
├── phase2_uncertainty/                      # Phase 2: Surrogate + UQ
│   ├── __init__.py
│   └── phase2_pipeline.py                   # End-to-end: design → solver → surrogate → UQ
│
├── phase3_rare_events/                      # Phase 3: Rare-Event Estimation
│   ├── __init__.py
│   └── run_production.py                    # Subset Simulation pipeline (renamed from main.py)
│
├── demos/                                   # Learning & experimentation
│   ├── __init__.py
│   ├── run_demo.py                          # Basic solver tutorial
│   └── run_smoke_sim.py                     # Quick validation test
│
└── diagnostics/                             # Analysis & debugging tools
    ├── __init__.py
    ├── waveform_diagnostic.py               # Waveform shape analysis
    ├── parameter_recovery_diagnostic.py     # Parameter identifiability
    ├── rare_event_parameter_links.py        # Sample-level analysis
    └── quality_gate_check.py                # Automated QA checks
```

---

## Module Organization by Purpose

### **CORE SOLVER** (`core/`)

The fundamental solver components. **Start here to understand the project.**

- **coronary_model.py** (70 lines)
  - Defines the ODE for coronary pressure: `dP/dt = (Q_in - Q_out) / C`
  - Key functions:
    - `coronary_outflow()`: Solves nonlinear microvascular resistance
    - `coronary_rhs()`: RHS of pressure ODE
    - `proximal_resistance()`: Stenosis-induced resistance (~1/r^4)

- **drivers.py** (40 lines)
  - Hemodynamic boundary conditions
  - `aortic_pressure()`: Input driving pressure (time-varying)
  - `left_ventricular_pressure()` + `intramyocardial_pressure()`: Back-pressure

- **simulation.py** (150 lines)
  - Full forward simulation: `simulate_coronary_cycle(sample, configs)`
  - Solves ODE via `solve_ivp` (RK45)
  - Returns: time, pressure, flow, averaged metrics (Q_mean_ml_min)

- **windkessel.py**
  - Legacy reference: classical RK4 Windkessel for comparison

### **PHASE 1: VALIDATION** (`phase1_validation/`)

Deterministic benchmarking against physiologic reference waveforms.

- **benchmark_mat_dataset.py**
  - Loads PWDB/Wk3 MAT files → extracts reference waveforms
  - Runs solver on subset (200 cases) → computes RMSE, correlation, error metrics
  - Quality gate: all passes if RMSE < 5 mmHg

- **validation_pass.py**
  - Reproducibility checks: same seed → same result
  - Calibration tests: parameter bounds sensible?

### **PHASE 2: SURROGATE + UQ** (`phase2_uncertainty/`)

Surrogate-based uncertainty quantification.

- **phase2_pipeline.py** (main entry point)
  - Generates 750 Sobol design samples
  - Runs forward solver on each → training data
  - Trains PCE (degree 3) surrogate on Q_mean, pressure metrics
  - MC propagation: 10k samples → waveform percentiles, sensitivities

- **surrogate_generation.py**
  - `run_design_set()`: Sobol/LHS sampling → forward solver batch run
  - Outputs: CSV with all samples + computed Q_mean, FFR, pressure stats

- **uq_analysis.py**
  - `train_pce_surrogate()`: Polynomial Chaos expansion
  - `compute_waveform_uq()`: MC draws through surrogate → percentiles

### **PHASE 3: RARE EVENTS** (`phase3_rare_events/`)

Subset Simulation for P(F) estimation where F = {Q_mean < 150 mL/min}.

- **run_production.py** (renamed from main.py)
  - `run_experiment()` orchestrates Subset Simulation
  - 7 levels, 2000 samples/level → P(F) ≈ 7.4e-7
  - Outputs: rare_event_samples.csv, rare_event_summary.json, plots

### **CONFIG** (`config/`)

Problem-specific configurations.

- **failure.py**
  - `FailureConfig`: critical flow threshold (default 150 mL/min)
  - `limit_state_function()`: G(x) = Q_mean(x) - Q_crit

### **SOLVERS** (`solvers/`)

High-level reliability algorithms.

- **reliability.py** (~800 lines)
  - `subset_simulation()`: Main rare-event sampler
  - `sample_prior()`: Generate samples from prior
  - `log_prior()`: Prior density (Gaussian + Lognormal)
  - `importance_sampling()`, `prior_monte_carlo()`: Alternative estimators

- **surrogate_generation.py**, **uq_analysis.py**: See Phase 2 above

### **DEMOS** (`demos/`)

Learning-focused examples.

- **run_demo.py**: Simple solver walkthrough
- **run_smoke_sim.py**: Quick end-to-end test (10 samples, 1 level)

### **DIAGNOSTICS** (`diagnostics/`)

Specialized analysis and debugging.

- **waveform_diagnostic.py**: FFT, derivatives, shape metrics
- **parameter_recovery_diagnostic.py**: Can we recover parameters from Q_mean?
- **rare_event_parameter_links.py**: Analysis of failed samples
- **quality_gate_check.py**: Automated validation

---

## Running the Project

### Phase 1: Validation (Deterministic)

```bash
# Benchmark on 200-case subset of PWDB
python src/phase1_validation/benchmark_mat_dataset.py \
  --dataset-dir dataset_simulatedpressurenbloodflows \
  --subset-per-dataset 200 \
  --seed 7 \
  --out-dir outputs

# Expected output: all 200 cases pass, median RMSE 1.83 mmHg
```

### Phase 2: Surrogate + UQ

```bash
# Generate design set, train PCE, compute MC UQ
python src/phase2_uncertainty/phase2_pipeline.py \
  --n-samples 750 \
  --method sobol \
  --seed 42

# Outputs: uq_design_set.csv, uq_surrogate_results.json, plots
```

### Phase 3: Rare-Event (Production)

```bash
# Full Subset Simulation: 7 levels, 2000 samples/level
python src/phase3_rare_events/run_production.py --profile production

# Expected output: P(F) ≈ 7.4e-7 (locked in outputs/reference_numbers_table.csv)
# Outputs: rare_event_coronary_flow/{samples.csv, summary.json, plots}
```

### Quick Tests

```bash
# Fast smoke test (8 cycles, 120 samples, 4 levels)
python src/phase3_rare_events/run_production.py --profile quick

# Run a demo
python src/demos/run_smoke_sim.py
```

---

## Key Concepts

### Failure Criterion

$$G(x) = Q_{mean}(x) - Q_{crit}$$

- $Q_{mean}$: Cycle-averaged coronary outflow (mL/min)
- $Q_{crit}$: Critical flow threshold = **150 mL/min**
- **Failure**: $G < 0$ (insufficient flow)

### Uncertain Parameters

5 inputs sampled from prior:
- `radius_mm`: Stenosis radius (Normal, mean=1.5 mm)
- `r0`: Microvascular baseline resistance (Lognormal)
- `compliance`: Vessel compliance (Lognormal)
- `hr`: Heart rate (Normal, mean=70 bpm)
- `p_mean`: Mean arterial pressure (Normal, mean=95 mmHg)

### Solver Output

`simulate_coronary_cycle()` returns:
- Time arrays: `t`, `pc` (coronary pressure), `pa` (aortic pressure), `pim` (intramyocardial)
- Flow arrays: `q_in`, `q_out`
- Last-cycle metrics: `q_mean_ml_s`, `q_mean_ml_min`

---

## Backward Compatibility

All top-level imports still work:

```python
from src import CoronaryModelConfig, DriverConfig, simulate_coronary_cycle
from src import FailureConfig, limit_state_function
```

Old imports are re-exported via `src/__init__.py`. The old flat structure is maintained for external code.

---

## Files Not (Yet) Moved

Legacy or temporary files still in `src/`:
- `windkessel_solver.py` (moved to `core/windkessel.py` as reference)
- Other diagnostic or experimental scripts

These can be archived or moved to diagnostics/ as needed.

---

## Summary

- **To understand the solver**: Start with `core/coronary_model.py` (70 lines)
- **To run production**: `python src/phase3_rare_events/run_production.py --profile production`
- **To learn**: Run demos in `src/demos/`
- **To debug**: Use diagnostics in `src/diagnostics/`
- **For reproducibility**: All locked results in `outputs/reference_numbers_table.csv`
