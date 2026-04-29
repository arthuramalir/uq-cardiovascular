"""
Waveform diagnostic visualization for failed benchmark cases.

Purpose:
  Load a specific failed Wk3 case, run model prediction, and overlay 
  pressure/flow with residuals to diagnose where error concentrates 
  (amplitude, timing, baseline).

Usage:
  python waveform_diagnostic.py --case-id <id> --dataset Wk3_reference_v2 --output-dir outputs
"""

import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import argparse
import sys

sys.path.insert(0, str(Path(__file__).parent))
from windkessel_solver import WindkesselSolver
from benchmark_mat_dataset import load_wk3_case, load_pwdb_case, ValidationThresholds

def get_model_prediction(case_id, dataset, solver, calibrated_params=None):
    """
    Run windkessel model for a case and return time, pressure, flow.
    
    If calibrated_params is None, uses nominal parameters (diagnostic only).
    """
    if dataset == 'Wk3_reference_v2':
        case_data = load_wk3_case(case_id, 
                                   'dataset_simulatedpressurenbloodflows/Wk3_reference_v2.mat')
    elif dataset == 'pwdb_4374_reference_v2':
        case_data = load_pwdb_case(case_id, 
                                    'dataset_simulatedpressurenbloodflows/pwdb_4374_reference_v2.mat')
    else:
        raise ValueError(f"Unknown dataset: {dataset}")
    
    time_ref = case_data['time']
    
    # Extract parameters from case metadata (if available) or use calibrated values
    if calibrated_params:
        hr, r_val, c_val, z_c_val = (calibrated_params.get('HR', 75),
                                       calibrated_params.get('R', 1.5),
                                       calibrated_params.get('C', 1.0),
                                       calibrated_params.get('Z_c', 0.5))
    else:
        # Fallback: use nominal values (diagnostic only; not intended for accuracy)
        hr, r_val, c_val, z_c_val = 75, 1.5, 1.0, 0.5
    
    solver.set_parameters(HR=hr, R=r_val, C=c_val, Z_c=z_c_val, P_out=80)
    t_sim, p_sim, q_sim = solver.run()
    
    # Interpolate to reference time grid
    p_pred = np.interp(time_ref, t_sim, p_sim)
    q_pred = np.interp(time_ref, t_sim, q_sim)
    
    return time_ref, p_pred, q_pred, case_data

