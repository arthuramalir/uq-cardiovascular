"""
src: Cardiovascular Reliability Analysis Package

This package is organized into logical modules:

CORE SOLVER (read this first to understand the model):
  - core/: RK4 Windkessel solver + 3-element WK3 model with coronary dynamics
    * coronary_model.py: 0D model equations (stenosis, microvascular resistance)
    * drivers.py: Hemodynamic driving functions (aortic/ventricular pressure)
    * simulation.py: Forward solver orchestration
    * windkessel.py: Legacy reference Windkessel implementation

PHASE 1: DETERMINISTIC VALIDATION
  - phase1_validation/: Benchmark against MAT reference waveforms (PWDB, Wk3)
    * benchmark_mat_dataset.py: Full validation pipeline
    * deterministic_benchmark.py: Single-case tools
    * validation_pass.py: Quality gates and reproducibility

PHASE 2: UNCERTAINTY QUANTIFICATION
  - phase2_uncertainty/: Surrogate-based UQ using PCE
    * phase2_pipeline.py: Design-of-experiments → Solver → Surrogate → UQ
    * surrogate_generation.py: Sobol/LHS sampling, batch forward evals
    * uq_analysis.py: PCE training, Monte Carlo propagation, sensitivities

PHASE 3: RARE-EVENT ESTIMATION
  - phase3_rare_events/: Subset Simulation for P(F) estimation
    * run_production.py: Full production workflow

CONFIGURATION & UTILITIES:
  - config/: Model and failure configurations
    * failure.py: FailureConfig, limit_state_function(G = Q_mean - Q_crit)
  - solvers/: Algorithms (Subset Simulation, importance sampling, etc.)
    * reliability.py: SS, prior MC, importance sampling
    * Full namespace re-exported

DEMOS & DIAGNOSTICS:
  - demos/: Learning/experimentation examples
    * run_demo.py: Basic solver introduction
    * run_smoke_sim.py: Quick smoke test
  - diagnostics/: Analysis tools
    * waveform_diagnostic.py: Waveform shape analysis
    * parameter_recovery_diagnostic.py: Identifiability testing
    * rare_event_parameter_links.py: Sample-level rare-event analysis
    * quality_gate_check.py: Automated checks

BACKWARD COMPATIBILITY:
  All imports remain accessible from the top-level (e.g., `from src import CoronaryModelConfig`)
  via re-exports in this __init__.py.

ENTRY POINTS FOR REPRODUCIBLE RUNS:
  Phase 1 validation:
    $ python src/phase1_validation/benchmark_mat_dataset.py --dataset-dir dataset_simulatedpressurenbloodflows --subset-per-dataset 200

  Phase 2 surrogate + UQ:
    $ python src/phase2_uncertainty/phase2_pipeline.py --n-samples 750 --method sobol

  Phase 3 rare-event:
    $ python src/phase3_rare_events/run_production.py --profile production

  Demos:
    $ python src/demos/run_smoke_sim.py
"""

# Backward-compatible top-level imports
from .core import (
    CoronaryModelConfig,
    DriverConfig,
    SampledParameters,
    SimulationConfig,
    aortic_pressure,
    coronary_outflow,
    coronary_rhs,
    intramyocardial_pressure,
    proximal_resistance,
    simulate_coronary_cycle,
)
from .config import FailureConfig, limit_state_function

__all__ = [
    "CoronaryModelConfig",
    "DriverConfig",
    "SampledParameters",
    "SimulationConfig",
    "FailureConfig",
    "simulate_coronary_cycle",
    "limit_state_function",
    "aortic_pressure",
    "intramyocardial_pressure",
    "coronary_outflow",
    "coronary_rhs",
    "proximal_resistance",
]
