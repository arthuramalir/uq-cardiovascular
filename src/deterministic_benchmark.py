from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from windkessel_solver import (
    INITIAL_C_DEFAULT,
    INITIAL_RD_DEFAULT,
    INITIAL_RP_DEFAULT,
    SimulationConfig,
    WindkesselParams,
    simulate,
)


@dataclass
class CycleConvergenceResult:
    period: float
    n_cycles: int
    abs_tolerance: float
    rel_tolerance: float
    linf_by_cycle: list[float]
    rel_l2_by_cycle: list[float]
    converged: bool


@dataclass
class DtRefinementResult:
    dt_levels: list[float]
    linf_error_dt_vs_dt2: float
    linf_error_dt2_vs_dt4: float
    estimated_order_linf: float


def _plot_last_three_cycles(out: dict, period: float, out_path: Path) -> None:
    t = np.asarray(out["t"], dtype=float)
    p = np.asarray(out["p"], dtype=float)

    t_end = float(t[-1])
    t_start = t_end - 3.0 * period
    mask = t >= t_start

    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(t[mask], p[mask], color="tab:blue", linewidth=1.6, label="Pressure P(t)")

    for k in range(1, 3):
        x = t_end - k * period
        ax.axvline(x, color="gray", linestyle="--", alpha=0.5, linewidth=1.0)

    ax.set_title("Deterministic Waveform: Last 3 Cycles")
    ax.set_xlabel("Time")
    ax.set_ylabel("Pressure")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_dt_refinement(dt_result: DtRefinementResult, out_path: Path) -> None:
    dt_plot = np.array(dt_result.dt_levels[:2], dtype=float)
    err_plot = np.array(
        [dt_result.linf_error_dt_vs_dt2, dt_result.linf_error_dt2_vs_dt4],
        dtype=float,
    )

    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.loglog(dt_plot, err_plot, marker="o", color="tab:red", linewidth=1.6)

    if np.all(err_plot > 0):
        c = err_plot[0] / (dt_plot[0] ** dt_result.estimated_order_linf)
        dt_fit = np.linspace(np.min(dt_plot), np.max(dt_plot), 100)
        err_fit = c * (dt_fit ** dt_result.estimated_order_linf)
        ax.loglog(
            dt_fit,
            err_fit,
            linestyle="--",
            color="black",
            alpha=0.7,
            label=f"slope p={dt_result.estimated_order_linf:.2f}",
        )

    ax.set_title("Time-Step Refinement: Error vs dt")
    ax.set_xlabel("dt")
    ax.set_ylabel("L_inf error")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def load_experiment_config(config_path: Path) -> dict:
    with config_path.open("r", encoding="utf-8") as fp:
        return json.load(fp)


def build_params_from_config(exp_cfg: dict) -> WindkesselParams:
    model_cfg = exp_cfg["model"]
    return WindkesselParams(
        rp=float(model_cfg.get("rp", INITIAL_RP_DEFAULT)),
        rd=float(model_cfg.get("rd", INITIAL_RD_DEFAULT)),
        c0=float(model_cfg.get("c0", INITIAL_C_DEFAULT)),
        alpha=float(model_cfg.get("alpha", 0.35)),
        omega=float(model_cfg.get("omega", 2.0 * np.pi)),
    )


def build_sim_config_from_config(exp_cfg: dict) -> SimulationConfig:
    sim_cfg = exp_cfg["simulation"]
    return SimulationConfig(
        t0=float(sim_cfg["t0"]),
        t1=float(sim_cfg["t1"]),
        dt=float(sim_cfg["dt"]),
        p0=float(sim_cfg["p0"]),
        min_compliance=float(sim_cfg.get("min_compliance", 1e-12)),
    )


def simulate_for_cycles(params: WindkesselParams, cfg: SimulationConfig, n_cycles: int) -> dict:
    if params.omega <= 0.0:
        raise ValueError("omega must be strictly positive to define a cycle period.")

    period = (2.0 * np.pi) / params.omega
    run_cfg = SimulationConfig(
        t0=cfg.t0,
        t1=cfg.t0 + n_cycles * period,
        dt=cfg.dt,
        p0=cfg.p0,
        min_compliance=cfg.min_compliance,
    )
    out = simulate(params, run_cfg)
    out["period"] = period
    return out


def interpolate_cycle(t: np.ndarray, p: np.ndarray, cycle_start: float, period: float, phase_grid: np.ndarray) -> np.ndarray:
    local_t = cycle_start + phase_grid
    return np.interp(local_t, t, p)


def benchmark_cycle_convergence(
    params: WindkesselParams,
    cfg: SimulationConfig,
    n_cycles: int = 8,
    n_phase_samples: int = 400,
    abs_tolerance: float = 1e-2,
    rel_tolerance: float = 1e-3,
) -> CycleConvergenceResult:
    out = simulate_for_cycles(params, cfg, n_cycles=n_cycles)
    t = out["t"]
    p = out["p"]
    period = float(out["period"])

    phase_grid = np.linspace(0.0, period, n_phase_samples)

    linf_by_cycle: list[float] = []
    rel_l2_by_cycle: list[float] = []

    prev_cycle = interpolate_cycle(t, p, cfg.t0, period, phase_grid)
    for k in range(1, n_cycles):
        cycle_start = cfg.t0 + k * period
        cur_cycle = interpolate_cycle(t, p, cycle_start, period, phase_grid)
        diff = cur_cycle - prev_cycle

        linf = float(np.max(np.abs(diff)))
        rel_l2 = float(np.linalg.norm(diff) / max(np.linalg.norm(cur_cycle), 1e-12))

        linf_by_cycle.append(linf)
        rel_l2_by_cycle.append(rel_l2)
        prev_cycle = cur_cycle

    converged = (
        len(linf_by_cycle) > 0
        and linf_by_cycle[-1] <= abs_tolerance
        and rel_l2_by_cycle[-1] <= rel_tolerance
    )

    return CycleConvergenceResult(
        period=period,
        n_cycles=n_cycles,
        abs_tolerance=abs_tolerance,
        rel_tolerance=rel_tolerance,
        linf_by_cycle=linf_by_cycle,
        rel_l2_by_cycle=rel_l2_by_cycle,
        converged=converged,
    )


