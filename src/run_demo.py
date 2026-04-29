from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from windkessel_solver import (
    INITIAL_C_DEFAULT,
    INITIAL_RD_DEFAULT,
    INITIAL_RP_DEFAULT,
    SimulationConfig,
    WindkesselParams,
    monte_carlo_pressure_stats,
    sensitivity_matrix_fd,
    simulate,
)


def load_experiment_config(config_path: Path) -> dict:
    with config_path.open("r", encoding="utf-8") as fp:
        return json.load(fp)


def main() -> None:
    cfg_path = Path("config") / "experiment_config.json"
    exp_cfg = load_experiment_config(cfg_path)

    model_cfg = exp_cfg["model"]
    sim_cfg = exp_cfg["simulation"]
    mc_cfg = exp_cfg["monte_carlo"]
    sens_cfg = exp_cfg["sensitivity"]

    params = WindkesselParams(
        rp=float(model_cfg.get("rp", INITIAL_RP_DEFAULT)),
        rd=float(model_cfg.get("rd", INITIAL_RD_DEFAULT)),
        c0=float(model_cfg.get("c0", INITIAL_C_DEFAULT)),
        alpha=float(model_cfg.get("alpha", 0.35)),
        omega=float(model_cfg.get("omega", 2.0 * np.pi)),
    )
    cfg = SimulationConfig(
        t0=float(sim_cfg["t0"]),
        t1=float(sim_cfg["t1"]),
        dt=float(sim_cfg["dt"]),
        p0=float(sim_cfg["p0"]),
        min_compliance=float(sim_cfg.get("min_compliance", 1e-12)),
    )

    det = simulate(params, cfg)

    mc = monte_carlo_pressure_stats(
        base=params,
        sigma=tuple(mc_cfg["sigma"]),
        cfg=cfg,
        n_samples=int(mc_cfg["n_samples"]),
        seed=int(mc_cfg["seed"]),
    )

    sens = sensitivity_matrix_fd(params, cfg, rel_step=float(sens_cfg["rel_step"]))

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

    print("\nExperiment configuration:")
    print(f"  time window = [{cfg.t0}, {cfg.t1}]")
    print(f"  dt = {cfg.dt}")
    print(f"  MC seed = {mc_cfg['seed']}")
    print(f"  MC samples = {mc_cfg['n_samples']}")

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
