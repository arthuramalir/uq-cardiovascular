from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from coronary_model import CoronaryModelConfig
from drivers import DriverConfig
from failure import FailureConfig
from reliability import (
    DistributionConfig,
    SubsetSimulationConfig,
    prior_monte_carlo,
    subset_simulation,
)
from simulation import SimulationConfig


def _build_configs(profile: str) -> tuple[CoronaryModelConfig, DriverConfig, SimulationConfig, DistributionConfig, SubsetSimulationConfig]:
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

    if profile == "production":
        sim_cfg = SimulationConfig(n_cycles=20, points_per_cycle=250, pc0=80.0)
        ss_cfg = SubsetSimulationConfig(n_samples=2000, p0=0.10, max_levels=8)
    elif profile == "smoke":
        sim_cfg = SimulationConfig(n_cycles=4, points_per_cycle=80, pc0=80.0)
        ss_cfg = SubsetSimulationConfig(n_samples=24, p0=0.10, max_levels=3)
    else:
        # Fast validation profile that preserves model behavior with fewer calls.
        sim_cfg = SimulationConfig(n_cycles=10, points_per_cycle=150, pc0=80.0)
        ss_cfg = SubsetSimulationConfig(n_samples=300, p0=0.10, max_levels=6)

    return model_cfg, driver_cfg, sim_cfg, dist_cfg, ss_cfg


def _q_stats(values: np.ndarray) -> dict:
    return {
        "mean": float(np.mean(values)),
        "std": float(np.std(values)),
        "p05": float(np.quantile(values, 0.05)),
        "p50": float(np.quantile(values, 0.50)),
        "p95": float(np.quantile(values, 0.95)),
    }


def _bootstrap_ci(
    values: np.ndarray,
    n_boot: int = 5000,
    alpha: float = 0.05,
    seed: int = 12345,
) -> tuple[float, float]:
    if len(values) == 0:
        return float("nan"), float("nan")

    rng = np.random.default_rng(seed)
    means = np.zeros(n_boot, dtype=float)
    n = len(values)
    for i in range(n_boot):
        idx = rng.integers(low=0, high=n, size=n)
        means[i] = float(np.mean(values[idx]))

    lo = float(np.quantile(means, alpha / 2.0))
    hi = float(np.quantile(means, 1.0 - alpha / 2.0))
    return lo, hi


def _git_commit_short() -> str | None:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip() or None
    except Exception:
        return None


def _git_dirty() -> bool | None:
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
        )
        return bool(proc.stdout.strip())
    except Exception:
        return None


def _extract_acceptance_rates(levels: list[dict]) -> list[float]:
    rates: list[float] = []
    for lv in levels:
        if "acceptance_rate" in lv and lv["acceptance_rate"] is not None:
            rates.append(float(lv["acceptance_rate"]))
    return rates


def _quality_gates(
    pf_vals: np.ndarray,
    seed_runs: list[dict],
    mc_inter_fail_count: int,
    target_cov_max: float,
    acceptance_rate_min: float,
    acceptance_rate_max: float,
    min_intermediate_mc_failures: int,
) -> dict:
    pf_mean = float(np.mean(pf_vals)) if len(pf_vals) else float("nan")
    pf_std = float(np.std(pf_vals)) if len(pf_vals) else float("nan")
    cov = float(pf_std / max(pf_mean, 1e-12)) if len(pf_vals) else float("nan")

    all_acceptance_rates: list[float] = []
    for r in seed_runs:
        all_acceptance_rates.extend([float(x) for x in r.get("acceptance_rates", [])])

    if len(all_acceptance_rates) > 0:
        acc_min = float(np.min(all_acceptance_rates))
        acc_max = float(np.max(all_acceptance_rates))
        acceptance_pass = (acc_min >= acceptance_rate_min) and (acc_max <= acceptance_rate_max)
    else:
        acc_min = float("nan")
        acc_max = float("nan")
        acceptance_pass = False

    cov_pass = cov <= target_cov_max
    intermediate_mc_pass = mc_inter_fail_count >= min_intermediate_mc_failures

    return {
        "thresholds": {
            "target_cov_max": float(target_cov_max),
            "acceptance_rate_min": float(acceptance_rate_min),
            "acceptance_rate_max": float(acceptance_rate_max),
            "min_intermediate_mc_failures": int(min_intermediate_mc_failures),
        },
        "observed": {
            "pf_cov": cov,
            "acceptance_rate_min": acc_min,
            "acceptance_rate_max": acc_max,
            "intermediate_mc_failures": int(mc_inter_fail_count),
        },
        "checks": {
            "cov_pass": bool(cov_pass),
            "acceptance_pass": bool(acceptance_pass),
            "intermediate_mc_pass": bool(intermediate_mc_pass),
        },
        "overall_pass": bool(cov_pass and acceptance_pass and intermediate_mc_pass),
    }


