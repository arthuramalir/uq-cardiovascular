from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from windkessel_solver import (
    SimulationConfig,
    WindkesselParams,
    monte_carlo_pressure_stats,
    sensitivity_matrix_fd,
    simulate,
)


def main() -> None:
    params = WindkesselParams(
        rp=1.2,
        rd=2.8,
        c0=1.1,
        alpha=0.35,
        omega=2.0 * np.pi,
    )
    cfg = SimulationConfig(t0=0.0, t1=8.0, dt=2e-3, p0=85.0)

    det = simulate(params, cfg)

    mc = monte_carlo_pressure_stats(
        base=params,
        sigma=(0.15, 0.15, 0.20),
        cfg=cfg,
        n_samples=300,
        seed=7,
    )

    sens = sensitivity_matrix_fd(params, cfg, rel_step=1e-4)

    print("Deterministic summary:")
    print(f"  Pressure mean = {np.mean(det['p']):.3f}")
    print(f"  Pressure std  = {np.std(det['p']):.3f}")
    print()

    print("MC pressure envelope:")
    print(f"  Mean(var(P(t))) = {np.mean(mc['p_var']):.6f}")
    print(f"  Max(var(P(t)))  = {np.max(mc['p_var']):.6f}")
    print()

    print("Identifiability pre-check (Fisher matrix):")
    print("  F =")
    print(sens["F"])
    print(f"  cond(F) = {sens['F_cond'][0]:.3e}")

    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)

    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)

    axes[0].plot(det["t"], det["p"], label="Deterministic P(t)", color="black", linewidth=1.6)
    axes[0].plot(mc["t"], mc["p_mean"], label="MC mean P(t)", color="tab:blue", linewidth=1.2)
    sd = np.sqrt(mc["p_var"])
    axes[0].fill_between(mc["t"], mc["p_mean"] - 2 * sd, mc["p_mean"] + 2 * sd, alpha=0.25, color="tab:blue", label="MC mean ± 2sd")
    axes[0].set_ylabel("Pressure")
    axes[0].legend(loc="upper right")
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(det["t"], det["q_in"], label="Q_in", color="tab:green")
    axes[1].plot(det["t"], det["q_out"], label="Q_out", color="tab:red")
    axes[1].set_xlabel("Time")
    axes[1].set_ylabel("Flow")
    axes[1].legend(loc="upper right")
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(out_dir / "solver_demo.png", dpi=150)
    print(f"\nSaved figure: {out_dir / 'solver_demo.png'}")


if __name__ == "__main__":
    main()
