from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import matplotlib.pyplot as plt
import numpy as np
from scipy.io import loadmat, whosmat

from windkessel_solver import SimulationConfig, WindkesselParams, simulate

# Unit conversions to solver units:
# pressure [Pa -> mmHg], flow [m^3/s -> mL/s], resistance [Pa*s/m^3 -> mmHg*s/mL],
# compliance [m^3/Pa -> mL/mmHg].
PA_TO_MMHG = 1.0 / 133.322
M3S_TO_MLS = 1.0e6
PA_S_M3_TO_MMHG_S_ML = 7.500616827e-9
M3_PA_TO_ML_MMHG = 1.0e6 * 133.322


@dataclass
class UnifiedCase:
    dataset: str
    case_index: int
    case_id: str
    source_units: str
    t: np.ndarray
    p_ref_mmhg: np.ndarray
    q_in_ref_mls: np.ndarray
    r_total_mmhg_s_ml: float
    z0_mmhg_s_ml: float
    c_total_ml_mmhg: float
    p_out_mmhg: float | None
    hr_bpm: float | None


@dataclass
class BenchmarkRecord:
    dataset: str
    case_index: int
    case_id: str
    n_samples: int
    dt: float
    rp: float
    rd: float
    c0: float
    rmse: float
    mae: float
    max_abs: float
    nrmse: float
    corrcoef: float
    systolic_error: float
    diastolic_error: float
    mean_pressure_error: float
    phase_lag_s: float
    amplitude_error: float
    pulse_pressure_error: float
    pass_validation: bool


@dataclass
class ValidationThresholds:
    rmse_max: float = 5.0
    systolic_error_abs_max: float = 8.0
    diastolic_error_abs_max: float = 5.0
    mean_pressure_error_abs_max: float = 3.0
    phase_lag_abs_max_s: float = 0.03
    amplitude_error_abs_max: float = 5.0


def _safe_float(value: object, default: float | None = None) -> float | None:
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _as_numpy_1d(value: object) -> np.ndarray:
    arr = np.asarray(value, dtype=float).squeeze()
    if arr.ndim == 0:
        return np.array([float(arr)], dtype=float)
    return arr.astype(float)


def _mat_load_ref(mat_path: Path) -> np.ndarray:
    # variable_names keeps load focused on REF only for large files.
    mat = loadmat(str(mat_path), squeeze_me=True, struct_as_record=False, variable_names=["REF"])
    ref = mat["REF"]
    if isinstance(ref, np.ndarray):
        return ref
    return np.array([ref], dtype=object)


def _looks_like_si_units(r_total: float | None, z0: float | None, c_total: float | None) -> bool:
    # Heuristic: SI WK parameters tend to be very large R and very small C.
    if r_total is None or z0 is None or c_total is None:
        return False
    return (r_total > 1e4) or (z0 > 1e4) or (c_total < 1e-4)


def _extract_wk3_cases(mat_path: Path) -> list[UnifiedCase]:
    ref = _mat_load_ref(mat_path)
    cases: list[UnifiedCase] = []

    for i, item in enumerate(ref.flat):
        try:
            t = _as_numpy_1d(getattr(item, "t_in"))
            p = _as_numpy_1d(getattr(item, "Pressure"))
            q = _as_numpy_1d(getattr(item, "Q_in"))
            if not (len(t) == len(p) == len(q)):
                continue
            if len(t) < 4:
                continue

            info = getattr(item, "INFO", None)
            case_id = str(getattr(info, "ID", f"Wk3_{i}"))

            r_total = _safe_float(getattr(item, "R_T", None), 0.0)
            z0 = _safe_float(getattr(item, "Z_0", None), 0.0)
            c_total = _safe_float(getattr(item, "C_T", None), 0.0)
            p_out = _safe_float(getattr(item, "P_out", None), None)
            hr = _safe_float(getattr(item, "HR", None), None)

            cases.append(
                UnifiedCase(
                    dataset="Wk3_reference_v2",
                    case_index=i,
                    case_id=case_id,
                    source_units="solver_like",
                    t=t,
                    p_ref_mmhg=p,
                    q_in_ref_mls=q,
                    r_total_mmhg_s_ml=float(r_total),
                    z0_mmhg_s_ml=float(z0),
                    c_total_ml_mmhg=float(c_total),
                    p_out_mmhg=p_out,
                    hr_bpm=hr,
                )
            )
        except Exception:
            continue

    return cases


