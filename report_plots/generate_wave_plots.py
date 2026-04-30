from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

from src.drivers import (
    DriverConfig,
    aortic_pressure,
    left_ventricular_pressure,
    intramyocardial_pressure,
)


def make_time_array(cfg: DriverConfig, n_cycles: int = 2, n_points: int = 1200) -> np.ndarray:
    t_end = n_cycles * cfg.period
    return np.linspace(0.0, t_end, n_points)


def plot_baseline(cfg: DriverConfig, out_dir: Path) -> None:
    t = make_time_array(cfg)

    pao = aortic_pressure(t, cfg)
    plv = left_ventricular_pressure(t, cfg)
    pim = intramyocardial_pressure(t, cfg)

    plt.figure(figsize=(10, 5))
    plt.plot(t, pao, label="Aortic pressure Pao(t)", lw=2)
    plt.plot(t, plv, label="LV pressure Plv(t)", lw=2)
    plt.plot(t, pim, label="Intramyocardial pressure Pim(t)", lw=2)
    plt.xlabel("Time [s]")
    plt.ylabel("Pressure [mmHg]")
    plt.title("Baseline Pressure Waveforms")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / "baseline_waveforms.png", dpi=300)


def plot_parameter_effects(cfg: DriverConfig, out_dir: Path) -> None:
    t = make_time_array(cfg)

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    axes = axes.ravel()

    for v in [80.0, 95.0, 110.0]:
        c = DriverConfig(**vars(cfg))
        c.p_mean = v
        axes[0].plot(t, aortic_pressure(t, c), lw=2, label=f"p_mean={v:.0f}")
    axes[0].set_title("Effect of p_mean on Pao(t)")
    axes[0].set_xlabel("Time [s]")
    axes[0].set_ylabel("Pressure [mmHg]")
    axes[0].grid(alpha=0.3)
    axes[0].legend()

    for v in [10.0, 25.0, 40.0]:
        c = DriverConfig(**vars(cfg))
        c.a_a = v
        axes[1].plot(t, aortic_pressure(t, c), lw=2, label=f"a_a={v:.0f}")
    axes[1].set_title("Effect of a_a on Pao(t)")
    axes[1].set_xlabel("Time [s]")
    axes[1].set_ylabel("Pressure [mmHg]")
    axes[1].grid(alpha=0.3)
    axes[1].legend()

    for v in [50.0, 70.0, 100.0]:
        c = DriverConfig(**vars(cfg))
        c.hr = v
        t_hr = make_time_array(c)
        axes[2].plot(t_hr, aortic_pressure(t_hr, c), lw=2, label=f"hr={v:.0f} bpm")
    axes[2].set_title("Effect of hr on Pao(t)")
    axes[2].set_xlabel("Time [s]")
    axes[2].set_ylabel("Pressure [mmHg]")
    axes[2].grid(alpha=0.3)
    axes[2].legend()

    for v in [0.5, 0.8, 1.1]:
        c = DriverConfig(**vars(cfg))
        c.k_im = v
        axes[3].plot(t, intramyocardial_pressure(t, c), lw=2, label=f"k_im={v:.1f}")
    axes[3].set_title("Effect of k_im on Pim(t)")
    axes[3].set_xlabel("Time [s]")
    axes[3].set_ylabel("Pressure [mmHg]")
    axes[3].grid(alpha=0.3)
    axes[3].legend()

    fig.suptitle("Parameter Sensitivity of Pressure Waveforms", y=1.02)
    plt.tight_layout()
    plt.savefig(out_dir / "parameter_effects.png", dpi=300)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out_dir = root / "report_plots" / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)

    cfg = DriverConfig()
    plot_baseline(cfg, out_dir)
    plot_parameter_effects(cfg, out_dir)

    print(f"Saved figures to: {out_dir}")
    plt.show()


if __name__ == "__main__":
    main()
