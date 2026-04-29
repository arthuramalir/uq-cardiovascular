from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
import time

import matplotlib.pyplot as plt
import numpy as np

from coronary_model import CoronaryModelConfig
from drivers import DriverConfig
from failure import FailureConfig
from reliability import (
    DistributionConfig,
    SubsetSimulationConfig,
    sensitivity_indices,
    subset_simulation,
)
from simulation import SimulationConfig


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


def _run_manifest(
    profile: str,
    seed: int,
    out_dir_name: str,
    model_cfg: CoronaryModelConfig,
    driver_cfg: DriverConfig,
    sim_cfg: SimulationConfig,
    failure_cfg: FailureConfig,
    dist_cfg: DistributionConfig,
    ss_cfg: SubsetSimulationConfig,
) -> dict:
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "profile": profile,
        "seed": int(seed),
        "output_subdir": out_dir_name,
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
            "failure_cfg": failure_cfg.__dict__,
            "dist_cfg": dist_cfg.__dict__,
            "ss_cfg": {
                "n_samples": int(ss_cfg.n_samples),
                "p0": float(ss_cfg.p0),
                "max_levels": int(ss_cfg.max_levels),
                "proposal_scale": ss_cfg.proposal_scale,
            },
        },
    }


def _save_outputs(result: dict, out_dir: Path, manifest: dict | None = None) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    q_means = result["q_mean_distribution"]
    g_vals = result["g_values"]
    samples = result["final_samples"]

    # Save per-sample table.
    table_path = out_dir / "rare_event_samples.csv"
    with table_path.open("w", encoding="utf-8") as fp:
        fp.write("radius_mm,r0,compliance,hr,p_mean,q_mean_ml_min,g_value,failure\n")
        for s, qv, gv in zip(samples, q_means, g_vals):
            fp.write(
                f"{s.radius_mm:.6f},{s.r0:.6f},{s.compliance:.8f},{s.hr:.6f},{s.p_mean:.6f},"
                f"{qv:.6f},{gv:.6f},{int(gv < 0.0)}\n"
            )

    # Save summary JSON.
    sensitivity = sensitivity_indices(samples, q_means)
    summary = {
        "pf_estimate": result["pf_estimate"],
        "n_levels": len(result["levels"]),
        "levels": result["levels"],
        "acceptance_rates": _extract_acceptance_rates(result["levels"]),
        "q_mean_stats": {
            "mean": float(np.mean(q_means)),
            "std": float(np.std(q_means)),
            "p05": float(np.quantile(q_means, 0.05)),
            "p50": float(np.quantile(q_means, 0.50)),
            "p95": float(np.quantile(q_means, 0.95)),
        },
        "n_failures_final_level": int(np.sum(g_vals < 0.0)),
        "sensitivity": sensitivity,
    }
    if manifest is not None:
        summary["manifest"] = manifest

    with (out_dir / "rare_event_summary.json").open("w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)

    if manifest is not None:
        with (out_dir / "run_manifest.json").open("w", encoding="utf-8") as fp:
            json.dump(manifest, fp, indent=2)

    # Plot 1: Q_mean histogram + critical line.
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(q_means, bins=40, color="tab:blue", alpha=0.75, edgecolor="black")
    ax.axvline(150.0, color="tab:red", linestyle="--", linewidth=2.0, label="Q_crit = 150 mL/min")
    ax.set_title("Distribution of Cycle-Averaged Coronary Flow")
    ax.set_xlabel("Q_mean (mL/min)")
    ax.set_ylabel("Count")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "q_mean_histogram.png", dpi=150)
    plt.close(fig)

    # Plot 2: Pf convergence by level.
    levels = result["levels"]
    if len(levels) > 0:
        p_cum = []
        p_tmp = 1.0
        for i, lv in enumerate(levels):
            if lv["threshold"] <= 0.0:
                p_tmp *= lv["n_fail"] / max(lv["n_samples"], 1)
            elif i == 0:
                p_tmp *= 0.1
            else:
                p_tmp *= 0.1
            p_cum.append(p_tmp)

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot(range(len(p_cum)), p_cum, marker="o", color="tab:green")
        ax.set_yscale("log")
        ax.set_xlabel("Subset Level")
        ax.set_ylabel("Estimated P(F)")
        ax.set_title("Subset Simulation Convergence")
        ax.grid(alpha=0.25)
        fig.tight_layout()
        fig.savefig(out_dir / "pf_convergence.png", dpi=150)
        plt.close(fig)

    # Plot 3: radius vs Q_mean scatter.
    r_vals = np.array([s.radius_mm for s in samples], dtype=float)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(r_vals, q_means, s=12, alpha=0.6, color="tab:purple")
    ax.axhline(150.0, color="tab:red", linestyle="--", linewidth=1.8)
    ax.set_xlabel("Stenosis Radius r (mm)")
    ax.set_ylabel("Q_mean (mL/min)")
    ax.set_title("Stenosis Radius vs Coronary Flow")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "radius_vs_qmean.png", dpi=150)
    plt.close(fig)