def _extract_pwdb_cases(mat_path: Path) -> list[UnifiedCase]:
    ref = _mat_load_ref(mat_path)
    cases: list[UnifiedCase] = []

    for i, item in enumerate(ref.flat):
        try:
            asc = getattr(item, "Asc_Ao", None)
            one_cycle = getattr(asc, "ONE_CYCLE", None)
            if one_cycle is None:
                continue

            t = _as_numpy_1d(getattr(one_cycle, "t"))
            p = _as_numpy_1d(getattr(one_cycle, "P"))
            q = _as_numpy_1d(getattr(one_cycle, "Q"))
            if not (len(t) == len(p) == len(q)):
                continue
            if len(t) < 4:
                continue

            info = getattr(item, "INFO", None)
            case_id = str(getattr(info, "ID", f"pwdb_{i}"))

            r_total_raw = _safe_float(getattr(item, "R_T", None), None)
            z0_raw = _safe_float(getattr(item, "Z_0", None), None)
            c_total_raw = _safe_float(getattr(item, "C_T", None), None)
            p_out_raw = _safe_float(getattr(item, "P_out", None), None)
            heamo = getattr(item, "HAEMO", None)
            hr_raw = _safe_float(getattr(heamo, "HR", None), None)

            is_si = _looks_like_si_units(r_total_raw, z0_raw, c_total_raw)

            if is_si:
                p_mmhg = p * PA_TO_MMHG
                q_mls = q * M3S_TO_MLS
                r_total = (r_total_raw or 0.0) * PA_S_M3_TO_MMHG_S_ML
                z0 = (z0_raw or 0.0) * PA_S_M3_TO_MMHG_S_ML
                c_total = (c_total_raw or 0.0) * M3_PA_TO_ML_MMHG
                p_out = None if p_out_raw is None else p_out_raw * PA_TO_MMHG
                source_units = "si"
            else:
                p_mmhg = p
                q_mls = q
                r_total = float(r_total_raw or 0.0)
                z0 = float(z0_raw or 0.0)
                c_total = float(c_total_raw or 0.0)
                p_out = p_out_raw
                source_units = "solver_like"

            cases.append(
                UnifiedCase(
                    dataset="pwdb_4374_reference_v2",
                    case_index=i,
                    case_id=case_id,
                    source_units=source_units,
                    t=t,
                    p_ref_mmhg=p_mmhg,
                    q_in_ref_mls=q_mls,
                    r_total_mmhg_s_ml=float(r_total),
                    z0_mmhg_s_ml=float(z0),
                    c_total_ml_mmhg=float(c_total),
                    p_out_mmhg=p_out,
                    hr_bpm=hr_raw,
                )
            )
        except Exception:
            continue

    return cases


def load_all_cases(dataset_dir: Path) -> list[UnifiedCase]:
    wk3_path = dataset_dir / "Wk3_reference_v2.mat"
    pwdb_path = dataset_dir / "pwdb_4374_reference_v2.mat"

    if not wk3_path.exists() or not pwdb_path.exists():
        raise FileNotFoundError(
            "Expected both Wk3_reference_v2.mat and pwdb_4374_reference_v2.mat in dataset directory."
        )

    # Lightweight safety check before full load.
    wk3_info = whosmat(str(wk3_path))
    pwdb_info = whosmat(str(pwdb_path))
    if not any(name == "REF" for name, _, _ in wk3_info):
        raise ValueError("Wk3_reference_v2.mat does not contain REF variable.")
    if not any(name == "REF" for name, _, _ in pwdb_info):
        raise ValueError("pwdb_4374_reference_v2.mat does not contain REF variable.")

    cases = []
    cases.extend(_extract_wk3_cases(wk3_path))
    cases.extend(_extract_pwdb_cases(pwdb_path))

    return cases


