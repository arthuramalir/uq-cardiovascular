from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class DriverConfig:
    p_mean: float = 95.0
    a_a: float = 25.0
    p_sys: float = 120.0
    p_dias: float = 10.0
    hr: float = 70.0
    k_im: float = 0.8

    @property
    def period(self) -> float:
        return 60.0 / max(self.hr, 30.0)


def _phase(t: float, period: float) -> float:
    return (t % period) / period


def aortic_pressure(t: float, cfg: DriverConfig) -> float:
    phi = _phase(t, cfg.period)
    return cfg.p_mean + cfg.a_a * np.sin(2.0 * np.pi * phi)


def left_ventricular_pressure(t: float, cfg: DriverConfig) -> float:
    phi = _phase(t, cfg.period)
    return cfg.p_dias + (cfg.p_sys - cfg.p_dias) * np.sin(np.pi * phi) ** 2


def intramyocardial_pressure(t: float, cfg: DriverConfig) -> float:
    return cfg.k_im * left_ventricular_pressure(t, cfg)
