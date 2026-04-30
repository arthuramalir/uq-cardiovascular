# Quick Start: The Reorganized Project

## TL;DR - What Changed?

✓ **Same functionality, better organized:**
- `src/core/` - The RK4 solver (read this first!)
- `src/phase1_validation/` - Deterministic validation 
- `src/phase2_uncertainty/` - Surrogate + UQ
- `src/phase3_rare_events/` - Rare-event estimation
- `src/demos/` - Learning examples
- `src/diagnostics/` - Analysis tools

✓ **Main simulations still work:**
```bash
python src/phase3_rare_events/run_production.py --profile production
```

---

## Where Is The Solver?

**THE CORE SOLVER** = `src/core/coronary_model.py` (70 lines)

```python
from src.core import CoronaryModelConfig, coronary_rhs, coronary_outflow
```

The ODE:
```
dP/dt = (Q_in - Q_out) / C
Q_out = solve(Q_out * R_d(Q_out) + delta_P = 0)  # Nonlinear microvascular resistance
```

**TO UNDERSTAND:** Read `src/core/coronary_model.py` → `src/core/drivers.py` → `src/core/simulation.py`

---

## Run Production (Main Simulations)

### Phase 3: Rare-Event (WORKS NOW)
```bash
# Production: 7 levels, 2000 samples/level (~30 min)
python src/phase3_rare_events/run_production.py --profile production

# Quick test: 4 levels, 120 samples (~2 min)
python src/phase3_rare_events/run_production.py --profile quick
```

### Phase 1: Validation (Ready to move)
```bash
# After files are moved to phase1_validation/:
python src/phase1_validation/benchmark_mat_dataset.py \
  --dataset-dir dataset_simulatedpressurenbloodflows \
  --subset-per-dataset 200 \
  --seed 7
```

### Phase 2: Surrogate + UQ (Ready to move)
```bash
# After files are moved to phase2_uncertainty/:
python src/phase2_uncertainty/phase2_pipeline.py \
  --n-samples 750 \
  --method sobol
```

### Demos (Ready to move)
```bash
# After files are moved to demos/:
python src/demos/run_smoke_sim.py
python src/demos/run_demo.py
```

---

## Old Imports Still Work

```python
# All these still work (backward compatible):
from src import CoronaryModelConfig
from src import DriverConfig, SimulationConfig
from src import FailureConfig, limit_state_function
from src import simulate_coronary_cycle
```

But new preferred imports are:
```python
from src.core import CoronaryModelConfig, DriverConfig, simulate_coronary_cycle
from src.config import FailureConfig
from src.solvers.reliability import subset_simulation, DistributionConfig
```

---

## What Still Needs To Be Done

11 files to move with mechanical import updates. See [REORGANIZATION_STATUS.md](REORGANIZATION_STATUS.md) for details.

**Import pattern for files being moved:**

Old:
```python
from coronary_model import CoronaryModelConfig
from drivers import DriverConfig
from failure import FailureConfig
from reliability import subset_simulation
```

New:
```python
from ..core import CoronaryModelConfig, DriverConfig
from ..config import FailureConfig
from ..solvers.reliability import subset_simulation
```

---

## Directory Guide

```
src/
├── core/                      # RK4 Windkessel solver
│   ├── coronary_model.py     # ODE equations 
│   ├── drivers.py            # Hemodynamic boundaries
│   ├── simulation.py          # Full forward solver
│   └── windkessel.py         # Legacy ref
│
├── config/                    # Model configurations
│   └── failure.py            # Q_mean < 150 mL/min = failure
│
├── solvers/                   # Algorithms
│   └── reliability.py        # Subset Simulation, MC, IS
│
├── phase1_validation/         # Deterministic benchmarking (PWDB/Wk3)
├── phase2_uncertainty/        # PCE surrogate + UQ
├── phase3_rare_events/        # Subset Simulation
├── demos/                     # Learning examples
└── diagnostics/               # Analysis tools
```

---

## Key Concepts

### Failure Criterion
$$G(x) = Q_{mean}(x) - 150 \text{ mL/min}$$
- Failure: $G < 0$ (insufficient coronary flow)
- Estimated P(F) ≈ 7.4e-07

### Uncertain Inputs (5 parameters)
- `radius_mm`: Stenosis severity (Normal, mean=1.5 mm)
- `r0`: Microvascular resistance baseline (Lognormal)
- `compliance`: Vessel compliance (Lognormal)  
- `hr`: Heart rate (Normal, mean=70 bpm)
- `p_mean`: Mean arterial pressure (Normal, mean=95 mmHg)

### Solver Output
```python
result = simulate_coronary_cycle(sample, model_cfg, driver_cfg, sim_cfg)
# Returns: time, coronary pressure, aortic pressure, flows
# Key: result["q_mean_ml_min"]  # Cycle-averaged flow
```

---

## Reproducible Results (Locked)

See `outputs/reference_numbers_table.csv` and `outputs/analysis_artifact_lock.json`:

- Phase 1 validation: 200/200 PWDB cases pass, median RMSE = 1.83 mmHg
- Phase 3 production: P(F) = 7.435e-07 (7 levels, 2000 samples/level)

---

## Questions?

See:
- **PROJECT_ARCHITECTURE.md** - Full architecture guide
- **REORGANIZATION_STATUS.md** - Status and remaining work
- **README.md** - Problem statement and methods
