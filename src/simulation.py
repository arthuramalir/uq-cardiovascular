from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

from coronary_model import CoronaryModelConfig, coronary_outflow, coronary_rhs, proximal_resistance
from drivers import DriverConfig, aortic_pressure, intramyocardial_pressure


@dataclass
class SimulationConfig:
    n_cycles: int = 20
    points_per_cycle: int = 250
    pc0: float = 80.0


@dataclass
class SampledParameters:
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
    driver = DriverConfig(
        p_mean=sample.p_mean,
        a_a=base_driver.a_a,
        p_sys=base_driver.p_sys,
        p_dias=base_driver.p_dias,
        hr=sample.hr,
        k_im=base_driver.k_im,
    )

    t_end = sim_cfg.n_cycles * driver.period
    n_points = max(sim_cfg.points_per_cycle * sim_cfg.n_cycles, 1000)
    t_eval = np.linspace(0.0, t_end, n_points)

    def rhs(t: float, y: np.ndarray) -> np.ndarray:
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

    t = sol.t
    pc = sol.y[0]
    pa = np.array([aortic_pressure(ti, driver) for ti in t], dtype=float)
    pim = np.array([intramyocardial_pressure(ti, driver) for ti in t], dtype=float)
    rp = proximal_resistance(sample.radius_mm, model_cfg)

    q_in = (pa - pc) / rp
    q_out = np.array(
        [
            coronary_outflow(pi_c - pi_m, sample.r0, model_cfg.alpha_micro, model_cfg.epsilon_flow)
            for pi_c, pi_m in zip(pc, pim)
        ],
        dtype=float,
    )

    # Last-cycle average in mL/s and mL/min.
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
