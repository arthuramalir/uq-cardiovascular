"""
Parameter recovery diagnostic for Wk3 synthetic dataset.

Purpose:
  Calibrate windkessel model to Wk3 synthetic cases and compare recovered 
  parameters against known ground truth. This identifies whether the model 
  structure and calibration procedure are sound.

Usage:
  python parameter_recovery_diagnostic.py --n-cases 20 --seed 42
"""

import json
import numpy as np
import pandas as pd
from pathlib import Path
import argparse
import scipy.io as sio
from scipy.optimize import minimize
import matplotlib.pyplot as plt

# Import your model and benchmark code
import sys
sys.path.insert(0, str(Path(__file__).parent))
from windkessel_solver import WindkesselSolver
from benchmark_mat_dataset import load_wk3_case, ValidationThresholds

def extract_wk3_parameters_from_caseid(case_id, wk3_index_file="outputs/mat_case_index.csv"):
    """
    Extract parameter values from Wk3 case_id.
    Wk3 uses a factorial design: HR (5 levels), R (5), C (5), Z_c (5), P_out (5).
    case_id encodes indices into these parameter grids.
    
    Returns dict with HR, R, C, Z_c, P_out (ground truth).
    """
    try:
        index_df = pd.read_csv(wk3_index_file)
        row = index_df[index_df['case_id'] == case_id].iloc[0]
        
        # Extract parameter indices (assuming naming convention in CSV)
        # Adjust field names based on actual CSV structure
        return {
            'HR': row.get('HR', np.nan),
            'R': row.get('R', np.nan),
            'C': row.get('C', np.nan),
            'Z_c': row.get('Z_c', np.nan),
            'P_out': row.get('P_out', np.nan),
        }
    except Exception as e:
        print(f"Could not extract parameters for case {case_id}: {e}")
        return None

def objective_rmse(params, time, pressure_target, flow_target, solver, 
                   fixed_params=None):
    """
    Objective function: sum of squared RMSE on pressure and flow.
    params = [HR, R, C, Z_c] (P_out often fixed to diastolic).
    """
    if fixed_params is None:
        fixed_params = {}
    
    hr, r_val, c_val, z_c_val = params
    
    # Validate parameter bounds (physiologically reasonable)
    if not (40 <= hr <= 120 and 0.5 <= r_val <= 3.0 and 
            0.5 <= c_val <= 3.0 and 0.1 <= z_c_val <= 1.0):
        return 1e10
    
    p_out = fixed_params.get('P_out', 80)
    
    try:
        # Run solver with candidate parameters
        solver.set_parameters(
            HR=hr, R=r_val, C=c_val, Z_c=z_c_val, P_out=p_out
        )
        t_sim, p_sim, q_sim = solver.run()
        
        # Interpolate to target time grid
        p_interp = np.interp(time, t_sim, p_sim)
        q_interp = np.interp(time, t_sim, q_sim)
        
        # Compute RMSE
        rmse_p = np.sqrt(np.mean((p_interp - pressure_target) ** 2))
        rmse_q = np.sqrt(np.mean((q_interp - flow_target) ** 2))
        
        # Normalize by target std to make scale-invariant
        rmse_p_norm = rmse_p / (np.std(pressure_target) + 1e-6)
        rmse_q_norm = rmse_q / (np.std(flow_target) + 1e-6)
        
        return rmse_p_norm + rmse_q_norm
    except Exception as e:
        return 1e10

def calibrate_to_case(case_id, solver, wk3_file, initial_guess=None, 
                      fixed_params=None):
    """
    Calibrate solver parameters to a single Wk3 case.
    
    Returns:
      recovered_params: dict with HR, R, C, Z_c
      fit_error: final objective value
      ground_truth: dict with known parameters (if available)
    """
    # Load case data
    try:
        data = load_wk3_case(case_id, wk3_file)
        time = data['time']
        pressure = data['pressure']
        flow = data['flow']
    except Exception as e:
        print(f"Failed to load case {case_id}: {e}")
        return None, None, None
    
    # Get ground truth if available
    ground_truth = extract_wk3_parameters_from_caseid(case_id)
    
    # Initial guess
    if initial_guess is None:
        initial_guess = [75, 1.5, 1.0, 0.5]  # HR, R, C, Z_c
    
    if fixed_params is None:
        fixed_params = {}
    
    # Optimize
    result = minimize(
        objective_rmse,
        initial_guess,
        args=(time, pressure, flow, solver, fixed_params),
        method='Nelder-Mead',
        options={'maxiter': 500, 'xatol': 1e-4, 'fatol': 1e-6}
    )
    
    recovered = {
        'HR': result.x[0],
        'R': result.x[1],
        'C': result.x[2],
        'Z_c': result.x[3],
        'P_out': fixed_params.get('P_out', 80),
    }
    
    return recovered, result.fun, ground_truth

