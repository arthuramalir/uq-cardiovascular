from __future__ import annotations

from dataclasses import dataclass

from coronary_model import CoronaryModelConfig
from drivers import DriverConfig
from simulation import SampledParameters, SimulationConfig, simulate_coronary_cycle


@dataclass
class FailureConfig:
    q_crit_ml_min: float = 150.0


def limit_state_function(
    sample: SampledParameters,
    model_cfg: CoronaryModelConfig,
    driver_cfg: DriverConfig,
    sim_cfg: SimulationConfig,
    failure_cfg: FailureConfig,
) -> tuple[float, dict]:
    """Compute G(x)=Q_mean-Q_crit where failure is G<0."""
    out = simulate_coronary_cycle(sample, model_cfg, driver_cfg, sim_cfg)
    g_val = out["q_mean_ml_min"] - failure_cfg.q_crit_ml_min
    return g_val, out
