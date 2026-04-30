"""Coronary simulation runner.

This module coordinates the ODE solve for coronary pressure and computes
derived diagnostics (inflow, outflow, mean flow). Key points:

- The driver waveforms come from `drivers.DriverConfig` and are sampled
  at runtime; `hr` controls the period and therefore the waveform
  frequency and the simulation duration.
- The coronary ODE integrates a single state `pc` (coronary pressure)
  using `coronary_rhs(...)`. `compliance` is currently a scalar value
  passed directly from the sampled parameters (i.e. not time-varying).
- The function returns a dict containing time series and aggregated
  results including the last-cycle mean flow `q_mean_ml_min`.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

from .coronary_model import CoronaryModelConfig, coronary_outflow, coronary_rhs, proximal_resistance
from .drivers import DriverConfig, aortic_pressure, intramyocardial_pressure


@dataclass
class SimulationConfig:
    """Settings for the time discretization and initial state.

    - `n_cycles`: how many cardiac cycles to simulate
    - `points_per_cycle`: time resolution per cycle (used to build t_eval)
    - `pc0`: initial coronary pressure (mmHg)
    """

    n_cycles: int = 20
    points_per_cycle: int = 250
    pc0: float = 80.0


@dataclass
class SampledParameters:
    """Container for uncertain input samples expected by the simulator.

    - `radius_mm`: vessel radius entering proximal resistance
    - `r0`: baseline microvascular resistance parameter
    - `compliance`: scalar compliance (F) used in dpc/dt = (q_in - q_out)/C
    - `hr`: heart rate (bpm) that defines driver period
    - `p_mean`: mean arterial pressure (mmHg) used by driver
    """

    radius_mm: float
    r0: float
    compliance: float
    hr: float
    p_mean: float


def simulate_coronary_cycle(
    sample: SampledParameters,
    model_cfg: CoronaryModelConfig,
    base_driver: DriverConfig,
    sim_cfg: SimulationConfig,
) -> dict:
    """Run the coronary ODE for the requested sample and return results.

    The solver integrates `pc` over `n_cycles * driver.period` seconds and
    computes inflow, outflow, and the last-cycle mean flow. The driver is
    reconstructed using `sample.hr` and `sample.p_mean` to ensure each
    sampled instance uses its own timing and pressure baseline.
    """
    # Build a driver instance that uses the sampled HR and p_mean while
    # keeping other driver waveform shapes from `base_driver`.
    driver = DriverConfig(
        p_mean=sample.p_mean,
        a_a=base_driver.a_a,
        p_sys=base_driver.p_sys,
        p_dias=base_driver.p_dias,
        hr=sample.hr,
        k_im=base_driver.k_im,
    )

    # total simulation time is N cycles; t_eval is the uniform time grid
    t_end = sim_cfg.n_cycles * driver.period
    n_points = max(sim_cfg.points_per_cycle * sim_cfg.n_cycles, 1000)
    t_eval = np.linspace(0.0, t_end, n_points)

    def rhs(t: float, y: np.ndarray) -> np.ndarray:
        # ODE RHS wrapper: read current pc, sample driver pressures,
        # and call coronary_rhs with the scalar `compliance`.
        pc = float(y[0])
        pa = aortic_pressure(t, driver)
        pim = intramyocardial_pressure(t, driver)
        dpc_dt = coronary_rhs(
            t=t,
            pc=pc,
            compliance=sample.compliance,
            pa=pa,
            pim=pim,
            radius_mm=sample.radius_mm,
            r0=sample.r0,
            cfg=model_cfg,
        )
        return np.array([dpc_dt], dtype=float)

    sol = solve_ivp(
        rhs,
        t_span=(0.0, t_end),
        y0=np.array([sim_cfg.pc0], dtype=float),
        t_eval=t_eval,
        method="RK45",
        rtol=1e-6,
        atol=1e-8,
    )

    # Extract time series and recompute driver traces at the solution times
    t = sol.t
    pc = sol.y[0]
    pa = np.array([aortic_pressure(ti, driver) for ti in t], dtype=float)
    pim = np.array([intramyocardial_pressure(ti, driver) for ti in t], dtype=float)
    rp = proximal_resistance(sample.radius_mm, model_cfg)

    # Flow into the proximal segment (Ohm's law) and nonlinear outflow.
    q_in = (pa - pc) / rp
    q_out = np.array(
        [
            coronary_outflow(pi_c - pi_m, sample.r0, model_cfg.alpha_micro, model_cfg.epsilon_flow)
            for pi_c, pi_m in zip(pc, pim)
        ],
        dtype=float,
    )

    # Last-cycle average flow (mL/s) then scaled to mL/min. The choice of
    # `t0_last = t_end - driver.period` makes the averaging window depend on
    # HR (via driver.period).
    t0_last = t_end - driver.period
    mask_last = t >= t0_last
    q_mean_ml_s = float(np.trapz(q_out[mask_last], t[mask_last]) / driver.period)
    q_mean_ml_min = 60.0 * q_mean_ml_s

    return {
        "t": t,
        "pc": pc,
        "pa": pa,
        "pim": pim,
        "q_in": q_in,
        "q_out": q_out,
        "q_mean_ml_s": q_mean_ml_s,
        "q_mean_ml_min": q_mean_ml_min,
        "rp": rp,
        "driver": driver,
    }
