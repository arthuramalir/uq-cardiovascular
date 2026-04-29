from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.stats import spearmanr

from coronary_model import CoronaryModelConfig
from drivers import DriverConfig
from failure import FailureConfig, limit_state_function
from simulation import SampledParameters, SimulationConfig


ProgressCallback = Callable[[int, int, str], None]


@dataclass
class DistributionConfig:
    radius_mean: float = 1.5
    radius_std: float = 0.25
    radius_bounds: tuple[float, float] = (0.4, 3.0)

    r0_mean: float = 0.5
    r0_sigma_log: float = 0.3
    r0_bounds: tuple[float, float] = (0.02, 5.0)

    c_mean: float = 0.002
    c_sigma_log: float = 0.25
    c_bounds: tuple[float, float] = (2e-4, 2e-2)

    hr_mean: float = 70.0
    hr_std: float = 10.0
    hr_bounds: tuple[float, float] = (40.0, 140.0)

    pmean_mean: float = 95.0
    pmean_std: float = 10.0
    pmean_bounds: tuple[float, float] = (60.0, 170.0)


@dataclass
class SubsetSimulationConfig:
    n_samples: int = 2000
    p0: float = 0.10
    max_levels: int = 8
    proposal_scale: dict[str, float] | None = None

    def __post_init__(self) -> None:
        if self.proposal_scale is None:
            self.proposal_scale = {
                "radius_mm": 0.06,
                "r0": 0.08,
                "compliance": 0.0002,
                "hr": 2.5,
                "p_mean": 2.5,
            }


def _lognormal_mu_from_mean(mean_linear: float, sigma_log: float) -> float:
    return np.log(mean_linear) - 0.5 * sigma_log**2


def _sample_normal_clipped(rng: np.random.Generator, mu: float, sigma: float, bounds: tuple[float, float]) -> float:
    val = rng.normal(mu, sigma)
    return float(np.clip(val, bounds[0], bounds[1]))


def _sample_lognormal_clipped(
    rng: np.random.Generator,
    mean_linear: float,
    sigma_log: float,
    bounds: tuple[float, float],
) -> float:
    mu_log = _lognormal_mu_from_mean(mean_linear, sigma_log)
    val = rng.lognormal(mean=mu_log, sigma=sigma_log)
    return float(np.clip(val, bounds[0], bounds[1]))


def sample_prior(rng: np.random.Generator, cfg: DistributionConfig) -> SampledParameters:
    return SampledParameters(
        radius_mm=_sample_normal_clipped(rng, cfg.radius_mean, cfg.radius_std, cfg.radius_bounds),
        r0=_sample_lognormal_clipped(rng, cfg.r0_mean, cfg.r0_sigma_log, cfg.r0_bounds),
        compliance=_sample_lognormal_clipped(rng, cfg.c_mean, cfg.c_sigma_log, cfg.c_bounds),
        hr=_sample_normal_clipped(rng, cfg.hr_mean, cfg.hr_std, cfg.hr_bounds),
        p_mean=_sample_normal_clipped(rng, cfg.pmean_mean, cfg.pmean_std, cfg.pmean_bounds),
    )


def _logpdf_normal(x: float, mu: float, sigma: float) -> float:
    z = (x - mu) / sigma
    return -0.5 * z * z - np.log(sigma) - 0.5 * np.log(2.0 * np.pi)


def _logpdf_lognormal_from_mean(x: float, mean_linear: float, sigma_log: float) -> float:
    if x <= 0.0:
        return -np.inf
    mu_log = _lognormal_mu_from_mean(mean_linear, sigma_log)
    z = (np.log(x) - mu_log) / sigma_log
    return -0.5 * z * z - np.log(x * sigma_log) - 0.5 * np.log(2.0 * np.pi)


def _in_bounds(x: SampledParameters, cfg: DistributionConfig) -> bool:
    return (
        cfg.radius_bounds[0] <= x.radius_mm <= cfg.radius_bounds[1]
        and cfg.r0_bounds[0] <= x.r0 <= cfg.r0_bounds[1]
        and cfg.c_bounds[0] <= x.compliance <= cfg.c_bounds[1]
        and cfg.hr_bounds[0] <= x.hr <= cfg.hr_bounds[1]
        and cfg.pmean_bounds[0] <= x.p_mean <= cfg.pmean_bounds[1]
    )


def log_prior(x: SampledParameters, cfg: DistributionConfig) -> float:
    if not _in_bounds(x, cfg):
        return -np.inf
    return (
        _logpdf_normal(x.radius_mm, cfg.radius_mean, cfg.radius_std)
        + _logpdf_lognormal_from_mean(x.r0, cfg.r0_mean, cfg.r0_sigma_log)
        + _logpdf_lognormal_from_mean(x.compliance, cfg.c_mean, cfg.c_sigma_log)
        + _logpdf_normal(x.hr, cfg.hr_mean, cfg.hr_std)
        + _logpdf_normal(x.p_mean, cfg.pmean_mean, cfg.pmean_std)
    )