def compute_diagnostics(time, p_true, q_true, p_pred, q_pred):
    """
    Compute waveform diagnostic metrics.
    
    Returns dict with:
      - rmse_p, rmse_q: overall errors
      - systolic, diastolic, mean errors (for pressure)
      - phase lag (circular correlation)
      - early_systole, late_systole, diastole: cycle-phase error contributions
    """
    thresholds = ValidationThresholds()
    
    rmse_p = np.sqrt(np.mean((p_true - p_pred) ** 2))
    rmse_q = np.sqrt(np.mean((q_true - q_pred) ** 2))
    
    p_systolic_true = np.max(p_true)
    p_systolic_pred = np.max(p_pred)
    systolic_error = np.abs(p_systolic_true - p_systolic_pred)
    
    p_diastolic_true = np.min(p_true)
    p_diastolic_pred = np.min(p_pred)
    diastolic_error = np.abs(p_diastolic_true - p_diastolic_pred)
    
    p_mean_true = np.mean(p_true)
    p_mean_pred = np.mean(p_pred)
    mean_error = np.abs(p_mean_true - p_mean_pred)
    
    # Phase lag: compute via cross-correlation peak
    from scipy.signal import correlate
    corr = correlate(p_true - np.mean(p_true), p_pred - np.mean(p_pred), mode='same')
    lag_idx = np.argmax(corr) - len(p_true) // 2
    dt = time[1] - time[0] if len(time) > 1 else 1.0
    phase_lag_ms = lag_idx * dt
    
    # Cycle-phase contributions: split into thirds (early systole, late systole, diastole)
    n = len(time)
    early_idx = slice(0, n // 3)
    late_idx = slice(n // 3, 2 * n // 3)
    diastole_idx = slice(2 * n // 3, n)
    
    rmse_early = np.sqrt(np.mean((p_true[early_idx] - p_pred[early_idx]) ** 2))
    rmse_late = np.sqrt(np.mean((p_true[late_idx] - p_pred[late_idx]) ** 2))
    rmse_diastole = np.sqrt(np.mean((p_true[diastole_idx] - p_pred[diastole_idx]) ** 2))
    
    return {
        'rmse_p': rmse_p,
        'rmse_q': rmse_q,
        'systolic_error': systolic_error,
        'diastolic_error': diastolic_error,
        'mean_error': mean_error,
        'phase_lag_ms': phase_lag_ms,
        'rmse_early_systole': rmse_early,
        'rmse_late_systole': rmse_late,
        'rmse_diastole': rmse_diastole,
    }

def plot_waveform_diagnostic(case_id, time, p_true, q_true, p_pred, q_pred,
                             diagnostics, output_path):
    """
    Create a 2x2 panel figure:
      - Pressure: true vs. predicted
      - Flow: true vs. predicted
      - Pressure residual: true - predicted
      - Diagnostics summary table
    """
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # Panel 1: Pressure
    ax = axes[0, 0]
    ax.plot(time, p_true, 'b-', linewidth=2, label='True (Wk3)', alpha=0.8)
    ax.plot(time, p_pred, 'r--', linewidth=2, label='Predicted (Model)', alpha=0.8)
    ax.set_ylabel('Pressure (mmHg)', fontsize=11)
    ax.set_title(f'Aortic Pressure — Case {case_id}', fontsize=12, fontweight='bold')
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    
    # Panel 2: Flow
    ax = axes[0, 1]
    ax.plot(time, q_true, 'b-', linewidth=2, label='True (Wk3)', alpha=0.8)
    ax.plot(time, q_pred, 'r--', linewidth=2, label='Predicted (Model)', alpha=0.8)
    ax.set_ylabel('Flow (mL/s)', fontsize=11)
    ax.set_title('Aortic Flow', fontsize=12, fontweight='bold')
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    
    # Panel 3: Pressure Residual
    ax = axes[1, 0]
    residual_p = p_true - p_pred
    ax.fill_between(time, residual_p, 0, alpha=0.5, color='purple', label='True - Predicted')
    ax.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    ax.set_xlabel('Time (s)', fontsize=11)
    ax.set_ylabel('Pressure Residual (mmHg)', fontsize=11)
    ax.set_title('Pressure Error by Cycle Phase', fontsize=12, fontweight='bold')
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    
    # Panel 4: Diagnostic summary table
    ax = axes[1, 1]
    ax.axis('off')
    
    summary_text = (
        f"RMSE (Pressure): {diagnostics['rmse_p']:.2f} mmHg\n"
        f"RMSE (Flow): {diagnostics['rmse_q']:.2f} mL/s\n"
        f"\n"
        f"Systolic Error: {diagnostics['systolic_error']:.2f} mmHg\n"
        f"Diastolic Error: {diagnostics['diastolic_error']:.2f} mmHg\n"
        f"Mean Pressure Error: {diagnostics['mean_error']:.2f} mmHg\n"
        f"Phase Lag: {diagnostics['phase_lag_ms']:.2f} ms\n"
        f"\n"
        f"RMSE by Cycle Phase:\n"
        f"  Early Systole: {diagnostics['rmse_early_systole']:.2f} mmHg\n"
        f"  Late Systole: {diagnostics['rmse_late_systole']:.2f} mmHg\n"
        f"  Diastole: {diagnostics['rmse_diastole']:.2f} mmHg\n"
    )
    
    ax.text(0.1, 0.9, summary_text, transform=ax.transAxes,
            fontsize=10, verticalalignment='top', family='monospace',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"Waveform diagnostic saved to {output_path}")
    plt.close()

def main():
    parser = argparse.ArgumentParser(
        description="Visualize waveform diagnostics for a specific case"
    )
    parser.add_argument('--case-id', type=str, required=True,
                        help="Case ID to diagnose")
    parser.add_argument('--dataset', type=str, default='Wk3_reference_v2',
                        choices=['Wk3_reference_v2', 'pwdb_4374_reference_v2'],
                        help="Dataset name")
    parser.add_argument('--output-dir', type=str, default='outputs',
                        help="Output directory for plots")
    parser.add_argument('--use-calibrated-params', type=str, default=None,
                        help="Path to CSV with calibrated parameters (from parameter_recovery_diagnostic.py)")
    
    args = parser.parse_args()
    
    # Initialize solver
    solver = WindkesselSolver()
    
    # Load calibrated parameters if provided
    calibrated_params = None
    if args.use_calibrated_params and Path(args.use_calibrated_params).exists():
        df = pd.read_csv(args.use_calibrated_params)
        row = df[df['case_id'] == args.case_id]
        if len(row) > 0:
            calibrated_params = row.iloc[0].to_dict()
            print(f"Using calibrated parameters for {args.case_id}")
    
    # Get model prediction and case data
    print(f"Loading case {args.case_id} from {args.dataset}...")
    time, p_pred, q_pred, case_data = get_model_prediction(
        args.case_id, args.dataset, solver, calibrated_params
    )
    
    p_true = case_data['pressure']
    q_true = case_data['flow']
    
    # Compute diagnostics
    diagnostics = compute_diagnostics(time, p_true, q_true, p_pred, q_pred)
    
    print("\nDiagnostics:")
    for key, val in diagnostics.items():
        print(f"  {key}: {val:.4f}")
    
    # Plot
    output_path = Path(args.output_dir) / f"waveform_diagnostic_{args.case_id}.png"
    plot_waveform_diagnostic(args.case_id, time, p_true, q_true, p_pred, q_pred,
                             diagnostics, str(output_path))

if __name__ == '__main__':
    main()