def cycle_waveform(
    out: dict,
    cycle_start: float,
    period: float,
    n_phase_samples: int = 800,
) -> tuple[np.ndarray, np.ndarray]:
    phase = np.linspace(0.0, period, n_phase_samples, endpoint=False)
    waveform = interpolate_cycle(out["t"], out["p"], cycle_start, period, phase)
    return phase, waveform


def benchmark_dt_refinement(
    params: WindkesselParams,
    cfg: SimulationConfig,
    n_cycles: int = 8,
    n_phase_samples: int = 800,
) -> DtRefinementResult:
    dt1 = cfg.dt
    dt2 = 0.5 * dt1
    dt3 = 0.5 * dt2

    period = (2.0 * np.pi) / params.omega
    cfg1 = SimulationConfig(cfg.t0, cfg.t0 + n_cycles * period, dt1, cfg.p0, cfg.min_compliance)
    cfg2 = SimulationConfig(cfg.t0, cfg.t0 + n_cycles * period, dt2, cfg.p0, cfg.min_compliance)
    cfg3 = SimulationConfig(cfg.t0, cfg.t0 + n_cycles * period, dt3, cfg.p0, cfg.min_compliance)

    out1 = simulate(params, cfg1)
    out2 = simulate(params, cfg2)
    out3 = simulate(params, cfg3)

    compare_cycle_start = cfg.t0 + (n_cycles - 1) * period
    phase, p1 = cycle_waveform(out1, compare_cycle_start, period, n_phase_samples=n_phase_samples)
    _, p2 = cycle_waveform(out2, compare_cycle_start, period, n_phase_samples=n_phase_samples)
    _, p3 = cycle_waveform(out3, compare_cycle_start, period, n_phase_samples=n_phase_samples)

    e12 = float(np.max(np.abs(p1 - p2)))
    e23 = float(np.max(np.abs(p2 - p3)))

    if e12 > 0.0 and e23 > 0.0:
        p_est = float(np.log(e12 / e23) / np.log(2.0))
    else:
        p_est = float("nan")

    return DtRefinementResult(
        dt_levels=[float(dt1), float(dt2), float(dt3)],
        linf_error_dt_vs_dt2=e12,
        linf_error_dt2_vs_dt4=e23,
        estimated_order_linf=p_est,
    )


def main() -> None:
    cfg_path = Path("config") / "experiment_config.json"
    exp_cfg = load_experiment_config(cfg_path)

    params = build_params_from_config(exp_cfg)
    cfg = build_sim_config_from_config(exp_cfg)

    n_cycles = 8
    cycle_result = benchmark_cycle_convergence(params, cfg, n_cycles=n_cycles)
    dt_result = benchmark_dt_refinement(params, cfg)
    out_cycles = simulate_for_cycles(params, cfg, n_cycles=n_cycles)

    print("Deterministic benchmark")
    print("-" * 60)
    print(f"Cycle period: {cycle_result.period:.6f}")
    print(f"Converged to periodic behavior: {cycle_result.converged}")
    print("Cycle-to-cycle error metrics (k = cycle index, compared to k-1):")
    for i, (linf, rel_l2) in enumerate(zip(cycle_result.linf_by_cycle, cycle_result.rel_l2_by_cycle), start=1):
        print(f"  k={i}: L_inf={linf:.6e}, rel_L2={rel_l2:.6e}")

    print("\nTime-step refinement (3 levels):")
    print(f"  dt levels: {dt_result.dt_levels}")
    print(f"  ||P_dt - P_dt/2||_inf   = {dt_result.linf_error_dt_vs_dt2:.6e}")
    print(f"  ||P_dt/2 - P_dt/4||_inf = {dt_result.linf_error_dt2_vs_dt4:.6e}")
    print(f"  estimated order p        = {dt_result.estimated_order_linf:.4f}")

    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)

    out_payload = {
        "cycle_convergence": asdict(cycle_result),
        "dt_refinement": asdict(dt_result),
    }

    out_json = out_dir / "deterministic_benchmark.json"
    with out_json.open("w", encoding="utf-8") as fp:
        json.dump(out_payload, fp, indent=2)

    fig_cycles = out_dir / "deterministic_last3cycles.png"
    _plot_last_three_cycles(out_cycles, cycle_result.period, fig_cycles)

    fig_dt = out_dir / "dt_refinement_error_vs_dt.png"
    _plot_dt_refinement(dt_result, fig_dt)

    print(f"\nSaved benchmark report: {out_json}")
    print(f"Saved figure: {fig_cycles}")
    print(f"Saved figure: {fig_dt}")


if __name__ == "__main__":
    main()