def main():
    parser = argparse.ArgumentParser(
        description="Diagnose parameter recovery for Wk3 synthetic dataset"
    )
    parser.add_argument('--n-cases', type=int, default=20,
                        help="Number of Wk3 cases to calibrate")
    parser.add_argument('--seed', type=int, default=42,
                        help="Random seed for case selection")
    parser.add_argument('--wk3-file', type=str, 
                        default='dataset_simulatedpressurenbloodflows/Wk3_reference_v2.mat',
                        help="Path to Wk3 MAT file")
    parser.add_argument('--output-dir', type=str, default='outputs',
                        help="Output directory for results")
    
    args = parser.parse_args()
    
    # Set seed and load index
    np.random.seed(args.seed)
    index_df = pd.read_csv('outputs/mat_case_index.csv')
    wk3_cases = index_df[index_df['dataset'] == 'Wk3_reference_v2']['case_id'].values
    
    # Sample cases
    sampled_cases = np.random.choice(wk3_cases, size=min(args.n_cases, len(wk3_cases)), 
                                      replace=False)
    
    print(f"Sampling {len(sampled_cases)} Wk3 cases for parameter recovery...")
    
    # Initialize solver
    solver = WindkesselSolver()
    
    # Results storage
    results = []
    
    for i, case_id in enumerate(sampled_cases):
        print(f"  [{i+1}/{len(sampled_cases)}] Case {case_id}...", end=' ', flush=True)
        
        recovered, fit_error, ground_truth = calibrate_to_case(
            case_id, solver, args.wk3_file
        )
        
        if recovered is None:
            print("FAILED")
            continue
        
        results.append({
            'case_id': case_id,
            'fit_error': fit_error,
            'recovered_HR': recovered['HR'],
            'recovered_R': recovered['R'],
            'recovered_C': recovered['C'],
            'recovered_Z_c': recovered['Z_c'],
            'true_HR': ground_truth.get('HR') if ground_truth else np.nan,
            'true_R': ground_truth.get('R') if ground_truth else np.nan,
            'true_C': ground_truth.get('C') if ground_truth else np.nan,
            'true_Z_c': ground_truth.get('Z_c') if ground_truth else np.nan,
        })
        
        print(f"fit_error={fit_error:.4f}")
    
    # Save results
    results_df = pd.DataFrame(results)
    output_file = Path(args.output_dir) / 'parameter_recovery_diagnostic.csv'
    results_df.to_csv(output_file, index=False)
    
    print(f"\nResults saved to {output_file}")
    
    # Summary statistics
    if len(results_df) > 0 and not results_df['true_HR'].isna().all():
        print("\n=== Recovery Accuracy ===")
        for param in ['HR', 'R', 'C', 'Z_c']:
            true_col = f'true_{param}'
            recovered_col = f'recovered_{param}'
            if true_col in results_df.columns:
                mask = ~results_df[true_col].isna()
                if mask.sum() > 0:
                    relative_errors = np.abs(
                        results_df.loc[mask, recovered_col].values - 
                        results_df.loc[mask, true_col].values
                    ) / (np.abs(results_df.loc[mask, true_col].values) + 1e-6)
                    print(f"{param}: median relative error = {np.median(relative_errors):.3f} "
                          f"(median = {np.median(results_df.loc[mask, recovered_col]):.3f}, "
                          f"true range {results_df.loc[mask, true_col].min():.3f}–{results_df.loc[mask, true_col].max():.3f})")
    
    print(f"\nMedian fit error: {results_df['fit_error'].median():.4f}")
    print(f"Mean fit error: {results_df['fit_error'].mean():.4f}")

if __name__ == '__main__':
    main()