def _run_manifest(
    profile: str,
    seeds: list[int],
    intermediate_qcrit: float,
    mc_samples: int,
    model_cfg: CoronaryModelConfig,
    driver_cfg: DriverConfig,
    sim_cfg: SimulationConfig,
    dist_cfg: DistributionConfig,
    ss_cfg: SubsetSimulationConfig,
) -> dict:
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "profile": profile,
        "seeds": [int(s) for s in seeds],
        "intermediate_qcrit": float(intermediate_qcrit),
        "mc_samples": int(mc_samples),
        "environment": {
            "python_version": sys.version,
            "platform": platform.platform(),
            "git_commit_short": _git_commit_short(),
            "git_dirty": _git_dirty(),
        },
        "config_snapshot": {
            "model_cfg": model_cfg.__dict__,
            "driver_cfg": driver_cfg.__dict__,
            "sim_cfg": sim_cfg.__dict__,
            "dist_cfg": dist_cfg.__dict__,
            "ss_cfg": {
                "n_samples": int(ss_cfg.n_samples),
                "p0": float(ss_cfg.p0),
                "max_levels": int(ss_cfg.max_levels),
                "proposal_scale": ss_cfg.proposal_scale,
            },
        },
    }


def run_validation(
    profile: str,
    seeds: list[int],
    intermediate_qcrit: float,
    mc_samples: int,
    output_dir: Path,
    bootstrap_samples: int = 5000,
    target_cov_max: float = 0.50,
    acceptance_rate_min: float = 0.15,
    acceptance_rate_max: float = 0.70,
    min_intermediate_mc_failures: int = 10,
) -> dict:
    if len(seeds) == 0:
        raise ValueError("At least one seed is required. Pass --seeds or --n-seeds > 0.")

    model_cfg, driver_cfg, sim_cfg, dist_cfg, ss_cfg = _build_configs(profile)
    manifest = _run_manifest(
        profile=profile,
        seeds=seeds,
        intermediate_qcrit=intermediate_qcrit,
        mc_samples=mc_samples,
        model_cfg=model_cfg,
        driver_cfg=driver_cfg,
        sim_cfg=sim_cfg,
        dist_cfg=dist_cfg,
        ss_cfg=ss_cfg,
    )

    # 1) Seed sweep for rare-event SS at the primary threshold.
    rare_failure_cfg = FailureConfig(q_crit_ml_min=150.0)
    seed_runs = []
    for seed in seeds:
        res = subset_simulation(
            dist_cfg=dist_cfg,
            ss_cfg=ss_cfg,
            model_cfg=model_cfg,
            driver_cfg=driver_cfg,
            sim_cfg=sim_cfg,
            failure_cfg=rare_failure_cfg,
            seed=seed,
            progress_cb=None,
        )
        acceptance_rates = _extract_acceptance_rates(res["levels"])
        seed_runs.append(
            {
                "seed": seed,
                "pf_estimate": float(res["pf_estimate"]),
                "n_levels": len(res["levels"]),
                "n_failures_final_level": int(np.sum(res["g_values"] < 0.0)),
                "acceptance_rates": acceptance_rates,
                "acceptance_rate_median": float(np.median(acceptance_rates)) if len(acceptance_rates) > 0 else None,
            }
        )

    pf_vals = np.array([r["pf_estimate"] for r in seed_runs], dtype=float)
    pf_ci_low, pf_ci_high = _bootstrap_ci(
        pf_vals,
        n_boot=max(1000, int(bootstrap_samples)),
        alpha=0.05,
        seed=seeds[0] if len(seeds) > 0 else 12345,
    )

    # 2) Intermediate-event trust calibration: SS vs brute-force MC.
    inter_failure_cfg = FailureConfig(q_crit_ml_min=intermediate_qcrit)
    ss_inter = subset_simulation(
        dist_cfg=dist_cfg,
        ss_cfg=ss_cfg,
        model_cfg=model_cfg,
        driver_cfg=driver_cfg,
        sim_cfg=sim_cfg,
        failure_cfg=inter_failure_cfg,
        seed=seeds[0],
        progress_cb=None,
    )
    mc_inter = prior_monte_carlo(
        dist_cfg=dist_cfg,
        model_cfg=model_cfg,
        driver_cfg=driver_cfg,
        sim_cfg=sim_cfg,
        failure_cfg=inter_failure_cfg,
        n_samples=mc_samples,
        seed=seeds[0],
        progress_cb=None,
    )
    mc_inter_fail_count = int(np.sum(mc_inter["g_values"] < 0.0))

    # 3) Unconditional baseline distribution under the prior at primary threshold.
    mc_uncond = prior_monte_carlo(
        dist_cfg=dist_cfg,
        model_cfg=model_cfg,
        driver_cfg=driver_cfg,
        sim_cfg=sim_cfg,
        failure_cfg=rare_failure_cfg,
        n_samples=mc_samples,
        seed=seeds[-1],
        progress_cb=None,
    )

    quality = _quality_gates(
        pf_vals=pf_vals,
        seed_runs=seed_runs,
        mc_inter_fail_count=mc_inter_fail_count,
        target_cov_max=target_cov_max,
        acceptance_rate_min=acceptance_rate_min,
        acceptance_rate_max=acceptance_rate_max,
        min_intermediate_mc_failures=min_intermediate_mc_failures,
    )

    report = {
        "profile": profile,
        "seeds": seeds,
        "manifest": manifest,
        "primary_failure": {"q_crit_ml_min": 150.0, "definition": "Q_mean < 150"},
        "seed_sweep": {
            "runs": seed_runs,
            "pf_mean": float(np.mean(pf_vals)),
            "pf_std": float(np.std(pf_vals)),
            "pf_cov": float(np.std(pf_vals) / max(np.mean(pf_vals), 1e-12)),
            "pf_mean_ci95_bootstrap": [pf_ci_low, pf_ci_high],
            "bootstrap_samples": int(max(1000, int(bootstrap_samples))),
            "pf_min": float(np.min(pf_vals)),
            "pf_max": float(np.max(pf_vals)),
        },
        "intermediate_event_calibration": {
            "q_crit_ml_min": float(intermediate_qcrit),
            "ss_pf_estimate": float(ss_inter["pf_estimate"]),
            "mc_pf_estimate": float(mc_inter["pf_estimate"]),
            "abs_diff": float(abs(ss_inter["pf_estimate"] - mc_inter["pf_estimate"])),
            "rel_diff_vs_mc": float(abs(ss_inter["pf_estimate"] - mc_inter["pf_estimate"]) / max(mc_inter["pf_estimate"], 1e-12)),
            "mc_samples": int(mc_samples),
            "mc_failures": int(mc_inter_fail_count),
        },
        "reporting_metrics": {
            "conditional_final_level_q_mean_stats": _q_stats(ss_inter["q_mean_distribution"]),
            "unconditional_prior_q_mean_stats": _q_stats(mc_uncond["q_mean_distribution"]),
            "unconditional_prior_pf_at_primary_threshold": float(mc_uncond["pf_estimate"]),
        },
        "quality_gates": quality,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "validation_summary.json").open("w", encoding="utf-8") as fp:
        json.dump(report, fp, indent=2)

    with (output_dir / "run_manifest.json").open("w", encoding="utf-8") as fp:
        json.dump(manifest, fp, indent=2)

    with (output_dir / "seed_sweep_runs.csv").open("w", encoding="utf-8") as fp:
        fp.write("seed,pf_estimate,n_levels,n_failures_final_level,acceptance_rate_median\n")
        for run in seed_runs:
            acc_med = "" if run["acceptance_rate_median"] is None else f"{run['acceptance_rate_median']:.6f}"
            fp.write(
                f"{run['seed']},{run['pf_estimate']:.12e},{run['n_levels']},{run['n_failures_final_level']},"
                f"{acc_med}\n"
            )

    print("Validation pass complete.")
    print(f"  Profile: {profile}")
    print(
        "  Seed sweep P(F): "
        f"mean={report['seed_sweep']['pf_mean']:.3e}, "
        f"std={report['seed_sweep']['pf_std']:.3e}, "
        f"CoV={report['seed_sweep']['pf_cov']:.3f}"
    )
    print(
        "  Intermediate calibration "
        f"(Q_crit={intermediate_qcrit:.1f}): SS={report['intermediate_event_calibration']['ss_pf_estimate']:.3e}, "
        f"MC={report['intermediate_event_calibration']['mc_pf_estimate']:.3e}"
    )
    print(f"  Quality gates overall pass: {report['quality_gates']['overall_pass']}")
    print(f"  Output: {output_dir / 'validation_summary.json'}")

    return report


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Quick validation pass for rare-event reliability outputs")
    parser.add_argument("--profile", choices=["smoke", "quick", "production"], default="quick")
    parser.add_argument("--seeds", default="123,456,789", help="Comma-separated list of integer seeds")
    parser.add_argument("--n-seeds", type=int, default=0, help="If >0, generate seeds from --seed-base.")
    parser.add_argument("--seed-base", type=int, default=123, help="Base RNG seed used to generate seed list.")
    parser.add_argument("--intermediate-qcrit", type=float, default=500.0)
    parser.add_argument("--mc-samples", type=int, default=1200)
    parser.add_argument("--bootstrap-samples", type=int, default=5000)
    parser.add_argument("--target-cov-max", type=float, default=0.50)
    parser.add_argument("--acceptance-rate-min", type=float, default=0.15)
    parser.add_argument("--acceptance-rate-max", type=float, default=0.70)
    parser.add_argument("--min-intermediate-mc-failures", type=int, default=10)
    parser.add_argument("--out-dir", default="outputs/rare_event_validation")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    if args.n_seeds and args.n_seeds > 0:
        rng = np.random.default_rng(args.seed_base)
        seed_list = [int(x) for x in rng.integers(1, 10_000_000, size=args.n_seeds)]
    else:
        seed_list = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]

    run_validation(
        profile=args.profile,
        seeds=seed_list,
        intermediate_qcrit=args.intermediate_qcrit,
        mc_samples=args.mc_samples,
        output_dir=Path(args.out_dir),
        bootstrap_samples=args.bootstrap_samples,
        target_cov_max=args.target_cov_max,
        acceptance_rate_min=args.acceptance_rate_min,
        acceptance_rate_max=args.acceptance_rate_max,
        min_intermediate_mc_failures=args.min_intermediate_mc_failures,
    )