def write_case_index_csv(cases: list[UnifiedCase], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(
            fp,
            fieldnames=[
                "dataset",
                "case_index",
                "case_id",
                "source_units",
                "n_samples",
                "t_start_s",
                "t_end_s",
                "dt_mean_s",
                "hr_bpm",
                "r_total_mmhg_s_ml",
                "z0_mmhg_s_ml",
                "c_total_ml_mmhg",
                "p_out_mmhg",
                "p_mean_mmhg",
                "p_min_mmhg",
                "p_max_mmhg",
                "q_mean_mls",
                "q_min_mls",
                "q_max_mls",
            ],
        )
        writer.writeheader()

        for c in cases:
            dt_mean = float(np.mean(np.diff(c.t))) if len(c.t) > 1 else np.nan
            writer.writerow(
                {
                    "dataset": c.dataset,
                    "case_index": c.case_index,
                    "case_id": c.case_id,
                    "source_units": c.source_units,
                    "n_samples": len(c.t),
                    "t_start_s": float(c.t[0]),
                    "t_end_s": float(c.t[-1]),
                    "dt_mean_s": dt_mean,
                    "hr_bpm": c.hr_bpm,
                    "r_total_mmhg_s_ml": c.r_total_mmhg_s_ml,
                    "z0_mmhg_s_ml": c.z0_mmhg_s_ml,
                    "c_total_ml_mmhg": c.c_total_ml_mmhg,
                    "p_out_mmhg": c.p_out_mmhg,
                    "p_mean_mmhg": float(np.mean(c.p_ref_mmhg)),
                    "p_min_mmhg": float(np.min(c.p_ref_mmhg)),
                    "p_max_mmhg": float(np.max(c.p_ref_mmhg)),
                    "q_mean_mls": float(np.mean(c.q_in_ref_mls)),
                    "q_min_mls": float(np.min(c.q_in_ref_mls)),
                    "q_max_mls": float(np.max(c.q_in_ref_mls)),
                }
            )


def choose_subset(cases: list[UnifiedCase], per_dataset: int, seed: int) -> list[UnifiedCase]:
    rng = np.random.default_rng(seed)

    by_dataset: dict[str, list[UnifiedCase]] = {}
    for c in cases:
        by_dataset.setdefault(c.dataset, []).append(c)

    subset: list[UnifiedCase] = []
    for name, group in by_dataset.items():
        n = min(per_dataset, len(group))
        if n <= 0:
            continue
        idx = rng.choice(len(group), size=n, replace=False)
        subset.extend([group[int(i)] for i in idx])

    return subset


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    err = y_pred - y_true
    rmse = float(np.sqrt(np.mean(err**2)))
    mae = float(np.mean(np.abs(err)))
    max_abs = float(np.max(np.abs(err)))
    denom = max(float(np.max(y_true) - np.min(y_true)), 1e-12)
    nrmse = rmse / denom

    if np.std(y_true) > 0 and np.std(y_pred) > 0:
        corr = float(np.corrcoef(y_true, y_pred)[0, 1])
    else:
        corr = float("nan")

    pulse_true = float(np.max(y_true) - np.min(y_true))
    pulse_pred = float(np.max(y_pred) - np.min(y_pred))
    systolic_true = float(np.max(y_true))
    systolic_pred = float(np.max(y_pred))
    diastolic_true = float(np.min(y_true))
    diastolic_pred = float(np.min(y_pred))
    amp_true = 0.5 * pulse_true
    amp_pred = 0.5 * pulse_pred

    return {
        "rmse": rmse,
        "mae": mae,
        "max_abs": max_abs,
        "nrmse": float(nrmse),
        "corrcoef": corr,
        "systolic_error": float(systolic_pred - systolic_true),
        "diastolic_error": float(diastolic_pred - diastolic_true),
        "mean_pressure_error": float(np.mean(y_pred) - np.mean(y_true)),
        "amplitude_error": float(amp_pred - amp_true),
        "pulse_pressure_error": float(pulse_pred - pulse_true),
    }


def _estimate_phase_lag_seconds(y_true: np.ndarray, y_pred: np.ndarray, dt: float) -> float:
    yt = y_true - np.mean(y_true)
    yp = y_pred - np.mean(y_pred)
    corr = np.correlate(yp, yt, mode="full")
    lag_idx = int(np.argmax(corr) - (len(yt) - 1))
    return float(lag_idx * dt)


def _passes_thresholds(metrics: dict[str, float], thresholds: ValidationThresholds) -> bool:
    checks = [
        metrics["rmse"] <= thresholds.rmse_max,
        abs(metrics["systolic_error"]) <= thresholds.systolic_error_abs_max,
        abs(metrics["diastolic_error"]) <= thresholds.diastolic_error_abs_max,
        abs(metrics["mean_pressure_error"]) <= thresholds.mean_pressure_error_abs_max,
        abs(metrics["phase_lag_s"]) <= thresholds.phase_lag_abs_max_s,
        abs(metrics["amplitude_error"]) <= thresholds.amplitude_error_abs_max,
    ]
    return bool(all(checks))


def _build_pa_fn(case: UnifiedCase, rp: float) -> Callable[[float], float]:
    t0 = float(case.t[0])
    t1 = float(case.t[-1])

    pa_series = case.p_ref_mmhg + rp * case.q_in_ref_mls

    def pa_fn(t: float) -> float:
        tc = min(max(float(t), t0), t1)
        return float(np.interp(tc, case.t, pa_series))

    return pa_fn


def benchmark_case(case: UnifiedCase, thresholds: ValidationThresholds) -> BenchmarkRecord | None:
    if len(case.t) < 4:
        return None

    dt = float(np.mean(np.diff(case.t)))
    if not np.isfinite(dt) or dt <= 0.0:
        return None

    rp = max(case.z0_mmhg_s_ml, 1e-6)
    rd = max(case.r_total_mmhg_s_ml - rp, 1e-6)
    c0 = max(case.c_total_ml_mmhg, 1e-6)

    hr = 60.0 if (case.hr_bpm is None or case.hr_bpm <= 0.0) else float(case.hr_bpm)
    omega = 2.0 * np.pi * (hr / 60.0)

    cfg = SimulationConfig(
        t0=float(case.t[0]),
        t1=float(case.t[-1]),
        dt=dt,
        p0=float(case.p_ref_mmhg[0]),
        min_compliance=1e-12,
    )
    params = WindkesselParams(rp=rp, rd=rd, c0=c0, alpha=0.0, omega=omega)

    pa_fn = _build_pa_fn(case, rp)
    out = simulate(params, cfg, p_a_fn=pa_fn)

    p_model = np.asarray(out["p"], dtype=float)
    p_ref_interp = np.interp(out["t"], case.t, case.p_ref_mmhg)

    m = _compute_metrics(p_ref_interp, p_model)
    m["phase_lag_s"] = _estimate_phase_lag_seconds(p_ref_interp, p_model, dt)
    pass_validation = _passes_thresholds(m, thresholds)

    return BenchmarkRecord(
        dataset=case.dataset,
        case_index=case.case_index,
        case_id=case.case_id,
        n_samples=len(out["t"]),
        dt=dt,
        rp=rp,
        rd=rd,
        c0=c0,
        rmse=m["rmse"],
        mae=m["mae"],
        max_abs=m["max_abs"],
        nrmse=m["nrmse"],
        corrcoef=m["corrcoef"],
        systolic_error=m["systolic_error"],
        diastolic_error=m["diastolic_error"],
        mean_pressure_error=m["mean_pressure_error"],
        phase_lag_s=m["phase_lag_s"],
        amplitude_error=m["amplitude_error"],
        pulse_pressure_error=m["pulse_pressure_error"],
        pass_validation=pass_validation,
    )


def write_benchmark_csv(records: list[BenchmarkRecord], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(
            fp,
            fieldnames=[
                "dataset",
                "case_index",
                "case_id",
                "n_samples",
                "dt",
                "rp",
                "rd",
                "c0",
                "rmse",
                "mae",
                "max_abs",
                "nrmse",
                "corrcoef",
                "systolic_error",
                "diastolic_error",
                "mean_pressure_error",
                "phase_lag_s",
                "amplitude_error",
                "pulse_pressure_error",
                "pass_validation",
            ],
        )
        writer.writeheader()
        for r in records:
            writer.writerow(r.__dict__)


def summarize_records(records: list[BenchmarkRecord], thresholds: ValidationThresholds) -> dict:
    summary: dict[str, dict[str, float | int]] = {}
    if not records:
        return {
            "n_records": 0,
            "thresholds": thresholds.__dict__,
            "by_dataset": summary,
        }

    by_dataset: dict[str, list[BenchmarkRecord]] = {}
    for r in records:
        by_dataset.setdefault(r.dataset, []).append(r)

    for ds, rows in by_dataset.items():
        arr = {
            "rmse": np.array([x.rmse for x in rows], dtype=float),
            "mae": np.array([x.mae for x in rows], dtype=float),
            "max_abs": np.array([x.max_abs for x in rows], dtype=float),
            "nrmse": np.array([x.nrmse for x in rows], dtype=float),
            "corrcoef": np.array([x.corrcoef for x in rows], dtype=float),
            "systolic_error": np.array([x.systolic_error for x in rows], dtype=float),
            "diastolic_error": np.array([x.diastolic_error for x in rows], dtype=float),
            "mean_pressure_error": np.array([x.mean_pressure_error for x in rows], dtype=float),
            "phase_lag_s": np.array([x.phase_lag_s for x in rows], dtype=float),
            "amplitude_error": np.array([x.amplitude_error for x in rows], dtype=float),
        }
        pass_flags = np.array([bool(x.pass_validation) for x in rows], dtype=bool)
        summary[ds] = {
            "n": len(rows),
            "rmse_median": float(np.nanmedian(arr["rmse"])),
            "rmse_p95": float(np.nanpercentile(arr["rmse"], 95)),
            "nrmse_median": float(np.nanmedian(arr["nrmse"])),
            "nrmse_p95": float(np.nanpercentile(arr["nrmse"], 95)),
            "corrcoef_median": float(np.nanmedian(arr["corrcoef"])),
            "corrcoef_p05": float(np.nanpercentile(arr["corrcoef"], 5)),
            "abs_systolic_error_median": float(np.nanmedian(np.abs(arr["systolic_error"]))),
            "abs_diastolic_error_median": float(np.nanmedian(np.abs(arr["diastolic_error"]))),
            "abs_mean_pressure_error_median": float(np.nanmedian(np.abs(arr["mean_pressure_error"]))),
            "abs_phase_lag_median_s": float(np.nanmedian(np.abs(arr["phase_lag_s"]))),
            "abs_amplitude_error_median": float(np.nanmedian(np.abs(arr["amplitude_error"]))),
            "n_pass": int(np.sum(pass_flags)),
            "pass_rate": float(np.mean(pass_flags)),
        }

    return {
        "n_records": len(records),
        "thresholds": thresholds.__dict__,
        "by_dataset": summary,
    }


def _plot_baseline_metrics_bar(records: list[BenchmarkRecord], out_path: Path) -> None:
    if not records:
        return

    by_dataset: dict[str, list[BenchmarkRecord]] = {}
    for r in records:
        by_dataset.setdefault(r.dataset, []).append(r)

    datasets = list(sorted(by_dataset.keys()))
    metrics = [
        ("RMSE", lambda xs: float(np.nanmedian([x.rmse for x in xs]))),
        ("|Sys err|", lambda xs: float(np.nanmedian(np.abs([x.systolic_error for x in xs])))),
        ("|Dia err|", lambda xs: float(np.nanmedian(np.abs([x.diastolic_error for x in xs])))),
        ("|Mean err|", lambda xs: float(np.nanmedian(np.abs([x.mean_pressure_error for x in xs])))),
        ("|Phase lag| s", lambda xs: float(np.nanmedian(np.abs([x.phase_lag_s for x in xs])))),
        ("|Ampl err|", lambda xs: float(np.nanmedian(np.abs([x.amplitude_error for x in xs])))),
    ]

    x = np.arange(len(metrics), dtype=float)
    width = 0.8 / max(len(datasets), 1)

    fig, ax = plt.subplots(figsize=(11, 5.2))
    for i, ds in enumerate(datasets):
        vals = [fn(by_dataset[ds]) for _, fn in metrics]
        ax.bar(x + (i - (len(datasets) - 1) / 2.0) * width, vals, width=width, label=ds)

    ax.set_xticks(x)
    ax.set_xticklabels([name for name, _ in metrics], rotation=15)
    ax.set_title("Baseline Validation Metrics (Median by Dataset)")
    ax.set_ylabel("Metric value")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Windkessel solver against MAT synthetic datasets.")
    parser.add_argument(
        "--dataset-dir",
        type=str,
        default="dataset_simulatedpressurenbloodflows",
        help="Directory containing Wk3_reference_v2.mat and pwdb_4374_reference_v2.mat",
    )
    parser.add_argument(
        "--subset-per-dataset",
        type=int,
        default=50,
        help="How many cases to benchmark per dataset.",
    )
    parser.add_argument("--seed", type=int, default=7, help="Random seed for subset selection.")
    parser.add_argument("--out-dir", type=str, default="outputs", help="Output directory.")
    parser.add_argument("--rmse-max", type=float, default=5.0, help="Acceptance threshold for RMSE [mmHg].")
    parser.add_argument(
        "--systolic-error-max",
        type=float,
        default=8.0,
        help="Acceptance threshold for absolute systolic pressure error [mmHg].",
    )
    parser.add_argument(
        "--diastolic-error-max",
        type=float,
        default=5.0,
        help="Acceptance threshold for absolute diastolic pressure error [mmHg].",
    )
    parser.add_argument(
        "--mean-pressure-error-max",
        type=float,
        default=3.0,
        help="Acceptance threshold for absolute mean pressure error [mmHg].",
    )
    parser.add_argument(
        "--phase-lag-max",
        type=float,
        default=0.03,
        help="Acceptance threshold for absolute phase lag [s].",
    )
    parser.add_argument(
        "--amplitude-error-max",
        type=float,
        default=5.0,
        help="Acceptance threshold for absolute amplitude error [mmHg].",
    )
    args = parser.parse_args()

    dataset_dir = Path(args.dataset_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    thresholds = ValidationThresholds(
        rmse_max=float(args.rmse_max),
        systolic_error_abs_max=float(args.systolic_error_max),
        diastolic_error_abs_max=float(args.diastolic_error_max),
        mean_pressure_error_abs_max=float(args.mean_pressure_error_max),
        phase_lag_abs_max_s=float(args.phase_lag_max),
        amplitude_error_abs_max=float(args.amplitude_error_max),
    )

    print("Loading MAT datasets...")
    cases = load_all_cases(dataset_dir)
    print(f"Loaded {len(cases)} cases total.")

    index_csv = out_dir / "mat_case_index.csv"
    write_case_index_csv(cases, index_csv)
    print(f"Saved tidy index: {index_csv}")

    subset = choose_subset(cases, per_dataset=max(args.subset_per_dataset, 0), seed=args.seed)
    print(f"Selected {len(subset)} cases for benchmarking.")

    records: list[BenchmarkRecord] = []
    for c in subset:
        rec = benchmark_case(c, thresholds)
        if rec is not None:
            records.append(rec)

    bench_csv = out_dir / "mat_benchmark_metrics.csv"
    write_benchmark_csv(records, bench_csv)
    print(f"Saved benchmark metrics: {bench_csv}")

    summary = summarize_records(records, thresholds)
    summary_path = out_dir / "mat_benchmark_summary.json"
    with summary_path.open("w", encoding="utf-8") as fp:
        json.dump(summary, fp, indent=2)
    print(f"Saved benchmark summary: {summary_path}")

    fig_path = out_dir / "baseline_metrics_bar.png"
    _plot_baseline_metrics_bar(records, fig_path)
    print(f"Saved figure: {fig_path}")

    print("Summary:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
