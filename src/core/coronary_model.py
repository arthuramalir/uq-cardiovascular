"""Core 0D coronary model utilities and RHS for the pressure state.

This module implements simple haemodynamic building blocks used by the
coronary simulator:

- proximal resistance (baseline + stenosis)
- nonlinear microvascular resistance and the implicit outflow solver
- the ODE right-hand side `coronary_rhs` which computes dPc/dt

The model is intentionally compact: flows are in mL/s, pressures in mmHg,
and resistances in the matching units so that dPc/dt = (q_in - q_out)/C
has consistent units when `compliance` is provided in mL/mmHg.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class CoronaryModelConfig:
    """Model constants for the 0D coronary flow-collapse study.

    - `r_base`: baseline proximal resistance
    - `r_ref_mm`: reference radius used in stenosis scaling
    - `stenosis_gain`: multiplicative factor for stenosis resistance
    - `alpha_micro`: nonlinear microvascular gain (dimensionless)
    - `epsilon_flow`: small numerical floor to avoid division by zero
    """

    r_base: float = 0.15
    r_ref_mm: float = 1.5
    stenosis_gain: float = 0.10
    alpha_micro: float = 0.30
    epsilon_flow: float = 1e-6


def stenosis_resistance(radius_mm: float, cfg: CoronaryModelConfig) -> float:
    """Stenosis resistance that grows rapidly as radius decreases.

    A simple Poiseuille-like scaling ~ 1/r^4 is used with a safety floor on
    minimum radius to avoid unrealistically large values.
    """
    r_eff = max(radius_mm, 0.20)
    return cfg.stenosis_gain * (cfg.r_ref_mm / r_eff) ** 4


def proximal_resistance(radius_mm: float, cfg: CoronaryModelConfig) -> float:
    """Return total proximal resistance (baseline + stenosis)."""
    return cfg.r_base + stenosis_resistance(radius_mm, cfg)


def microvascular_resistance(flow_ml_s: float, r0: float, alpha: float, epsilon: float) -> float:
    """Nonlinear microvascular resistance R_d(Q) = r0*(1 + alpha/(Q+epsilon)).

    The term alpha/(Q+epsilon) increases resistance at low flow, creating
    a collapse-like behavior that underpins the failure metric.
    """
    q_eff = max(flow_ml_s, 0.0)
    return r0 * (1.0 + alpha / (q_eff + epsilon))


def coronary_outflow(delta_p: float, r0: float, alpha: float, epsilon: float) -> float:
    """Compute forward outflow Q given transmural pressure delta_p.

    The microvascular law is implicit in Q (delta_p = Q * R_d(Q)). By
    algebraic rearrangement the relation becomes a quadratic in Q which
    we solve analytically. If delta_p <= 0 (compressive phase), outflow
    is set to zero.
    """
    if delta_p <= 0.0:
        return 0.0

    # Quadratic coefficients after eliminating implicit denominator.
    a = r0
    b = r0 * (epsilon + alpha) - delta_p
    c = -delta_p * epsilon
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
        # No positive real root found -> treat as zero flow for safety.
        return 0.0

    q_pos = (-b + np.sqrt(disc)) / (2.0 * a)
    return max(float(q_pos), 0.0)


def coronary_rhs(
    t: float,
    pc: float,
    compliance: float,
    pa: float,
    pim: float,
    radius_mm: float,
    r0: float,
    cfg: CoronaryModelConfig,
) -> float:
    """Right-hand side for coronary pressure ODE: dPc/dt = (Q_in - Q_out)/C.

    Inputs:
    - `pc`: instantaneous coronary pressure
    - `compliance`: scalar compliance (mL/mmHg). Note: this function
      expects a scalar; time-varying compliance is not wired here by
      default.

    The function computes proximal inflow using an Ohm-law through the
    proximal resistance, solves the nonlinear microvascular outflow, and
    returns the pressure derivative.
    """
    rp = proximal_resistance(radius_mm, cfg)
    q_in = (pa - pc) / rp
    q_out = coronary_outflow(pc - pim, r0=r0, alpha=cfg.alpha_micro, epsilon=cfg.epsilon_flow)
    c_eff = max(compliance, 1e-8)
    return (q_in - q_out) / c_eff
