"""Driver waveforms and timing helpers used by the coronary simulator.

This module provides a small, deterministic driver model for the
0D coronary simulation. It exposes a lightweight `DriverConfig` data
container and three waveform functions:

- `aortic_pressure(t, cfg)` — simple sinusoidal aortic pressure
- `left_ventricular_pressure(t, cfg)` — squared-sine ventricular pulse
- `intramyocardial_pressure(t, cfg)` — fraction of ventricular pressure

These functions are intentionally simple: they return pressure values
given a time `t` and `DriverConfig`. The `hr` field in `DriverConfig`
controls the cardiac period used to compute the waveform phase.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class DriverConfig:
    """Configuration for the driver waveforms.

    Fields:
    - p_mean: mean arterial pressure baseline (mmHg)
    - a_a: amplitude of aortic oscillation about `p_mean` (mmHg)
    - p_sys / p_dias: systolic and diastolic LV pressures (mmHg)
    - hr: heart rate in beats-per-minute (bpm); used to compute `period`
    - k_im: scaling factor for intramyocardial pressure (dimensionless)
    """

    p_mean: float = 95.0
    a_a: float = 25.0
    p_sys: float = 120.0
    p_dias: float = 10.0
    hr: float = 70.0
    k_im: float = 0.8

    @property
    def period(self) -> float:
        """Return the cardiac period (seconds) computed from `hr`.

        A minimum HR floor of 30 bpm is applied to avoid extremely long
        periods or division by very small numbers during simulation.
        """
        return 60.0 / max(self.hr, 30.0)


def _phase(t: float, period: float) -> float:
    """Return the phase within a cardiac cycle, in [0, 1).

    This is used to compute waveform shapes reproducibly across cycles.
    """
    return (t % period) / period


def aortic_pressure(t: float, cfg: DriverConfig) -> float:
    """Aortic pressure waveform (mmHg).

    This is modelled as a mean pressure plus a sinusoidal oscillation:
        Pa(t) = p_mean + a_a * sin(2*pi*phi)
    where phi is the fractional phase of the cardiac cycle. The
    frequency of the sine comes directly from `cfg.hr` via `cfg.period`.
    """
    phi = _phase(t, cfg.period)
    return cfg.p_mean + cfg.a_a * np.sin(2.0 * np.pi * phi)


def left_ventricular_pressure(t: float, cfg: DriverConfig) -> float:
    """Left ventricular pressure waveform (mmHg).

    A concentrated systolic pulse is generated using a squared-sine
    shape of the phase. The waveform ranges between `p_dias` and
    `p_sys` across the cardiac cycle.
    """
    phi = _phase(t, cfg.period)
    return cfg.p_dias + (cfg.p_sys - cfg.p_dias) * np.sin(np.pi * phi) ** 2


def intramyocardial_pressure(t: float, cfg: DriverConfig) -> float:
    """Intramyocardial (extramural) pressure felt by coronary vessels.

    This is modelled as a fixed fraction `k_im` of the left ventricular
    pressure. It captures the phasic compression on coronary vessels
    during systole.
    """
    return cfg.k_im * left_ventricular_pressure(t, cfg)
