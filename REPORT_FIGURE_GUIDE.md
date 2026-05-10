# Report Figure Guide

This file maps the generated graphs to the report section where each figure should appear, with a short note on what the figure shows and why it belongs there.

## 1. Phase 1: Deterministic Validation

### 1.1 Core validation figures

| Figure | Suggested report section | Why it belongs there | File |
|---|---|---|---|
| Deterministic waveform over the last 3 cycles | Phase 1 / Validation results | Shows the stabilized WK3 solution after transients and is the clearest visual proof that the benchmark solver converges to a periodic waveform. | [deterministic_last3cycles.png](outputs/deterministic_last3cycles.png) |
| Time-step refinement error vs dt | Phase 1 / Numerical validation | Demonstrates numerical convergence of the RK4 solver and supports the chosen time step. | [dt_refinement_error_vs_dt.png](outputs/dt_refinement_error_vs_dt.png) |
| Baseline metrics summary bar chart | Phase 1 / Benchmark summary | Gives a compact view of the validation error levels across the reference dataset. | [baseline_metrics_bar.png](outputs/baseline_metrics_bar.png) |

### 1.2 Suggested caption text

- Deterministic waveform over the last 3 cycles: “Legacy WK3 benchmark solution showing the final three cardiac cycles after transient decay.”
- Time-step refinement: “RK4 time-step refinement study showing error decay as the integration step is reduced.”
- Baseline metrics summary: “Aggregate validation metrics for the WK3/PWDB benchmark comparison.”

## 2. Phase 2: Uncertainty Quantification

### 2.1 Core UQ figures

| Figure | Suggested report section | Why it belongs there | File |
|---|---|---|---|
| UQ summary | Phase 2 / Surrogate results | Summarizes surrogate output statistics and sensitivity patterns from the Monte Carlo propagation. | [uq_summary.png](outputs/uq_summary.png) |
| Uncertainty bands for waveforms | Phase 2 / Uncertainty propagation | Shows how the surrogate output spreads around the nominal waveform and makes the uncertainty visually interpretable. | [waveforms_uncertainty_bands.png](outputs/waveforms_uncertainty_bands.png) |

### 2.2 Suggested caption text

- UQ summary: “Phase 2 surrogate summary showing output variability and dominant sensitivity trends.”
- Uncertainty bands: “Nominal coronary waveform with Phase 2 uncertainty envelope and failure threshold overlay.”

## 3. Phase 3: Rare-Event Analysis

### 3.1 Core rare-event figures

| Figure | Suggested report section | Why it belongs there | File |
|---|---|---|---|
| Failure probability convergence | Phase 3 / Subset Simulation results | Shows whether the rare-event estimate stabilized across levels. | [pf_convergence.png](outputs/rare_event_coronary_flow/pf_convergence.png) |
| Final-level flow histogram | Phase 3 / Failure distribution | Shows how far the final samples fall below or near the failure threshold. | [q_mean_histogram.png](outputs/rare_event_coronary_flow/q_mean_histogram.png) |
| Radius vs mean flow scatter | Phase 3 / Tail mechanism analysis | Identifies the geometric driver of failure and makes the tail mechanism visible. | [radius_vs_qmean.png](outputs/rare_event_coronary_flow/radius_vs_qmean.png) |

### 3.2 Tail-mechanism support figures

| Figure | Suggested report section | Why it belongs there | File |
|---|---|---|---|
| Prior vs failure distributions | Phase 3 / Tail-mechanism analysis | Shows how the failure tail differs from the prior uncertainty population. | [prior_vs_failure_distributions.png](outputs/rare_event_parameter_links/prior_vs_failure_distributions.png) |
| Sensitivity rank shift | Phase 3 / Tail-mechanism analysis | Shows which parameters gain or lose importance in the failure tail. | [sensitivity_rank_shift.png](outputs/rare_event_parameter_links/sensitivity_rank_shift.png) |
| Partial dependence profiles | Phase 3 / Tail-mechanism analysis | Helps explain the nonlinear shape of the failure boundary. | [partial_dependence_profiles.png](outputs/rare_event_parameter_links/partial_dependence_profiles.png) |

### 3.3 Suggested caption text

- Failure probability convergence: “Subset Simulation convergence of the estimated failure probability across intermediate levels.”
- Final-level flow histogram: “Distribution of final-level mean coronary flow with the critical threshold highlighted.”
- Radius vs mean flow scatter: “Tail behavior showing the dominant influence of vessel radius on low-flow failure.”

## 4. Recommended Report Order

If you want the report to read naturally, use the figures in this order:

1. Phase 1 validation first: [deterministic_last3cycles.png](outputs/deterministic_last3cycles.png), [dt_refinement_error_vs_dt.png](outputs/dt_refinement_error_vs_dt.png), [baseline_metrics_bar.png](outputs/baseline_metrics_bar.png)
2. Phase 2 surrogate next: [uq_summary.png](outputs/uq_summary.png), [waveforms_uncertainty_bands.png](outputs/waveforms_uncertainty_bands.png)
3. Phase 3 rare-event results last: [pf_convergence.png](outputs/rare_event_coronary_flow/pf_convergence.png), [q_mean_histogram.png](outputs/rare_event_coronary_flow/q_mean_histogram.png), [radius_vs_qmean.png](outputs/rare_event_coronary_flow/radius_vs_qmean.png)
4. Tail-mechanism details after the main rare-event result if you want a longer Results section: [prior_vs_failure_distributions.png](outputs/rare_event_parameter_links/prior_vs_failure_distributions.png), [sensitivity_rank_shift.png](outputs/rare_event_parameter_links/sensitivity_rank_shift.png), [partial_dependence_profiles.png](outputs/rare_event_parameter_links/partial_dependence_profiles.png)

## 5. Notes

- The Phase 1 figure is the clearest graph for explaining the WK3 solver because it shows the stabilized periodic waveform rather than only the benchmark scores.
- The Phase 3 graphs should usually come after the Phase 2 uncertainty figures, because they build from the surrogate and the failure threshold logic.
- If you want a shorter report, keep only the figures in Section 4 and move the tail-mechanism support figures to an appendix.