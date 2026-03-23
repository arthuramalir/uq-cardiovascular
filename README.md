# FEM II Project Skeleton: Coronary Windkessel Solver

This repository contains a first computational skeleton for:
- 3-element Windkessel coronary model with time-varying compliance
- Uncertainty propagation by Monte Carlo
- Local sensitivity matrix and Fisher information diagnostics (identifiability pre-check)

## Structure

- `src/windkessel_solver.py`: core ODE model, RK4 integrator, MC sampling, sensitivity/FIM tools.
- `src/run_demo.py`: minimal runnable script for deterministic + stochastic + identifiability diagnostics.
- `docs/possible_issues.md`: modeling, numerical, and inverse-problem risks to monitor.

## Quick Start

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Run demo:

```bash
python src/run_demo.py
```

The script prints key summary statistics and creates a figure in `outputs/`.
