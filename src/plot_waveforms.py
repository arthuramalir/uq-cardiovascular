"""
Generate publication-quality sinusoidal waveform plots for the coronary project.

Plots include:
1. Single cardiac cycle: All pressures and flows (Pa, Pim, Pc, Q, C(t))
2. Scenario comparison: Normal vs stenosis vs failure
3. Pressure-flow phase plane
4. Uncertainty bands from Phase 2 surrogate
5. Failure threshold highlighted
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp

# Import model components
from coronary_model import CoronaryModelConfig, coronary_outflow, coronary_rhs, proximal_resistance
from drivers import DriverConfig, aortic_pressure, intramyocardial_pressure
from simulation import SimulationConfig, SampledParameters, simulate_coronary_cycle


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def setup_scenarios() -> dict[str, SampledParameters]:
    """Define three scenarios: normal, stenosis, failure."""
    # Baseline (normal) scenario
    normal = SampledParameters(
        radius_mm=1.5,      # Normal lumen radius
        r0=0.5,             # Normal microvascular resistance
        compliance=0.002,   # Normal compliance
        hr=70.0,            # Normal heart rate
        p_mean=95.0,        # Normal mean pressure
    )
    
    # Stenosis scenario: reduced radius (increased resistance)
    stenosis = SampledParameters(
        radius_mm=0.8,      # Stenosed vessel (47% area reduction)
        r0=0.5,
        compliance=0.002,
        hr=70.0,
        p_mean=95.0,
    )
    
    # Failure scenario: severe stenosis + low pressure
    failure = SampledParameters(
        radius_mm=0.42,     # Severe stenosis (81% area reduction)
        r0=0.6,             # Elevated microvascular resistance
        compliance=0.0015,  # Reduced compliance
        hr=75.0,            # Elevated HR
        p_mean=80.0,        # Low mean pressure
    )
    
    return {
        "normal": normal,
        "stenosis": stenosis,
        "failure": failure,
    }


def run_simulations(scenarios: dict[str, SampledParameters]) -> dict[str, dict]:
    """Run coronary simulations for each scenario."""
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
        p_dias=80.0,  # Approximate; will be overridden per sample
        hr=70.0,
        k_im=0.8,
    )
    
    sim_cfg = SimulationConfig(n_cycles=3, points_per_cycle=250, pc0=80.0)
    
    results = {}
    for name, sample in scenarios.items():
        print(f"Running simulation: {name}")
        output = simulate_coronary_cycle(sample, model_cfg, driver_cfg, sim_cfg)
        results[name] = {
            "sample": sample,
            "output": output,
        }
    
    return results


def plot_single_cycle_comprehensive(
    results: dict[str, dict],
    output_dir: Path = Path("outputs"),
) -> None:
    """
    Plot all waveforms for the normal scenario: Pa, Pim, Pc, Q, C(t) in one figure.
    """
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Extract normal scenario
    normal_output = results["normal"]["output"]
    normal_sample = results["normal"]["sample"]
    
    t = normal_output["t"]
    pa = normal_output["pa"]
    pim = normal_output["pim"]
    pc = normal_output["pc"]
    q_out = normal_output["q_out"]
    
    # Compute compliance over time
    driver = normal_output["driver"]
    omega = 2.0 * np.pi * (driver.hr / 60.0)
    c_t = 0.002 * (1.0 + 0.35 * np.sin(omega * t))
    
    # Extract last cycle for clarity
    t_end = driver.period * 3
    t_start_last = t_end - driver.period
    mask_last = t >= t_start_last
    t_last = t[mask_last] - t_start_last  # Normalize to [0, period]
    
    # Create 5-panel figure
    fig, axes = plt.subplots(5, 1, figsize=(11, 13))
    fig.suptitle(
        "Coronary Hemodynamics: Single Cardiac Cycle\n(Normal Scenario: r=1.5mm, P_mean=95 mmHg, HR=70 bpm)",
        fontsize=14, fontweight="bold"
    )
    
    # Panel 1: Aortic Pressure
    ax = axes[0]
    ax.plot(t_last, pa[mask_last], linewidth=2.5, color="#0072B2", label="Aortic Pressure P_a")
    ax.fill_between(t_last, pa[mask_last] - 3, pa[mask_last] + 3, alpha=0.15, color="#0072B2")
    ax.set_ylabel("P_a [mmHg]", fontsize=11, fontweight="bold")
    ax.set_title("(a) Arterial Driving Pressure", fontsize=10, loc="left", fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)
    ax.set_xlim([0, driver.period])
    
    # Panel 2: Intramyocardial Pressure
    ax = axes[1]
    ax.plot(t_last, pim[mask_last], linewidth=2.5, color="#D55E00", label="Intramyocardial P_im")
    ax.fill_between(t_last, 0, pim[mask_last], alpha=0.2, color="#D55E00")
    ax.set_ylabel("P_im [mmHg]", fontsize=11, fontweight="bold")
    ax.set_title("(b) Systolic Compressive Pressure", fontsize=10, loc="left", fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)
    ax.set_xlim([0, driver.period])
    ax.set_ylim([0, None])
    
    # Panel 3: Coronary Pressure
    ax = axes[2]
    ax.plot(t_last, pc[mask_last], linewidth=2.5, color="#009E73", label="Coronary P_c")
    ax.fill_between(t_last, pc[mask_last] - 2, pc[mask_last] + 2, alpha=0.15, color="#009E73")
    ax.plot(t_last, pa[mask_last], linewidth=1.5, color="#0072B2", linestyle="--", alpha=0.6, label="Aortic P_a (ref)")
    ax.set_ylabel("P_c [mmHg]", fontsize=11, fontweight="bold")
    ax.set_title("(c) Coronary Pressure Response", fontsize=10, loc="left", fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)
    ax.set_xlim([0, driver.period])
    
    # Panel 4: Coronary Flow
    ax = axes[3]
    q_ml_min = q_out[mask_last] * 60.0  # Convert mL/s to mL/min
    ax.plot(t_last, q_ml_min, linewidth=2.5, color="#CC79A7", label="Coronary Flow Q_out")
    ax.axhline(150, color="red", linestyle="--", linewidth=2, alpha=0.7, label="Critical threshold (150 mL/min)")
    ax.fill_between(t_last, 0, q_ml_min, alpha=0.2, color="#CC79A7")
    ax.set_ylabel("Q [mL/min]", fontsize=11, fontweight="bold")
    ax.set_title("(d) Coronary Flow (Last Cycle Average = {:.1f} mL/min)".format(normal_output["q_mean_ml_min"]), 
                 fontsize=10, loc="left", fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)
    ax.set_xlim([0, driver.period])
    ax.set_ylim([0, None])
    
    # Panel 5: Compliance
    ax = axes[4]
    c_last = c_t[mask_last] * 1000  # Convert to mL/mmHg for better visibility
    ax.plot(t_last, c_last, linewidth=2.5, color="#E69F00", label="Compliance C(t)")
    ax.fill_between(t_last, c_last.min(), c_last, alpha=0.2, color="#E69F00")
    ax.set_ylabel("C(t) [mL/mmHg × 10³]", fontsize=11, fontweight="bold")
    ax.set_xlabel("Time [s]", fontsize=11, fontweight="bold")
    ax.set_title("(e) Time-Varying Compliance", fontsize=10, loc="left", fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=9)
    ax.set_xlim([0, driver.period])
    
    plt.tight_layout()
    fig.savefig(output_dir / "waveforms_comprehensive_single_cycle.png", dpi=300, bbox_inches="tight")
    print(f"Saved: {output_dir / 'waveforms_comprehensive_single_cycle.png'}")
    plt.close(fig)


def plot_scenario_comparison(
    results: dict[str, dict],
    output_dir: Path = Path("outputs"),
) -> None:
    """
    Compare three scenarios (normal, stenosis, failure) side-by-side.
    """
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create 3x3 subplot grid: rows=scenarios, columns=[Pa, Pc, Q]
    fig, axes = plt.subplots(3, 3, figsize=(15, 11))
    fig.suptitle(
        "Scenario Comparison: Impact of Stenosis and Pressure on Coronary Hemodynamics",
        fontsize=14, fontweight="bold"
    )
    
    scenario_names = ["normal", "stenosis", "failure"]
    scenario_labels = [
        "Normal (r=1.5mm, P_mean=95)",
        "Stenosis (r=0.8mm, P_mean=95)",
        "Failure (r=0.42mm, P_mean=80)",
    ]
    colors = ["#0072B2", "#D55E00", "#CC0000"]
    
    for row, (name, label, color) in enumerate(zip(scenario_names, scenario_labels, colors)):
        output = results[name]["output"]
        sample = results[name]["sample"]
        
        t = output["t"]
        pa = output["pa"]
        pc = output["pc"]
        q_out = output["q_out"] * 60.0  # Convert to mL/min
        driver = output["driver"]
        
        # Extract last cycle
        t_end = driver.period * 3
        t_start_last = t_end - driver.period
        mask_last = t >= t_start_last
        t_last = t[mask_last] - t_start_last
        
        # Column 0: Aortic Pressure
        ax = axes[row, 0]
        ax.plot(t_last, pa[mask_last], linewidth=2, color=color)
        ax.set_ylabel("P_a [mmHg]", fontsize=10)
        if row == 0:
            ax.set_title("Aortic Pressure P_a", fontsize=11, fontweight="bold")
        ax.grid(True, alpha=0.3)
        ax.set_xlim([0, driver.period])
        if row == 2:
            ax.set_xlabel("Time [s]", fontsize=10)
        else:
            ax.set_xticklabels([])
        # Add scenario label on left
        ax.text(-0.4, 0.5, label, transform=ax.transAxes, fontsize=10, 
                verticalalignment="center", fontweight="bold", rotation=90)
        
        # Column 1: Coronary Pressure
        ax = axes[row, 1]
        ax.plot(t_last, pc[mask_last], linewidth=2, color=color, label="P_c")
        ax.plot(t_last, pa[mask_last], linewidth=1, color="gray", linestyle="--", alpha=0.5, label="P_a (ref)")
        ax.set_ylabel("P_c [mmHg]", fontsize=10)
        if row == 0:
            ax.set_title("Coronary Pressure P_c", fontsize=11, fontweight="bold")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right", fontsize=8)
        ax.set_xlim([0, driver.period])
        if row == 2:
            ax.set_xlabel("Time [s]", fontsize=10)
        else:
            ax.set_xticklabels([])
        
        # Column 2: Coronary Flow
        ax = axes[row, 2]
        ax.plot(t_last, q_out[mask_last], linewidth=2, color=color)
        ax.axhline(150, color="red", linestyle="--", linewidth=1.5, alpha=0.6, label="Failure threshold")
        ax.fill_between(t_last, 150, q_out[mask_last], where=(q_out[mask_last] < 150), 
                        alpha=0.2, color="red", label="Failure region")
        ax.set_ylabel("Q [mL/min]", fontsize=10)
        if row == 0:
            ax.set_title("Coronary Flow Q", fontsize=11, fontweight="bold")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="upper right", fontsize=8)
        ax.set_xlim([0, driver.period])
        ax.set_ylim([0, 350])
        if row == 2:
            ax.set_xlabel("Time [s]", fontsize=10)
        else:
            ax.set_xticklabels([])
        
        # Add cycle-average flow as annotation
        q_mean = output["q_mean_ml_min"]
        status = "FAIL" if q_mean < 150 else "OK"
        ax.text(0.5, 0.95, f"Mean Q={q_mean:.0f}\n{status}", 
                transform=ax.transAxes, fontsize=10, ha="center", va="top",
                bbox=dict(boxstyle="round", facecolor=("lightcoral" if status == "FAIL" else "lightgreen"), alpha=0.7),
                fontweight="bold")
    
    plt.tight_layout()
    fig.savefig(output_dir / "waveforms_scenario_comparison.png", dpi=300, bbox_inches="tight")
    print(f"Saved: {output_dir / 'waveforms_scenario_comparison.png'}")
    plt.close(fig)


def plot_single_phase_plane(
    output: dict,
    scenario_name: str,
    scenario_label: str,
    line_color: str,
    output_dir: Path = Path("outputs"),
) -> None:
    """
    Plot a single high-quality pressure-flow phase plane with directional arrows.
    Creates a clear hysteresis loop for one scenario.
    """
    pc = output["pc"]
    q_out = output["q_out"] * 60.0  # mL/min
    
    # Extract last cycle
    driver = output["driver"]
    t = output["t"]
    t_end = driver.period * 3
    t_start_last = t_end - driver.period
    mask_last = t >= t_start_last
    
    pc_last = pc[mask_last]
    q_last = q_out[mask_last]
    
    # Create figure
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Plot continuous curve with color progression
    n_points = len(pc_last)
    for i in range(n_points - 1):
        ax.plot(pc_last[i:i+2], q_last[i:i+2], 
               color=line_color, linewidth=3, alpha=0.7, zorder=3)
    
    # Add directional arrows along the curve
    arrow_indices = np.linspace(0, n_points - 2, 8, dtype=int)
    for idx in arrow_indices:
        dx = pc_last[idx + 1] - pc_last[idx]
        dy = q_last[idx + 1] - q_last[idx]
        if np.sqrt(dx**2 + dy**2) > 0.1:  # Only draw if there's significant movement
            ax.arrow(pc_last[idx], q_last[idx], dx * 0.8, dy * 0.8,
                    head_width=2, head_length=1.5, fc=line_color, ec=line_color, 
                    alpha=0.8, zorder=4)
    
    # Mark cycle start and end
    ax.plot(pc_last[0], q_last[0], "go", markersize=14, label="Diastole start (ED)", zorder=5, markeredgewidth=2, markeredgecolor="darkgreen")
    ax.plot(pc_last[-1], q_last[-1], "r*", markersize=20, label="Systole end (ES)", zorder=5, markeredgewidth=1.5, markeredgecolor="darkred")
    
    # Highlight failure zone
    ax.axhline(150, color="red", linestyle="--", linewidth=2.5, alpha=0.6, label="Failure threshold (150 mL/min)", zorder=2)
    ax.fill_between([ax.get_xlim()[0], ax.get_xlim()[1]], 0, 150, alpha=0.12, color="red", zorder=1)
    
    # Labels and title
    ax.set_xlabel("Coronary Pressure P_c [mmHg]", fontsize=13, fontweight="bold")
    ax.set_ylabel("Coronary Flow Q [mL/min]", fontsize=13, fontweight="bold")
    ax.set_title(f"Pressure-Flow Phase Plane: {scenario_label}", fontsize=14, fontweight="bold", pad=15)
    
    # Grid and aesthetics
    ax.grid(True, alpha=0.3, linestyle=":", linewidth=1)
    ax.set_ylim([0, max(350, np.max(q_last) + 20)])
    
    # Legend
    ax.legend(loc="upper right", fontsize=11, framealpha=0.95, edgecolor="black")
    
    # Add physiological annotation
    textstr = "Hysteresis loop shows pressure-flow\ndecoupling during cardiac cycle:\n" \
              "• Counterclockwise motion = normal physiology\n" \
              "• Wider loop = greater impedance"
    ax.text(0.02, 0.98, textstr, transform=ax.transAxes, fontsize=10,
           verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    plt.tight_layout()
    filename = f"waveforms_pressure_flow_phase_plane_{scenario_name}.png"
    fig.savefig(output_dir / filename, dpi=300, bbox_inches="tight")
    print(f"Saved: {output_dir / filename}")
    plt.close(fig)


def plot_pressure_flow_phase_plane(
    results: dict[str, dict],
    output_dir: Path = Path("outputs"),
) -> None:
    """
    Generate three separate high-quality pressure-flow phase plane plots.
    Each scenario gets its own figure with clear hysteresis visualization.
    """
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    scenario_names = ["normal", "stenosis", "failure"]
    scenario_labels = [
        "Normal Coronary (r=1.5mm, P_mean=95 mmHg)",
        "Stenotic Coronary (r=0.8mm, P_mean=95 mmHg)",
        "Failure Coronary (r=0.42mm, P_mean=80 mmHg)",
    ]
    colors = ["#0072B2", "#D55E00", "#CC0000"]
    
    # Generate one separate plot for each scenario
    for name, label, color in zip(scenario_names, scenario_labels, colors):
        output = results[name]["output"]
        plot_single_phase_plane(output, name, label, color, output_dir)


def plot_uncertainty_bands(
    output_dir: Path = Path("outputs"),
) -> None:
    """
    Load Phase 2 surrogate predictions and plot uncertainty bands around normal scenario.
    """
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir
    
    # Try to load surrogate results
    surrogate_file = output_dir / "uq_surrogate_results.json"
    if not surrogate_file.exists():
        print(f"Surrogate results not found at {surrogate_file}. Skipping uncertainty plot.")
        return
    
    with open(surrogate_file, "r") as f:
        surrogate_data = json.load(f)
    
    # Extract Q_mean statistics (output_0)
    q_stats = surrogate_data["uq_stats"].get("output_0", {})
    
    if not q_stats:
        print("Q_mean statistics not found in surrogate results.")
        return
    
    # Create figure
    fig, ax = plt.subplots(figsize=(11, 6))
    
    # Plot nominal scenario
    model_cfg = CoronaryModelConfig()
    driver_cfg = DriverConfig(p_mean=95.0, a_a=25.0, p_sys=120.0, p_dias=80.0, hr=70.0, k_im=0.8)
    sim_cfg = SimulationConfig(n_cycles=3, points_per_cycle=250, pc0=80.0)
    
    nominal = SampledParameters(radius_mm=1.5, r0=0.5, compliance=0.002, hr=70.0, p_mean=95.0)
    nom_output = simulate_coronary_cycle(nominal, model_cfg, driver_cfg, sim_cfg)
    
    t = nom_output["t"]
    driver = nom_output["driver"]
    t_end = driver.period * 3
    t_start_last = t_end - driver.period
    mask_last = t >= t_start_last
    t_last = t[mask_last] - t_start_last
    
    # Time-varying uncertainty (simplified: assume symmetric bounds)
    mean_q = q_stats.get("mean", 3189)
    std_q = q_stats.get("std", 1117)
    p05_q = q_stats.get("p5", 1575)
    p95_q = q_stats.get("p95", 5193)
    
    # Plot nominal waveform (scaled for visibility on single cycle)
    q_nom = nom_output["q_out"][mask_last] * 60.0  # mL/min
    ax.plot(t_last, q_nom, linewidth=2.5, color="#0072B2", label="Single-cycle nominal flow", zorder=3)
    
    # Plot uncertainty band (showing Phase 2 overall range)
    ax.axhspan(p05_q, p95_q, alpha=0.15, color="#0072B2", label="Phase 2 UQ range (5–95%)")
    ax.axhline(mean_q, color="#0072B2", linestyle=":", linewidth=2, alpha=0.6, label="Phase 2 mean")
    
    # Highlight failure threshold
    ax.axhline(150, color="red", linestyle="--", linewidth=2.5, alpha=0.8, label="Failure threshold (150 mL/min)")
    ax.fill_between(t_last, 0, 150, alpha=0.1, color="red", label="Failure region")
    
    ax.set_xlabel("Time within Cardiac Cycle [s]", fontsize=12, fontweight="bold")
    ax.set_ylabel("Coronary Flow [mL/min]", fontsize=12, fontweight="bold")
    ax.set_title(
        "Uncertainty Propagation: Phase 2 Surrogate Variability vs. Phase 3 Failure Risk",
        fontsize=13, fontweight="bold"
    )
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right", fontsize=10, framealpha=0.95)
    ax.set_xlim([0, driver.period])
    ax.set_ylim([0, 6500])
    
    # Add annotation
    ax.text(0.5, 0.05, 
           f"Nominal scenario: r=1.5mm, P_mean=95mmHg, HR=70bpm | Mean cycle-avg Q={nom_output['q_mean_ml_min']:.0f} mL/min",
           transform=ax.transAxes, fontsize=10, ha="center", va="bottom",
           bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.8))
    
    plt.tight_layout()
    fig.savefig(output_dir / "waveforms_uncertainty_bands.png", dpi=300, bbox_inches="tight")
    print(f"Saved: {output_dir / 'waveforms_uncertainty_bands.png'}")
    plt.close(fig)


def plot_failure_mechanism_overlay(
    results: dict[str, dict],
    output_dir: Path = Path("outputs"),
) -> None:
    """
    Overlay normal and failure scenarios to highlight mechanistic differences.
    """
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(
        "Failure Mechanism: Comparing Normal vs. Failure Scenarios",
        fontsize=14, fontweight="bold"
    )
    
    normal_output = results["normal"]["output"]
    failure_output = results["failure"]["output"]
    
    # Extract last cycle for both
    driver_n = normal_output["driver"]
    driver_f = failure_output["driver"]
    
    t_n = normal_output["t"]
    t_f = failure_output["t"]
    
    t_end_n = driver_n.period * 3
    t_start_last_n = t_end_n - driver_n.period
    mask_last_n = t_n >= t_start_last_n
    t_last_n = t_n[mask_last_n] - t_start_last_n
    
    t_end_f = driver_f.period * 3
    t_start_last_f = t_end_f - driver_f.period
    mask_last_f = t_f >= t_start_last_f
    t_last_f = t_f[mask_last_f] - t_start_last_f
    
    # Panel 1: Pressure comparison
    ax = axes[0, 0]
    ax.plot(t_last_n, normal_output["pc"][mask_last_n], linewidth=2.5, color="#0072B2", label="Normal")
    ax.plot(t_last_f, failure_output["pc"][mask_last_f], linewidth=2.5, color="#CC0000", label="Failure")
    ax.set_ylabel("Coronary Pressure [mmHg]", fontsize=11, fontweight="bold")
    ax.set_title("(a) Pressure Response", fontsize=11, fontweight="bold", loc="left")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10)
    ax.set_xlim([0, max(driver_n.period, driver_f.period)])
    
    # Panel 2: Flow comparison
    ax = axes[0, 1]
    q_n = normal_output["q_out"][mask_last_n] * 60.0
    q_f = failure_output["q_out"][mask_last_f] * 60.0
    ax.plot(t_last_n, q_n, linewidth=2.5, color="#0072B2", label="Normal")
    ax.plot(t_last_f, q_f, linewidth=2.5, color="#CC0000", label="Failure")
    ax.axhline(150, color="red", linestyle="--", linewidth=2, alpha=0.6, label="Threshold")
    ax.fill_between(t_last_f, 0, 150, alpha=0.1, color="red")
    ax.set_ylabel("Coronary Flow [mL/min]", fontsize=11, fontweight="bold")
    ax.set_title("(b) Flow Response (Failure enters red zone)", fontsize=11, fontweight="bold", loc="left")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10)
    ax.set_xlim([0, max(driver_n.period, driver_f.period)])
    ax.set_ylim([0, 350])
    
    # Panel 3: Resistance comparison
    ax = axes[1, 0]
    rp_n = normal_output["rp"]
    rp_f = proximal_resistance(failure_output["q_out"][mask_last_f][0], 
                               CoronaryModelConfig())  # Approximate
    # Simplified: just show nominal values
    ax.text(0.5, 0.7, "Proximal Resistance (Hagen-Poiseuille):", 
           transform=ax.transAxes, fontsize=11, fontweight="bold", ha="center")
    ax.text(0.5, 0.55, f"Normal (r=1.5mm):\nR_p = {rp_n:.4f} mmHg·s/mL", 
           transform=ax.transAxes, fontsize=10, ha="center", bbox=dict(boxstyle="round", facecolor="lightblue", alpha=0.7))
    # Approximate Rp for failure (r=0.42): scales as r^-4
    rp_f_approx = rp_n * (1.5 / 0.42) ** 4
    ax.text(0.5, 0.25, f"Failure (r=0.42mm):\nR_p ≈ {rp_f_approx:.4f} mmHg·s/mL\n({rp_f_approx/rp_n:.1f}× increase)", 
           transform=ax.transAxes, fontsize=10, ha="center", bbox=dict(boxstyle="round", facecolor="lightcoral", alpha=0.7))
    ax.axis("off")
    ax.set_title("(c) Geometric Effect on Resistance", fontsize=11, fontweight="bold", loc="left")
    
    # Panel 4: Mean flow summary
    ax = axes[1, 1]
    scenarios = ["Normal\n(r=1.5mm)", "Failure\n(r=0.42mm)"]
    q_means = [normal_output["q_mean_ml_min"], failure_output["q_mean_ml_min"]]
    colors_bar = ["#0072B2", "#CC0000"]
    bars = ax.bar(scenarios, q_means, color=colors_bar, alpha=0.7, edgecolor="black", linewidth=2)
    ax.axhline(150, color="red", linestyle="--", linewidth=2.5, alpha=0.8, label="Failure threshold")
    
    # Add value labels on bars
    for bar, q in zip(bars, q_means):
        height = bar.get_height()
        status = "FAIL" if q < 150 else "PASS"
        ax.text(bar.get_x() + bar.get_width()/2., height + 20,
               f'{q:.0f}\n{status}', ha='center', va='bottom', fontsize=11, fontweight="bold",
               color=("red" if q < 150 else "green"))
    
    ax.set_ylabel("Cycle-Averaged Flow [mL/min]", fontsize=11, fontweight="bold")
    ax.set_title("(d) Cycle-Average Flow Comparison", fontsize=11, fontweight="bold", loc="left")
    ax.set_ylim([0, 400])
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3, axis="y")
    
    plt.tight_layout()
    fig.savefig(output_dir / "waveforms_failure_mechanism.png", dpi=300, bbox_inches="tight")
    print(f"Saved: {output_dir / 'waveforms_failure_mechanism.png'}")
    plt.close(fig)


def main():
    output_dir = PROJECT_ROOT / "outputs"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 70)
    print("SINUSOIDAL WAVEFORM GENERATION FOR CORONARY PROJECT")
    print("=" * 70)
    
    # Run simulations
    print("\n1. Running scenario simulations...")
    scenarios = setup_scenarios()
    results = run_simulations(scenarios)
    
    # Generate plots
    print("\n2. Generating publication-quality plots...")
    
    print("   - Comprehensive single-cycle waveforms...")
    plot_single_cycle_comprehensive(results, output_dir)
    
    print("   - Scenario comparison (normal vs stenosis vs failure)...")
    plot_scenario_comparison(results, output_dir)
    
    print("   - Pressure-flow phase planes...")
    plot_pressure_flow_phase_plane(results, output_dir)
    
    print("   - Uncertainty bands from Phase 2 surrogate...")
    plot_uncertainty_bands(output_dir)
    
    print("   - Failure mechanism overlay...")
    plot_failure_mechanism_overlay(results, output_dir)
    
    print("\n" + "=" * 70)
    print("WAVEFORM GENERATION COMPLETE")
    print("=" * 70)
    print(f"\nAll figures saved to: {output_dir}/")
    print("\nGenerated files:")
    print("  1. waveforms_comprehensive_single_cycle.png")
    print("  2. waveforms_scenario_comparison.png")
    print("  3. waveforms_pressure_flow_phase_plane_normal.png")
    print("  4. waveforms_pressure_flow_phase_plane_stenosis.png")
    print("  5. waveforms_pressure_flow_phase_plane_failure.png")
    print("  6. waveforms_uncertainty_bands.png")
    print("  7. waveforms_failure_mechanism.png")
    print("\nUse these in your presentation slides or report.")


if __name__ == "__main__":
    main()
