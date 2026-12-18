"""Reproduce the final-cycle pressure envelope with the existing WK3 solver."""
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from windkessel_solver import SimulationConfig, WindkesselParams, monte_carlo_pressure_stats


def main():
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / "config/experiment_config.json").read_text())
    mc = config["monte_carlo"]
    result = monte_carlo_pressure_stats(
        WindkesselParams(**config["model"]), mc["sigma"],
        SimulationConfig(**config["simulation"]), n_samples=32, seed=mc["seed"],
    )
    times = result["t"]
    final_cycle = times >= times[-1] - 1.0
    pressure = result["p_samples"][:, final_cycle]
    if not np.isfinite(pressure).all():
        raise ValueError("Nonfinite final-cycle pressure")
    low, median, high = np.percentile(pressure, [5, 50, 95], axis=0)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.fill_between(times[final_cycle], low, high, alpha=.25, label="Pointwise 5th–95th percentiles")
    ax.plot(times[final_cycle], median, label="Median")
    ax.set(xlabel="Time (s)", ylabel="Capacitor pressure (mmHg)", title="WK3 pressure over the final simulated cycle")
    ax.legend()
    fig.tight_layout()
    target = root / "outputs/wk3_pilot.png"
    target.parent.mkdir(exist_ok=True)
    fig.savefig(target, dpi=150)
    plt.close(fig)
    print(f"{pressure.shape[0]} completed draws. End-cycle P5/P50/P95 (mmHg): "
          f"{low[-1]:.3f}, {median[-1]:.3f}, {high[-1]:.3f}")


if __name__ == "__main__":
    main()