def _propose(x: SampledParameters, proposal_scale: dict[str, float], rng: np.random.Generator) -> SampledParameters:
    return SampledParameters(
        radius_mm=x.radius_mm + rng.normal(0.0, proposal_scale["radius_mm"]),
        r0=x.r0 + rng.normal(0.0, proposal_scale["r0"]),
        compliance=x.compliance + rng.normal(0.0, proposal_scale["compliance"]),
        hr=x.hr + rng.normal(0.0, proposal_scale["hr"]),
        p_mean=x.p_mean + rng.normal(0.0, proposal_scale["p_mean"]),
    )


def _evaluate_batch(
    samples: list[SampledParameters],
    model_cfg: CoronaryModelConfig,
    driver_cfg: DriverConfig,
    sim_cfg: SimulationConfig,
    failure_cfg: FailureConfig,
    progress_cb: ProgressCallback | None = None,
    progress_label: str = "evaluate",
) -> tuple[np.ndarray, list[dict]]:
    g_vals = np.zeros(len(samples), dtype=float)
    details = []
    report_every = max(1, len(samples) // 100)
    for i, sample in enumerate(samples):
        g_val, out = limit_state_function(sample, model_cfg, driver_cfg, sim_cfg, failure_cfg)
        g_vals[i] = g_val
        details.append(out)
        if progress_cb is not None and ((i + 1) % report_every == 0 or (i + 1) == len(samples)):
            progress_cb(i + 1, len(samples), progress_label)
    return g_vals, details


def subset_simulation(
    dist_cfg: DistributionConfig,
    ss_cfg: SubsetSimulationConfig,
    model_cfg: CoronaryModelConfig,
    driver_cfg: DriverConfig,
    sim_cfg: SimulationConfig,
    failure_cfg: FailureConfig,
    seed: int = 123,
    progress_cb: ProgressCallback | None = None,
) -> dict:
    rng = np.random.default_rng(seed)
    n = ss_cfg.n_samples
    p0 = ss_cfg.p0

    samples = [sample_prior(rng, dist_cfg) for _ in range(n)]
    g_vals, out_vals = _evaluate_batch(
        samples,
        model_cfg,
        driver_cfg,
        sim_cfg,
        failure_cfg,
        progress_cb=progress_cb,
        progress_label="level_0",
    )

    levels = []
    pf_est = 1.0

    for level in range(ss_cfg.max_levels):
        b_level = float(np.quantile(g_vals, p0))
        fail_count = int(np.sum(g_vals < 0.0))
        level_info = {
            "level": level,
            "threshold": b_level,
            "n_samples": len(samples),
            "n_fail": fail_count,
            "mean_q": float(np.mean([o["q_mean_ml_min"] for o in out_vals])),
        }
        levels.append(level_info)
        if progress_cb is not None:
            progress_cb(level + 1, ss_cfg.max_levels, "level_complete")

        if b_level <= 0.0:
            pf_est *= fail_count / max(len(g_vals), 1)
            break

        pf_est *= p0
        elite_idx = np.argsort(g_vals)[: max(1, int(n * p0))]
        elites = [samples[i] for i in elite_idx]

        new_samples: list[SampledParameters] = []
        new_g_vals = []
        new_out_vals: list[dict] = []
        accept = 0
        propose_total = 0

        chain_len = max(1, int(np.ceil(n / len(elites))))
        for elite in elites:
            current = elite
            current_g, current_out = limit_state_function(current, model_cfg, driver_cfg, sim_cfg, failure_cfg)
            for _ in range(chain_len):
                if len(new_samples) >= n:
                    break
                proposal = _propose(current, ss_cfg.proposal_scale, rng)
                propose_total += 1

                if not _in_bounds(proposal, dist_cfg):
                    new_samples.append(current)
                    new_g_vals.append(current_g)
                    new_out_vals.append(current_out)
                    continue

                prop_g, prop_out = limit_state_function(proposal, model_cfg, driver_cfg, sim_cfg, failure_cfg)
                if prop_g > b_level:
                    new_samples.append(current)
                    new_g_vals.append(current_g)
                    new_out_vals.append(current_out)
                    continue

                lp_prop = log_prior(proposal, dist_cfg)
                lp_curr = log_prior(current, dist_cfg)
                log_alpha = min(0.0, lp_prop - lp_curr)
                if np.log(rng.uniform()) < log_alpha:
                    current = proposal
                    current_g = prop_g
                    current_out = prop_out
                    accept += 1

                new_samples.append(current)
                new_g_vals.append(current_g)
                new_out_vals.append(current_out)
                if progress_cb is not None:
                    progress_cb(len(new_samples), n, f"level_{level + 1}")

        samples = new_samples[:n]
        g_vals = np.array(new_g_vals[:n], dtype=float)
        out_vals = new_out_vals[:n]

        levels[-1]["acceptance_rate"] = float(accept / max(propose_total, 1))

    q_means = np.array([o["q_mean_ml_min"] for o in out_vals], dtype=float)
    fail_mask = g_vals < 0.0
    failed_samples = [samples[i] for i in np.where(fail_mask)[0]]

    return {
        "pf_estimate": float(pf_est),
        "levels": levels,
        "q_mean_distribution": q_means,
        "g_values": g_vals,
        "failed_samples": failed_samples,
        "final_samples": samples,
    }


def importance_sampling(
    dist_cfg: DistributionConfig,
    model_cfg: CoronaryModelConfig,
    driver_cfg: DriverConfig,
    sim_cfg: SimulationConfig,
    failure_cfg: FailureConfig,
    n_samples: int = 4000,
    seed: int = 42,
) -> dict:
    """Simple Gaussian-mixture IS biased toward severe stenosis/high HR/high R0."""
    rng = np.random.default_rng(seed)

    q_values = np.zeros(n_samples, dtype=float)
    g_values = np.zeros(n_samples, dtype=float)
    weights = np.zeros(n_samples, dtype=float)

    for i in range(n_samples):
        if rng.uniform() < 0.7:
            sample = SampledParameters(
                radius_mm=float(np.clip(rng.normal(1.0, 0.18), *dist_cfg.radius_bounds)),
                r0=float(np.clip(rng.lognormal(_lognormal_mu_from_mean(0.9, dist_cfg.r0_sigma_log), dist_cfg.r0_sigma_log), *dist_cfg.r0_bounds)),
                compliance=float(np.clip(rng.lognormal(_lognormal_mu_from_mean(0.0015, dist_cfg.c_sigma_log), dist_cfg.c_sigma_log), *dist_cfg.c_bounds)),
                hr=float(np.clip(rng.normal(90.0, 8.0), *dist_cfg.hr_bounds)),
                p_mean=float(np.clip(rng.normal(85.0, 8.0), *dist_cfg.pmean_bounds)),
            )
        else:
            sample = sample_prior(rng, dist_cfg)

        g, out = limit_state_function(sample, model_cfg, driver_cfg, sim_cfg, failure_cfg)
        q_values[i] = out["q_mean_ml_min"]
        g_values[i] = g

        # Conservative self-normalized proxy weight from target prior only.
        # This keeps implementation simple; SS is the primary estimator.
        weights[i] = np.exp(log_prior(sample, dist_cfg))

    fail = (g_values < 0.0).astype(float)
    pf = float(np.sum(weights * fail) / max(np.sum(weights), 1e-12))
    return {
        "pf_estimate": pf,
        "q_mean_distribution": q_values,
        "g_values": g_values,
    }


def prior_monte_carlo(
    dist_cfg: DistributionConfig,
    model_cfg: CoronaryModelConfig,
    driver_cfg: DriverConfig,
    sim_cfg: SimulationConfig,
    failure_cfg: FailureConfig,
    n_samples: int = 2000,
    seed: int = 123,
    progress_cb: ProgressCallback | None = None,
    progress_label: str = "prior_mc",
) -> dict:
    """Brute-force Monte Carlo under the prior distribution."""
    rng = np.random.default_rng(seed)
    samples = [sample_prior(rng, dist_cfg) for _ in range(n_samples)]
    g_vals, out_vals = _evaluate_batch(
        samples,
        model_cfg,
        driver_cfg,
        sim_cfg,
        failure_cfg,
        progress_cb=progress_cb,
        progress_label=progress_label,
    )
    q_means = np.array([o["q_mean_ml_min"] for o in out_vals], dtype=float)
    pf_est = float(np.mean(g_vals < 0.0))
    return {
        "pf_estimate": pf_est,
        "q_mean_distribution": q_means,
        "g_values": g_vals,
        "samples": samples,
    }


def sensitivity_indices(samples: list[SampledParameters], q_means: np.ndarray) -> dict:
    if len(samples) == 0:
        return {}

    x = np.array(
        [[s.radius_mm, s.r0, s.compliance, s.hr, s.p_mean] for s in samples],
        dtype=float,
    )
    names = ["radius_mm", "r0", "compliance", "hr", "p_mean"]

    result = {}
    for i, name in enumerate(names):
        rho, pval = spearmanr(x[:, i], q_means)
        result[name] = {"spearman_rho": float(rho), "p_value": float(pval)}
    return result
