from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from coronary_model import CoronaryModelConfig
from drivers import DriverConfig
from failure import FailureConfig
from reliability import DistributionConfig, SubsetSimulationConfig, subset_simulation
from simulation import SimulationConfig


def main() -> None:
    model_cfg = CoronaryModelConfig(
        r_base=0.15,
        r_ref_mm=1.5,
        stenosis_gain=0.10,
        alpha_micro=0.30,
        epsilon_flow=1e-6,
    )
    driver_cfg = DriverConfig(
        p_mean=95.0,
        a_a=25.0,
        p_sys=120.0,
        p_dias=10.0,
        hr=70.0,
        k_im=0.8,
    )
    sim_cfg = SimulationConfig(n_cycles=4, points_per_cycle=80, pc0=80.0)
    failure_cfg = FailureConfig(q_crit_ml_min=150.0)

    dist_cfg = DistributionConfig(
        radius_mean=1.5,
        radius_std=0.25,
        r0_mean=0.5,
        r0_sigma_log=0.3,
        c_mean=0.002,
        c_sigma_log=0.25,
        hr_mean=70.0,
        hr_std=10.0,
        pmean_mean=95.0,
        pmean_std=10.0,
    )
    ss_cfg = SubsetSimulationConfig(n_samples=24, p0=0.10, max_levels=3)

    result = subset_simulation(
        dist_cfg=dist_cfg,
        ss_cfg=ss_cfg,
        model_cfg=model_cfg,
        driver_cfg=driver_cfg,
        sim_cfg=sim_cfg,
        failure_cfg=failure_cfg,
        seed=2026,
        progress_cb=None,
    )

    out_dir = Path("outputs") / "rare_event_smoke"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "pf_estimate": float(result["pf_estimate"]),
        "n_levels": len(result["levels"]),
        "levels": result["levels"],
        "n_failures_final_level": int(np.sum(result["g_values"] < 0.0)),
    }

    with (out_dir / "smoke_summary.json").open("w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)

    print("Smoke simulation complete.")
    print(json.dumps(summary, indent=2))
    print(f"Output: {out_dir / 'smoke_summary.json'}")


if __name__ == "__main__":
    main()
