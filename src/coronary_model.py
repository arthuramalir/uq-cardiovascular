from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class CoronaryModelConfig:
    """Model constants for the 0D coronary WK3 flow-collapse study."""

    r_base: float = 0.15
    r_ref_mm: float = 1.5
    stenosis_gain: float = 0.10
    alpha_micro: float = 0.30
    epsilon_flow: float = 1e-6


def stenosis_resistance(radius_mm: float, cfg: CoronaryModelConfig) -> float:
    """Poiseuille-style stenosis resistance: R_stenosis ~ 1/r^4."""
    r_eff = max(radius_mm, 0.20)
    return cfg.stenosis_gain * (cfg.r_ref_mm / r_eff) ** 4


def proximal_resistance(radius_mm: float, cfg: CoronaryModelConfig) -> float:
    """Total proximal resistance from baseline + stenosis contribution."""
    return cfg.r_base + stenosis_resistance(radius_mm, cfg)


def microvascular_resistance(flow_ml_s: float, r0: float, alpha: float, epsilon: float) -> float:
    """Nonlinear microvascular resistance used in the failure mechanism."""
    q_eff = max(flow_ml_s, 0.0)
    return r0 * (1.0 + alpha / (q_eff + epsilon))


def coronary_outflow(delta_p: float, r0: float, alpha: float, epsilon: float) -> float:
    """Solve Q = delta_p / R_d(Q) with R_d(Q)=r0*(1+alpha/(Q+epsilon)).

    For compression states with delta_p <= 0, forward outflow is set to zero.
    """
    if delta_p <= 0.0:
        return 0.0

    # Quadratic form in Q after eliminating the implicit denominator.
    # r0*Q^2 + (r0*(epsilon + alpha) - delta_p)*Q - delta_p*epsilon = 0
    a = r0
    b = r0 * (epsilon + alpha) - delta_p
    c = -delta_p * epsilon
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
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
    """Right-hand side for coronary pressure state equation."""
    rp = proximal_resistance(radius_mm, cfg)
    q_in = (pa - pc) / rp
    q_out = coronary_outflow(pc - pim, r0=r0, alpha=cfg.alpha_micro, epsilon=cfg.epsilon_flow)
    c_eff = max(compliance, 1e-8)
    return (q_in - q_out) / c_eff
