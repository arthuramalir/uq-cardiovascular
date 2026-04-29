"""
Phase 2: Surrogate Generation and Design-of-Experiments

Generate a design set (Sobol or LHS sampling), run deterministic solver on all samples,
extract target outputs, and prepare data for PCE training.

Outputs saved to: outputs/uq_design_set.csv, outputs/uq_design_samples.npy, etc.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
from scipy.stats import qmc
from tqdm import tqdm

from coronary_model import CoronaryModelConfig
from drivers import DriverConfig
from reliability import DistributionConfig, sample_prior
from simulation import SampledParameters, SimulationConfig, simulate_coronary_cycle


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class DesignOutput(NamedTuple):
    """Container for design set output metrics."""

    # Input parameters
    radius_mm: float
    r0: float
    compliance: float
    hr: float
    p_mean: float
    # Target scalar outputs (last cycle averaged)
    q_mean_ml_min: float
    p_sys: float
    p_dia: float
    p_mean_out: float
    ffr: float
    # Waveform descriptors (last cycle)
    q_mean_normalized: float  # Q_mean / Q_nominal for normalization


class WaveformMetrics(NamedTuple):
    """Per-waveform-sample metrics."""

    time_points: int
    q_sys: float
    q_dia: float
    q_amplitude: float
    p_pulse: float
    correlation_q_p: float


def _generate_sobol_samples(
    n_samples: int,
    cfg: DistributionConfig,
    seed: int = 42,
) -> tuple[np.ndarray, list[str]]:
    """
    Generate Sobol quasi-random samples in [0,1]^5 and transform to parameter space.

    Returns:
        samples: (n_samples, 5) array of transformed parameters
        param_names: list of parameter names
    """
    param_names = ["radius_mm", "r0", "compliance", "hr", "p_mean"]

    # Generate Sobol sequence in [0, 1]^5.
    # Use random_base2 to preserve balance properties and avoid warnings.
    sampler = qmc.Sobol(d=5, scramble=True, seed=seed)
    m = int(np.ceil(np.log2(max(1, n_samples))))
    u_samples = sampler.random_base2(m=m)[:n_samples]  # (n_samples, 5)

    # Transform to parameter space via inverse CDF (Gaussian + Lognormal)
    samples = np.zeros((n_samples, 5))

    for i in range(n_samples):
        u = u_samples[i]

        # radius_mm: Normal(mu, sigma) clipped
        from scipy.stats import norm

        samples[i, 0] = norm.ppf(u[0], loc=cfg.radius_mean, scale=cfg.radius_std)
        samples[i, 0] = np.clip(samples[i, 0], cfg.radius_bounds[0], cfg.radius_bounds[1])

        # r0: Lognormal clipped
        from scipy.stats import lognorm

        sigma_log = cfg.r0_sigma_log
        mu_log = np.log(cfg.r0_mean) - 0.5 * sigma_log**2
        samples[i, 1] = lognorm.ppf(u[1], s=sigma_log, scale=np.exp(mu_log))
        samples[i, 1] = np.clip(samples[i, 1], cfg.r0_bounds[0], cfg.r0_bounds[1])

        # compliance: Lognormal clipped
        sigma_log = cfg.c_sigma_log
        mu_log = np.log(cfg.c_mean) - 0.5 * sigma_log**2
        samples[i, 2] = lognorm.ppf(u[2], s=sigma_log, scale=np.exp(mu_log))
        samples[i, 2] = np.clip(samples[i, 2], cfg.c_bounds[0], cfg.c_bounds[1])

        # hr: Normal(mu, sigma) clipped
        samples[i, 3] = norm.ppf(u[3], loc=cfg.hr_mean, scale=cfg.hr_std)
        samples[i, 3] = np.clip(samples[i, 3], cfg.hr_bounds[0], cfg.hr_bounds[1])

        # p_mean: Normal(mu, sigma) clipped
        samples[i, 4] = norm.ppf(u[4], loc=cfg.pmean_mean, scale=cfg.pmean_std)
        samples[i, 4] = np.clip(samples[i, 4], cfg.pmean_bounds[0], cfg.pmean_bounds[1])

    return samples, param_names


def _generate_lhs_samples(
    n_samples: int,
    cfg: DistributionConfig,
    seed: int = 42,
) -> tuple[np.ndarray, list[str]]:
    """
    Generate Latin Hypercube samples and transform to parameter space.

    Returns:
        samples: (n_samples, 5) array
        param_names: list of parameter names
    """
    param_names = ["radius_mm", "r0", "compliance", "hr", "p_mean"]

    sampler = qmc.LatinHypercube(d=5, seed=seed)
    u_samples = sampler.random(n=n_samples)

    samples = np.zeros((n_samples, 5))

    from scipy.stats import norm, lognorm

    for i in range(n_samples):
        u = u_samples[i]
        samples[i, 0] = norm.ppf(u[0], loc=cfg.radius_mean, scale=cfg.radius_std)
        samples[i, 0] = np.clip(samples[i, 0], cfg.radius_bounds[0], cfg.radius_bounds[1])

        sigma_log = cfg.r0_sigma_log
        mu_log = np.log(cfg.r0_mean) - 0.5 * sigma_log**2
        samples[i, 1] = lognorm.ppf(u[1], s=sigma_log, scale=np.exp(mu_log))
        samples[i, 1] = np.clip(samples[i, 1], cfg.r0_bounds[0], cfg.r0_bounds[1])

        sigma_log = cfg.c_sigma_log
        mu_log = np.log(cfg.c_mean) - 0.5 * sigma_log**2
        samples[i, 2] = lognorm.ppf(u[2], s=sigma_log, scale=np.exp(mu_log))
        samples[i, 2] = np.clip(samples[i, 2], cfg.c_bounds[0], cfg.c_bounds[1])

        samples[i, 3] = norm.ppf(u[3], loc=cfg.hr_mean, scale=cfg.hr_std)
        samples[i, 3] = np.clip(samples[i, 3], cfg.hr_bounds[0], cfg.hr_bounds[1])

        samples[i, 4] = norm.ppf(u[4], loc=cfg.pmean_mean, scale=cfg.pmean_std)
        samples[i, 4] = np.clip(samples[i, 4], cfg.pmean_bounds[0], cfg.pmean_bounds[1])

    return samples, param_names


def run_design_set(
    n_samples: int = 750,
    method: str = "sobol",
    seed: int = 42,
    output_dir: Path = Path("outputs"),
    verbose: bool = True,
) -> pd.DataFrame:
    """
    Generate and run design set samples through solver.

    Args:
        n_samples: Number of design samples
        method: "sobol" or "lhs"
        seed: Random seed
        output_dir: Where to save results
        verbose: Print progress

    Returns:
        DataFrame with all samples and outputs
    """
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load default configurations
    config_path = PROJECT_ROOT / "config" / "experiment_config.json"
    with config_path.open(encoding="utf-8") as f:
        config_data = json.load(f)

    model_cfg = CoronaryModelConfig()
    driver_cfg = DriverConfig(
        p_mean=config_data["simulation"].get("p_mean", 95.0),
        a_a=0.5,
        p_sys=120.0,
        p_dias=80.0,
        hr=70.0,
        k_im=0.55,
    )
    sim_cfg = SimulationConfig(
        n_cycles=config_data["simulation"].get("n_cycles", 20),
        points_per_cycle=config_data["simulation"].get("points_per_cycle", 250),
        pc0=config_data["simulation"].get("pc0", 85.0),
    )
    dist_cfg = DistributionConfig()

    # Generate design samples
    if method.lower() == "sobol":
        samples, param_names = _generate_sobol_samples(n_samples, dist_cfg, seed=seed)
    elif method.lower() == "lhs":
        samples, param_names = _generate_lhs_samples(n_samples, dist_cfg, seed=seed)
    else:
        raise ValueError(f"Unknown method: {method}")

    if verbose:
        print(f"Generated {n_samples} {method.upper()} samples")

    # Run solver on all samples
    results = []
    failed_indices = []

    for idx in tqdm(
        range(n_samples),
        desc="Running design set",
        disable=not verbose,
    ):
        try:
            sample = SampledParameters(
                radius_mm=samples[idx, 0],
                r0=samples[idx, 1],
                compliance=samples[idx, 2],
                hr=samples[idx, 3],
                p_mean=samples[idx, 4],
            )

            output = simulate_coronary_cycle(
                sample=sample,
                model_cfg=model_cfg,
                base_driver=driver_cfg,
                sim_cfg=sim_cfg,
            )

            # Extract outputs from simulation
            t = output["t"]
            pc = output["pc"]
            q_out = output["q_out"]
            q_mean_ml_min = output["q_mean_ml_min"]
            driver = output["driver"]

            # Compute metrics for last cycle
            t_end = driver.period * sim_cfg.n_cycles
            t0_last = t_end - driver.period
            mask_last = t >= t0_last

            # Pressure metrics (last cycle)
            pc_last = pc[mask_last]
            p_sys = float(np.max(pc_last))
            p_dia = float(np.min(pc_last))
            p_mean = float(np.trapz(pc_last, t[mask_last]) / driver.period)

            # FFR proxy from pressure ratio over the last cycle.
            # Clinical FFR is Pd/Pa under hyperemia; here we use the model distal pressure
            # state (pc) over aortic pressure (pa) as a reduced-order surrogate.
            pa_last = output["pa"][mask_last]
            pa_mean_last = float(np.trapz(pa_last, t[mask_last]) / driver.period)
            pc_mean_last = p_mean
            ffr = pc_mean_last / max(pa_mean_last, 1e-8)
            ffr = float(np.clip(ffr, 0.0, 1.0))

            result = DesignOutput(
                radius_mm=sample.radius_mm,
                r0=sample.r0,
                compliance=sample.compliance,
                hr=sample.hr,
                p_mean=sample.p_mean,  # Fixed field name
                q_mean_ml_min=q_mean_ml_min,
                p_sys=p_sys,
                p_dia=p_dia,
                p_mean_out=p_mean,
                ffr=ffr,
                q_mean_normalized=q_mean_ml_min / 250.0,  # Normalized by nominal
            )
            results.append(result._asdict())

        except Exception as e:
            if verbose:
                print(f"Sample {idx} failed: {e}")
            failed_indices.append(idx)

    if verbose:
        print(f"Completed {len(results)}/{n_samples} samples ({len(failed_indices)} failed)")

    # Create DataFrame
    df = pd.DataFrame(results)

    # Save outputs
    df.to_csv(output_dir / "uq_design_set.csv", index=False)
    np.save(output_dir / "uq_design_samples.npy", samples)
    np.save(output_dir / "uq_design_failed_idx.npy", np.array(failed_indices))

    metadata = {
        "method": method,
        "n_samples": n_samples,
        "seed": seed,
        "n_completed": len(results),
        "n_failed": len(failed_indices),
        "param_names": param_names,
    }
    with open(output_dir / "uq_design_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    if verbose:
        print(f"\nDesign set saved to {output_dir}/")
        print(f"  CSV: {output_dir / 'uq_design_set.csv'}")
        print(f"  Samples: {output_dir / 'uq_design_samples.npy'}")
        print(f"  Metadata: {output_dir / 'uq_design_metadata.json'}")

    return df


if __name__ == "__main__":
    import sys

    n_samples = int(sys.argv[1]) if len(sys.argv) > 1 else 750
    method = sys.argv[2] if len(sys.argv) > 2 else "sobol"

    df = run_design_set(n_samples=n_samples, method=method, seed=42)
    print("\nDesign set summary:")
    print(df.describe())
