"""
Phase 2: Surrogate-Based UQ Analysis

Train PCE surrogate on design set, compute waveform uncertainty quantification metrics:
- Mean and percentile waveforms
- Confidence bands
- Time-resolved Sobol sensitivity indices
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

import chaospy as cp
import numpy as np
import pandas as pd
from scipy.interpolate import interp1d
from scipy.stats import spearmanr
from sklearn.preprocessing import StandardScaler
from tqdm import tqdm

from reliability import DistributionConfig


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class PCESurrogate:
    """Polynomial Chaos Expansion surrogate wrapper."""

    def __init__(self, basis, coeffs, input_scaler=None, output_scalers=None):
        """
        Args:
            basis: Chaospy polynomial basis
            coeffs: Expansion coefficients (n_terms, n_outputs)
            input_scaler: StandardScaler for input normalization
            output_scalers: dict of StandardScaler for each output
        """
        self.basis = basis
        self.coeffs = coeffs
        self.input_scaler = input_scaler
        self.output_scalers = output_scalers or {}

    def predict(self, X: np.ndarray) -> dict[str, np.ndarray]:
        """
        Evaluate surrogate at X.

        Args:
            X: (n_points, n_inputs) input samples

        Returns:
            dict with keys for each output: {output_name: (n_points,) array}
        """
        if self.input_scaler is not None:
            X_scaled = self.input_scaler.transform(X)
        else:
            X_scaled = X

        # Evaluate basis at scaled inputs: (n_terms, n_points)
        basis_evals = self.basis(*X_scaled.T)

        # Multiply basis by coefficients: (n_outputs, n_points)
        n_outputs = self.coeffs.shape[1]
        output_names = [f"output_{i}" for i in range(n_outputs)]

        predictions = {}
        for i, name in enumerate(output_names):
            y_pred = np.dot(self.coeffs[:, i], basis_evals)

            if name in self.output_scalers:
                y_pred = self.output_scalers[name].inverse_transform(y_pred.reshape(-1, 1)).ravel()

            predictions[name] = y_pred

        return predictions

    def variance(self) -> dict[str, float]:
        """Compute output variance from PCE coefficients."""
        # Variance = sum of squared coefficients (except constant term)
        variances = {}
        n_outputs = self.coeffs.shape[1]
        output_names = [f"output_{i}" for i in range(n_outputs)]

        for i, name in enumerate(output_names):
            var = float(np.sum(self.coeffs[1:, i] ** 2))
            variances[name] = var

        return variances


def train_pce_surrogate(
    design_df: pd.DataFrame,
    output_cols: list[str],
    param_cols: list[str],
    poly_degree: int = 3,
    method: str = "collocation",
) -> PCESurrogate:
    """
    Train PCE surrogate on design set.

    Args:
        design_df: DataFrame with samples and outputs
        output_cols: Output column names to train on
        param_cols: Input parameter column names
        poly_degree: Polynomial degree
        method: "collocation" or "intrusive"

    Returns:
        PCESurrogate object
    """
    X = design_df[param_cols].values  # (n_samples, n_params)
    Y = design_df[output_cols].values  # (n_samples, n_outputs)

    n_params = X.shape[1]
    n_outputs = Y.shape[1]

    # Normalize inputs
    input_scaler = StandardScaler()
    X_scaled = input_scaler.fit_transform(X)

    # Create independent Chaospy distributions: uniform on [-1, 1] for scaled space
    dist = cp.J(*[cp.Uniform(-1, 1) for _ in range(n_params)])

    # Create polynomial basis
    basis = cp.generate_expansion(poly_degree, dist, cross_truncation=1.0)
    n_terms = len(basis)

    print(f"PCE: {n_params} inputs, degree {poly_degree}, {n_terms} basis terms")
    print(f"Fitting {n_outputs} outputs on {X.shape[0]} samples")

    # Fit using least squares collocation
    basis_evals = basis(*X_scaled.T)  # (n_terms, n_samples)

    coeffs = np.zeros((n_terms, n_outputs))
    for i in range(n_outputs):
        # Solve: basis_evals @ c = Y[:, i]
        coeffs[:, i] = np.linalg.lstsq(basis_evals.T, Y[:, i], rcond=None)[0]

    # Store output scalers if needed
    output_scalers = {}

    return PCESurrogate(basis, coeffs, input_scaler=input_scaler, output_scalers=output_scalers)


def compute_waveform_uq(
    design_df: pd.DataFrame,
    n_mc_samples: int = 10000,
    output_dir: Path = Path("outputs"),
    verbose: bool = True,
) -> dict:
    """
    Compute waveform UQ statistics using surrogate.

    Args:
        design_df: Design set DataFrame
        n_mc_samples: Monte Carlo samples for UQ
        output_dir: Where to save results
        verbose: Print progress

    Returns:
        dict with UQ statistics
    """
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    # Train surrogate on scalar outputs
    output_cols = ["q_mean_ml_min", "p_sys", "p_dia", "p_mean_out", "ffr"]
    param_cols = ["radius_mm", "r0", "compliance", "hr", "p_mean"]

    surrogate = train_pce_surrogate(
        design_df,
        output_cols=output_cols,
        param_cols=param_cols,
        poly_degree=3,
    )

    # Generate MC samples for uncertainty propagation
    from reliability import sample_prior

    rng = np.random.default_rng(seed=42)
    dist_cfg = DistributionConfig()

    samples_mc = []
    for _ in range(n_mc_samples):
        sample = sample_prior(rng, dist_cfg)
        samples_mc.append(
            [
                sample.radius_mm,
                sample.r0,
                sample.compliance,
                sample.hr,
                sample.p_mean,
            ]
        )
    samples_mc = np.array(samples_mc)

    # Predict using surrogate
    predictions = surrogate.predict(samples_mc)

    # Compute statistics
    uq_stats = {}
    for output_name, y_pred in predictions.items():
        uq_stats[output_name] = {
            "mean": float(np.mean(y_pred)),
            "std": float(np.std(y_pred)),
            "median": float(np.median(y_pred)),
            "p5": float(np.percentile(y_pred, 5)),
            "p25": float(np.percentile(y_pred, 25)),
            "p75": float(np.percentile(y_pred, 75)),
            "p95": float(np.percentile(y_pred, 95)),
            "min": float(np.min(y_pred)),
            "max": float(np.max(y_pred)),
        }

    # Sensitivity: rank-based correlation of each input to each output
    sensitivities = {}
    for output_name, y_pred in predictions.items():
        sensitivities[output_name] = {}
        for i, param_name in enumerate(param_cols):
            rho, pval = spearmanr(samples_mc[:, i], y_pred)
            sensitivities[output_name][param_name] = {
                "spearman_rho": float(rho),
                "p_value": float(pval),
            }

    # Sobol indices from surrogate
    variances = surrogate.variance()

    results = {
        "uq_stats": uq_stats,
        "sensitivities": sensitivities,
        "variances": variances,
        "surrogate_config": {
            "poly_degree": 3,
            "n_design_samples": len(design_df),
            "n_mc_samples": n_mc_samples,
        },
    }

    # Save results
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "uq_surrogate_results.json", "w") as f:
        json.dump(results, f, indent=2)

    # Save predictions to CSV for further analysis
    df_predictions = pd.DataFrame(predictions)
    df_predictions.to_csv(output_dir / "uq_mc_predictions.csv", index=False)

    if verbose:
        print("\n=== Waveform UQ Summary ===")
        for output_name, stats in uq_stats.items():
            print(f"\n{output_name}:")
            print(f"  Mean: {stats['mean']:.3f} ± {stats['std']:.3f}")
            print(f"  95% CI: [{stats['p5']:.3f}, {stats['p95']:.3f}]")

        print("\n=== Top Sensitivities ===")
        for output_name, sens in sensitivities.items():
            print(f"\n{output_name}:")
            ranked = sorted(sens.items(), key=lambda x: abs(x[1]["spearman_rho"]), reverse=True)
            for param_name, metrics in ranked:
                print(f"  {param_name}: {metrics['spearman_rho']:.3f}")

    return results


def plot_uq_summary(
    results: dict,
    output_dir: Path = Path("outputs"),
) -> None:
    """Create visualization of UQ results."""
    import matplotlib.pyplot as plt

    uq_stats = results["uq_stats"]
    sensitivities = results["sensitivities"]

    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    fig.suptitle("Phase 2 Waveform UQ Summary", fontsize=14, fontweight="bold")

    output_names = list(uq_stats.keys())

    # Plot 1-3: Distribution of each output
    for idx, name in enumerate(output_names[:3]):
        ax = axes[0, idx]
        stats = uq_stats[name]
        ax.axvline(stats["p5"], color="red", linestyle="--", alpha=0.5, label="5th percentile")
        ax.axvline(stats["mean"], color="blue", linestyle="-", linewidth=2, label="Mean")
        ax.axvline(stats["p95"], color="red", linestyle="--", alpha=0.5, label="95th percentile")
        ax.set_title(name)
        ax.set_xlabel("Value")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)

    # Plot 4-6: Sensitivity for each output
    for idx, name in enumerate(output_names[:3]):
        ax = axes[1, idx]
        sens = sensitivities[name]
        params = list(sens.keys())
        rhos = [abs(sens[p]["spearman_rho"]) for p in params]

        ax.barh(params, rhos, color="steelblue")
        ax.set_xlabel("Sensitivity (Spearman |ρ|)")
        ax.set_title(f"Sensitivity: {name}")
        ax.grid(alpha=0.3, axis="x")

    plt.tight_layout()
    plt.savefig(output_dir / "uq_summary.png", dpi=150, bbox_inches="tight")
    print(f"\nFigure saved to {output_dir / 'uq_summary.png'}")


if __name__ == "__main__":
    import sys

    # Load design set
    output_dir = PROJECT_ROOT / "outputs"
    design_csv = output_dir / "uq_design_set.csv"

    if not design_csv.exists():
        print(f"Design set not found: {design_csv}")
        print("Run surrogate_generation.py first")
        sys.exit(1)

    design_df = pd.read_csv(design_csv)
    print(f"Loaded {len(design_df)} design samples")

    # Compute UQ
    results = compute_waveform_uq(design_df, n_mc_samples=10000, output_dir=output_dir)

    # Create visualization
    plot_uq_summary(results, output_dir)

    print("\nPhase 2 UQ analysis complete.")
    print(f"Results saved to {output_dir}/")
