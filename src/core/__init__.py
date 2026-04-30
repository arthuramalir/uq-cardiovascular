"""
Core cardiovascular solver modules.

This package contains the fundamental simulation components:
- coronary_model: 0D coronary WK3 model with stenosis and microvascular dynamics
- drivers: Hemodynamic driving functions (aortic pressure, ventricular pressure)
- simulation: Full simulation orchestration with parameter sampling
- windkessel: Legacy RK4 Windkessel solver (reference implementation)

Main entry point: simulate_coronary_cycle() from simulation.py
"""

from .coronary_model import (
    CoronaryModelConfig,
    coronary_outflow,
    coronary_rhs,
    proximal_resistance,
)
from .drivers import DriverConfig, aortic_pressure, intramyocardial_pressure
from .simulation import (
    SampledParameters,
    SimulationConfig,
    simulate_coronary_cycle,
)

__all__ = [
    "CoronaryModelConfig",
    "DriverConfig",
    "SampledParameters",
    "SimulationConfig",
    "simulate_coronary_cycle",
    "coronary_outflow",
    "coronary_rhs",
    "proximal_resistance",
    "aortic_pressure",
    "intramyocardial_pressure",
]