class LiveProgress:
    def __init__(self, total_work: int) -> None:
        self.total_work = max(1, total_work)
        self.start_time = time.time()
        self.completed = 0
        self.current_label = "init"

    def _render(self) -> None:
        frac = min(1.0, self.completed / self.total_work)
        pct = 100.0 * frac
        width = 32
        filled = int(width * frac)
        bar = "#" * filled + "-" * (width - filled)

        elapsed = time.time() - self.start_time
        if self.completed > 0:
            eta = elapsed * (self.total_work - self.completed) / self.completed
        else:
            eta = 0.0

        msg = (
            f"\r[{bar}] {pct:6.2f}% | {self.completed}/{self.total_work} "
            f"| stage={self.current_label} | elapsed={elapsed:7.1f}s | eta={eta:7.1f}s"
        )
        print(msg, end="", flush=True)

    def update_stage(self, stage_done: int, stage_total: int, label: str) -> None:
        self.current_label = label

        if label.startswith("level_"):
            # Map level-local progress onto a global budget.
            try:
                level_idx = int(label.split("_")[1])
            except (IndexError, ValueError):
                level_idx = 0
            base = min(level_idx * stage_total, self.total_work)
            self.completed = min(base + stage_done, self.total_work)
        elif label == "level_complete":
            # Keep rendering even when only level checkpoint is reported.
            self.completed = max(self.completed, min(stage_done * max(1, stage_total), self.total_work))

        self._render()

    def finish(self) -> None:
        self.completed = self.total_work
        self.current_label = "done"
        self._render()
        print("", flush=True)


def run_experiment(profile: str = "production", out_dir_name: str = "rare_event_coronary_flow", seed: int = 123) -> dict:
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
    sim_cfg = SimulationConfig(n_cycles=20, points_per_cycle=250, pc0=80.0)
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

    ss_cfg = SubsetSimulationConfig(n_samples=2000, p0=0.10, max_levels=8)
    if profile == "quick":
        sim_cfg = SimulationConfig(n_cycles=8, points_per_cycle=120, pc0=80.0)
        ss_cfg = SubsetSimulationConfig(n_samples=120, p0=0.10, max_levels=4)

    manifest = _run_manifest(
        profile=profile,
        seed=seed,
        out_dir_name=out_dir_name,
        model_cfg=model_cfg,
        driver_cfg=driver_cfg,
        sim_cfg=sim_cfg,
        failure_cfg=failure_cfg,
        dist_cfg=dist_cfg,
        ss_cfg=ss_cfg,
    )

    # Upper-bound work budget used for a smooth global progress bar.
    total_work = ss_cfg.n_samples * (ss_cfg.max_levels + 1)
    progress = LiveProgress(total_work=total_work)

    result = subset_simulation(
        dist_cfg=dist_cfg,
        ss_cfg=ss_cfg,
        model_cfg=model_cfg,
        driver_cfg=driver_cfg,
        sim_cfg=sim_cfg,
        failure_cfg=failure_cfg,
        seed=seed,
        progress_cb=progress.update_stage,
    )
    progress.finish()

    out_dir = Path("outputs") / out_dir_name
    _save_outputs(result, out_dir, manifest=manifest)

    print("Rare-event analysis complete.")
    print(f"  Estimated P(F): {result['pf_estimate']:.3e}")
    print(f"  Levels used: {len(result['levels'])}")
    print(f"  Final-level failures: {int(np.sum(result['g_values'] < 0.0))}")
    print(f"  Seed: {seed}")
    print(f"  Outputs: {out_dir}")

    return result


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rare-event analysis for coronary flow collapse")
    parser.add_argument(
        "--profile",
        choices=["quick", "production"],
        default="production",
        help="Run profile with predefined simulation and subset settings.",
    )
    parser.add_argument(
        "--out-dir",
        default="rare_event_coronary_flow",
        help="Output subdirectory under outputs/.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=123,
        help="Random seed for subset simulation.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    run_experiment(profile=args.profile, out_dir_name=args.out_dir, seed=args.seed)
