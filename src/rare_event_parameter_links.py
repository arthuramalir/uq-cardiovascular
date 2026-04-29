from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler


def _safe_corr(a: pd.Series, b: pd.Series) -> float:
    if a.nunique() <= 1 or b.nunique() <= 1:
        return float("nan")
    return float(a.corr(b, method="spearman"))


def _load_global_qmean_sensitivity(uq_results: dict) -> dict[str, float]:
    # In this repository, output_0 corresponds to Q_mean.
    sens = uq_results.get("sensitivities", {}).get("output_0", {})
    out: dict[str, float] = {}
    for k, v in sens.items():
        out[k] = float(v.get("spearman_rho", np.nan))
    return out


def _plot_distributions(prior: pd.DataFrame, failure: pd.DataFrame, params: list[str], out_path: Path) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(14, 8))
    axes = axes.ravel()

    for i, p in enumerate(params):
        ax = axes[i]
        ax.hist(prior[p], bins=40, alpha=0.5, density=True, label="Prior/UQ")
        ax.hist(failure[p], bins=40, alpha=0.5, density=True, label="Failure")
        ax.set_title(p)
        ax.set_xlabel(p)
        ax.set_ylabel("Density")
        ax.grid(alpha=0.2)

    axes[-1].axis("off")
    handles, labels = axes[0].get_legend_handles_labels()
    axes[-1].legend(handles, labels, loc="center")

    fig.suptitle("Prior vs Failure Parameter Distributions", fontsize=14)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def _plot_rank_shift(rank_df: pd.DataFrame, out_path: Path) -> None:
    df = rank_df.sort_values("rank_shift", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    colors = ["tab:green" if x > 0 else "tab:red" for x in df["rank_shift"]]
    ax.bar(df["parameter"], df["rank_shift"], color=colors)
    ax.axhline(0.0, color="black", linewidth=1)
    ax.set_ylabel("Rank Shift (global_rank - failure_rank)")
    ax.set_title("Sensitivity Rank Shift Toward Failure Region")
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def _plot_partial_dependence(pd_df: pd.DataFrame, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    vars_to_plot = ["radius_mm", "p_mean", "r0"]
    for ax, v in zip(axes, vars_to_plot):
        sdf = pd_df[pd_df["variable"] == v].sort_values("value")
        ax.plot(sdf["value"], sdf["failure_probability"], linewidth=2)
        ax.set_xlabel(v)
        ax.set_ylabel("Predicted failure probability")
        ax.set_title(f"Partial dependence: {v}")
        ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def run_analysis(
    root: Path,
    q_threshold: float = 150.0,
    out_subdir: str = "rare_event_parameter_links",
) -> dict:
    outputs_dir = root / "outputs"
    out_dir = outputs_dir / out_subdir
    out_dir.mkdir(parents=True, exist_ok=True)

    uq_design_path = outputs_dir / "uq_design_set.csv"
    rare_samples_path = outputs_dir / "rare_event_coronary_flow" / "rare_event_samples.csv"
    uq_results_path = outputs_dir / "uq_surrogate_results.json"
    rare_summary_path = outputs_dir / "rare_event_coronary_flow" / "rare_event_summary.json"

    prior_df = pd.read_csv(uq_design_path)
    rare_df = pd.read_csv(rare_samples_path)

    params = ["radius_mm", "r0", "compliance", "hr", "p_mean"]
    target = "q_mean_ml_min"

    for c in params + [target]:
        if c not in prior_df.columns:
            raise ValueError(f"Missing required column in prior/UQ dataset: {c}")
    for c in params + [target]:
        if c not in rare_df.columns:
            raise ValueError(f"Missing required column in rare-event dataset: {c}")

    failure_df = rare_df[rare_df[target] < q_threshold].copy()

    # 1) Prior vs failure distribution shifts.
    rows = []
    for p in params:
        prior_mean = float(prior_df[p].mean())
        fail_mean = float(failure_df[p].mean())
        prior_med = float(prior_df[p].median())
        fail_med = float(failure_df[p].median())
        prior_std = float(prior_df[p].std(ddof=1))
        d_mean = fail_mean - prior_mean
        d_med = fail_med - prior_med
        z_shift = d_mean / prior_std if prior_std > 0 else np.nan
        ks = ks_2samp(prior_df[p], failure_df[p])
        rows.append(
            {
                "parameter": p,
                "prior_mean": prior_mean,
                "failure_mean": fail_mean,
                "delta_mean": d_mean,
                "prior_median": prior_med,
                "failure_median": fail_med,
                "delta_median": d_med,
                "std_shift_vs_prior": z_shift,
                "ks_statistic": float(ks.statistic),
                "ks_pvalue": float(ks.pvalue),
            }
        )

    shift_df = pd.DataFrame(rows).sort_values("std_shift_vs_prior", key=lambda x: x.abs(), ascending=False)
    shift_df.to_csv(out_dir / "parameter_distribution_shift.csv", index=False)

    # 2) Global vs failure-conditional sensitivity ranks.
    uq_results = json.loads(uq_results_path.read_text(encoding="utf-8"))
    rare_summary = json.loads(rare_summary_path.read_text(encoding="utf-8"))

    global_sens = _load_global_qmean_sensitivity(uq_results)
    fail_sens = {
        k: float(v.get("spearman_rho", np.nan))
        for k, v in rare_summary.get("sensitivity", {}).items()
        if k in params
    }

    sens_rows = []
    for p in params:
        g = float(global_sens.get(p, np.nan))
        f = float(fail_sens.get(p, np.nan))
        sens_rows.append(
            {
                "parameter": p,
                "global_spearman_rho": g,
                "global_abs_rho": abs(g),
                "failure_spearman_rho": f,
                "failure_abs_rho": abs(f),
                "delta_abs_rho": abs(f) - abs(g),
            }
        )

    sens_df = pd.DataFrame(sens_rows)
    sens_df["global_rank"] = sens_df["global_abs_rho"].rank(ascending=False, method="dense")
    sens_df["failure_rank"] = sens_df["failure_abs_rho"].rank(ascending=False, method="dense")
    sens_df["rank_shift"] = sens_df["global_rank"] - sens_df["failure_rank"]
    sens_df = sens_df.sort_values("failure_rank")
    sens_df.to_csv(out_dir / "sensitivity_rank_comparison.csv", index=False)

    # 3) Logistic failure classifier on surrogate samples.
    clf_df = prior_df.copy()
    clf_df["failure"] = (clf_df[target] < q_threshold).astype(int)

    # If the prior/UQ design has no failures at the strict threshold,
    # augment with rare-event samples so the failure classifier is identifiable.
    used_classifier_dataset = "uq_design_only"
    if clf_df["failure"].nunique() < 2:
        used_classifier_dataset = "uq_design_plus_rare_event_samples"
        clf_df = pd.concat([prior_df, rare_df], ignore_index=True)
        clf_df["failure"] = (clf_df[target] < q_threshold).astype(int)
    clf_df["radius_x_p_mean"] = clf_df["radius_mm"] * clf_df["p_mean"]
    clf_df["radius_x_r0"] = clf_df["radius_mm"] * clf_df["r0"]

    feature_cols = params + ["radius_x_p_mean", "radius_x_r0"]
    X = clf_df[feature_cols].to_numpy(dtype=float)
    y = clf_df["failure"].to_numpy(dtype=int)

    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)

    model = LogisticRegression(max_iter=10000, class_weight="balanced")
    model.fit(Xs, y)
    prob = model.predict_proba(Xs)[:, 1]
    auc = float(roc_auc_score(y, prob))

    coef = model.coef_.ravel()
    or_df = pd.DataFrame(
        {
            "feature": feature_cols,
            "coef_log_odds_per_1std": coef,
            "odds_ratio_per_1std": np.exp(coef),
            "abs_coef": np.abs(coef),
        }
    ).sort_values("abs_coef", ascending=False)
    or_df.to_csv(out_dir / "logistic_odds_ratios.csv", index=False)

    # Base model vs interaction model for added-effect reporting.
    X_base = clf_df[params].to_numpy(dtype=float)
    Xb = StandardScaler().fit_transform(X_base)
    base_model = LogisticRegression(max_iter=10000, class_weight="balanced")
    base_model.fit(Xb, y)
    base_prob = base_model.predict_proba(Xb)[:, 1]
    base_auc = float(roc_auc_score(y, base_prob))

    # 4) Partial dependence profiles for key variables.
    base_point = clf_df[feature_cols].median().to_dict()
    pd_rows = []
    for v in ["radius_mm", "p_mean", "r0"]:
        grid = np.quantile(clf_df[v], np.linspace(0.02, 0.98, 40))
        for x in grid:
            obs = dict(base_point)
            obs[v] = float(x)
            obs["radius_x_p_mean"] = obs["radius_mm"] * obs["p_mean"]
            obs["radius_x_r0"] = obs["radius_mm"] * obs["r0"]
            xvec = np.array([[obs[c] for c in feature_cols]], dtype=float)
            xvec = scaler.transform(xvec)
            p_fail = float(model.predict_proba(xvec)[0, 1])
            pd_rows.append({"variable": v, "value": float(x), "failure_probability": p_fail})

    pd_df = pd.DataFrame(pd_rows)
    pd_df.to_csv(out_dir / "partial_dependence_profiles.csv", index=False)

    # 5) Risk phenotype region (top decile model risk).
    risk_cut = float(np.quantile(prob, 0.90))
    high_risk = clf_df[prob >= risk_cut]
    overall_fail_rate = float(clf_df["failure"].mean())
    high_fail_rate = float(high_risk["failure"].mean()) if len(high_risk) > 0 else np.nan

    phenotype = {
        "definition": "Top decile of logistic-model predicted failure probability",
        "q_mean_failure_threshold": float(q_threshold),
        "probability_cutoff": risk_cut,
        "n_total": int(len(clf_df)),
        "n_high_risk": int(len(high_risk)),
        "overall_failure_rate": overall_fail_rate,
        "high_risk_failure_rate": high_fail_rate,
        "risk_lift": float(high_fail_rate / overall_fail_rate) if overall_fail_rate > 0 else np.nan,
        "parameter_ranges": {
            p: {
                "q05": float(high_risk[p].quantile(0.05)),
                "q25": float(high_risk[p].quantile(0.25)),
                "q50": float(high_risk[p].quantile(0.50)),
                "q75": float(high_risk[p].quantile(0.75)),
                "q95": float(high_risk[p].quantile(0.95)),
            }
            for p in ["radius_mm", "p_mean", "r0"]
        },
    }
    (out_dir / "risk_phenotype_region.json").write_text(json.dumps(phenotype, indent=2), encoding="utf-8")

    # Figures.
    _plot_distributions(prior_df, failure_df, params, out_dir / "prior_vs_failure_distributions.png")
    _plot_rank_shift(sens_df, out_dir / "sensitivity_rank_shift.png")
    _plot_partial_dependence(pd_df, out_dir / "partial_dependence_profiles.png")

    # Short manuscript subsection draft.
    subsection = f"""## Conditional Mechanism Analysis: Linking Rare Events to Initial Parameters

We defined two populations to isolate tail mechanisms: (i) the prior/UQ population (all design samples), and (ii) the failure population from the final subset level with {target} < {q_threshold:.1f}.

Distribution-shift analysis (prior vs failure) was quantified using mean/median shifts, standardized mean shift, and two-sample KS statistics (see `parameter_distribution_shift.csv`). This identifies parameters enriched in failure states.

To compare global and tail behavior, we contrasted global Q_mean sensitivity from UQ with failure-conditional sensitivity from subset simulation (see `sensitivity_rank_comparison.csv`). Rank-shift highlights variables whose importance increases inside the failure region.

We then fit an interpretable logistic classifier for I(Q_mean < {q_threshold:.1f}) using surrogate samples, including interaction terms radius_mm x p_mean and radius_mm x r0. Odds ratios are reported in `logistic_odds_ratios.csv`. Model discrimination was AUC={auc:.3f} (base model AUC={base_auc:.3f}, interaction gain={auc-base_auc:.3f}).

Partial dependence profiles for radius_mm, p_mean, and r0 (`partial_dependence_profiles.csv`) provide a direct param-to-failure map.

Finally, we defined a practical risk phenotype as the top decile of predicted failure risk (`risk_phenotype_region.json`). In this region, observed failure rate was {high_fail_rate:.3f} versus overall {overall_fail_rate:.3f} (risk lift={phenotype['risk_lift']:.2f}). This converts statistical findings into a clinically interpretable high-risk input regime.
"""
    (out_dir / "report_subsection_draft.md").write_text(subsection, encoding="utf-8")

    summary = {
        "n_prior": int(len(prior_df)),
        "n_failure": int(len(failure_df)),
        "q_mean_failure_threshold": float(q_threshold),
        "classifier_dataset": used_classifier_dataset,
        "n_classifier_samples": int(len(clf_df)),
        "classifier_failure_fraction": float(clf_df["failure"].mean()),
        "logistic_auc": auc,
        "base_logistic_auc": base_auc,
        "auc_gain_from_interactions": float(auc - base_auc),
        "top_rank_global_qmean": sens_df.sort_values("global_rank").iloc[0]["parameter"],
        "top_rank_failure": sens_df.sort_values("failure_rank").iloc[0]["parameter"],
        "outputs": {
            "parameter_distribution_shift_csv": str((out_dir / "parameter_distribution_shift.csv").relative_to(root)),
            "sensitivity_rank_comparison_csv": str((out_dir / "sensitivity_rank_comparison.csv").relative_to(root)),
            "logistic_odds_ratios_csv": str((out_dir / "logistic_odds_ratios.csv").relative_to(root)),
            "partial_dependence_profiles_csv": str((out_dir / "partial_dependence_profiles.csv").relative_to(root)),
            "risk_phenotype_json": str((out_dir / "risk_phenotype_region.json").relative_to(root)),
            "report_subsection_md": str((out_dir / "report_subsection_draft.md").relative_to(root)),
        },
    }
    (out_dir / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return summary


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Link rare events to initial parameters")
    p.add_argument("--root", default=".", help="Project root")
    p.add_argument("--q-threshold", type=float, default=150.0, help="Failure threshold for q_mean_ml_min")
    p.add_argument("--out-subdir", default="rare_event_parameter_links", help="Output subdirectory inside outputs/")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    summary = run_analysis(Path(args.root).resolve(), q_threshold=args.q_threshold, out_subdir=args.out_subdir)
    print("Rare-event parameter link analysis complete.")
    print(json.dumps(summary, indent=2))
