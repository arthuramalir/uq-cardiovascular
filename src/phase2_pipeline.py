"""
Phase 2 Complete Pipeline: Surrogate Generation + UQ Analysis

Full workflow:
1. Generate Sobol design set (750-1000 samples)
2. Run deterministic solver on all samples
3. Train PCE surrogate
4. Compute waveform UQ (mean, percentiles, sensitivity)
5. Create visualizations

Usage:
    python src/phase2_pipeline.py --n-samples 750 --method sobol --seed 42
"""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from surrogate_generation import run_design_set
from uq_analysis import compute_waveform_uq, plot_uq_summary


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run_phase2_pipeline(
    n_samples: int = 750,
    method: str = "sobol",
    seed: int = 42,
    output_dir: Path = Path("outputs"),
    skip_design: bool = False,
    verbose: bool = True,
) -> dict:
    """
    Execute full Phase 2 pipeline.

    Args:
        n_samples: Number of design samples
        method: "sobol" or "lhs"
        seed: Random seed
        output_dir: Output directory
        skip_design: Skip design set generation (use existing)
        verbose: Print progress

    Returns:
        dict with pipeline results and paths
    """
    output_dir = Path(output_dir)
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    pipeline_summary = {
        "phase": "Phase 2: Surrogate Generation + UQ",
        "timestamp": pd.Timestamp.now().isoformat(),
        "config": {
            "n_samples": n_samples,
            "method": method,
            "seed": seed,
        },
        "results": {},
    }

    # Step 1: Generate design set
    if verbose:
        print("=" * 70)
        print("PHASE 2 PIPELINE")
        print("=" * 70)
        print(f"\n[Step 1] Generating {n_samples} {method.upper()} design samples...")

    design_csv = output_dir / "uq_design_set.csv"

    if skip_design and design_csv.exists():
        if verbose:
            print(f"  Using existing design set: {design_csv}")
        design_df = pd.read_csv(design_csv)
    else:
        design_df = run_design_set(
            n_samples=n_samples,
            method=method,
            seed=seed,
            output_dir=output_dir,
            verbose=verbose,
        )

    pipeline_summary["results"]["design_set"] = {
        "n_samples": len(design_df),
        "n_outputs": design_df.shape[1],
        "csv": str(design_csv),
    }

    # Step 2: Compute UQ statistics
    if verbose:
        print(f"\n[Step 2] Computing waveform UQ and training PCE surrogate...")

    results_uq = compute_waveform_uq(
        design_df,
        n_mc_samples=10000,
        output_dir=output_dir,
        verbose=verbose,
    )

    pipeline_summary["results"]["uq_stats"] = results_uq["uq_stats"]
    pipeline_summary["results"]["sensitivities"] = results_uq["sensitivities"]

    # Step 3: Create visualizations
    if verbose:
        print(f"\n[Step 3] Creating visualizations...")

    plot_uq_summary(results_uq, output_dir)

    # Step 4: Save pipeline summary
    summary_file = output_dir / "phase2_pipeline_summary.json"
    with open(summary_file, "w") as f:
        json.dump(pipeline_summary, f, indent=2)

    if verbose:
        print(f"\n" + "=" * 70)
        print("PHASE 2 PIPELINE COMPLETE")
        print("=" * 70)
        print(f"\nSummary saved to: {summary_file}")
        print(f"Output directory: {output_dir}/")
        print("\nKey outputs:")
        print(f"  - Design set: {output_dir}/uq_design_set.csv")
        print(f"  - UQ results: {output_dir}/uq_surrogate_results.json")
        print(f"  - MC predictions: {output_dir}/uq_mc_predictions.csv")
        print(f"  - Visualization: {output_dir}/uq_summary.png")

    return pipeline_summary


def main():
    parser = argparse.ArgumentParser(
        description="Phase 2 Surrogate Generation and UQ Pipeline",
    )
    parser.add_argument(
        "--n-samples",
        type=int,
        default=750,
        help="Number of design samples (default: 750)",
    )
    parser.add_argument(
        "--method",
        choices=["sobol", "lhs"],
        default="sobol",
        help="Sampling method (default: sobol)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed (default: 42)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("outputs"),
        help="Output directory (default: outputs)",
    )
    parser.add_argument(
        "--skip-design",
        action="store_true",
        help="Skip design set generation if it exists",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress verbose output",
    )

    args = parser.parse_args()

    try:
        summary = run_phase2_pipeline(
            n_samples=args.n_samples,
            method=args.method,
            seed=args.seed,
            output_dir=args.output_dir,
            skip_design=args.skip_design,
            verbose=not args.quiet,
        )
        return 0

    except Exception as e:
        print(f"\nERROR: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
