**Results**

This section organizes the core findings across three analytical phases, with links to supporting figures and suggested text for manuscript integration. Results are presented in workflow order: deterministic baseline → surrogate & uncertainty → rare-event reliability analysis.

**Phase 1: Deterministic Validation**

The legacy 3-element Windkessel (WK3) model with time-varying compliance was used to reproduce reference MAT-file waveforms and establish a numerical baseline.

*Core figures (use in manuscript):*
- **Reference waveform (last 3 cycles):** [outputs/deterministic_last3cycles.png](outputs/deterministic_last3cycles.png)
  - Deterministic 3-cycle waveform at parameters rp=0.10, rd=0.90, c₀=1.5 F, α=0.35, ω=2π, dt=0.002 s, p₀=85 mmHg.

*Supporting figure:*
- **Timestep convergence study:** [outputs/dt_refinement_error_vs_dt.png](outputs/dt_refinement_error_vs_dt.png)
  - RK4 solver error vs. timestep Δt, confirming convergence at dt=0.002 s (optional: appendix or Results detail).

**Phase 2: Uncertainty Quantification & Surrogate**

A polynomial chaos expansion (PCE) surrogate was trained on 750 Latin-hypercube samples to enable rapid UQ propagation and sensitivity analysis.

*Core figures (use in manuscript):*
- **Uncertainty bands on baseline waveform:** [outputs/waveforms_uncertainty_bands.png](outputs/waveforms_uncertainty_bands.png)
  - Baseline waveform with 95% Monte-Carlo uncertainty envelope from surrogate sampling.
- **Scenario comparison:** [outputs/waveforms_scenario_comparison.png](outputs/waveforms_scenario_comparison.png)
  - Representative parameter perturbations and resulting waveform shifts.

*Supporting figures:*
- **Surrogate validation:** [outputs/uq_summary.png](outputs/uq_summary.png)
  - PCE (degree-3, 56 basis terms) cross-validation and prediction error metrics (optional: appendix or Methods detail).
- **Pressure–flow phase plane – Normal coronary:** [outputs/waveforms_pressure_flow_phase_plane_normal.png](outputs/waveforms_pressure_flow_phase_plane_normal.png)
  - Hysteresis loop (P_c vs. Q) for normal physiology (r=1.5mm); shows pressure-flow decoupling and cycle trajectory with directional arrows.
- **Pressure–flow phase plane – Stenotic coronary:** [outputs/waveforms_pressure_flow_phase_plane_stenosis.png](outputs/waveforms_pressure_flow_phase_plane_stenosis.png)
  - Hysteresis loop for stenosed vessel (r=0.8mm); demonstrates increased impedance and reduced flow reserve.
- **Pressure–flow phase plane – Failure scenario:** [outputs/waveforms_pressure_flow_phase_plane_failure.png](outputs/waveforms_pressure_flow_phase_plane_failure.png)
  - Hysteresis loop entering failure region (r=0.42mm, P_mean=80 mmHg); shows critically depressed flow near threshold.

**Phase 3: Rare-Event Reliability Analysis**

Subset Simulation with bounded Gaussian proposals identified the probability of coronary flow failure (q_mean < 150 mL/min) and the governing failure mechanisms.

*Core figures (use in manuscript):*
- **Failure distribution:** [outputs/rare_event_coronary_flow/q_mean_histogram.png](outputs/rare_event_coronary_flow/q_mean_histogram.png)
  - Last-cycle mean flow distribution from rare-event samples; failure threshold at q_crit = 150 mL/min marked.
- **Mechanism sensitivity (radius):** [outputs/rare_event_coronary_flow/radius_vs_qmean.png](outputs/rare_event_coronary_flow/radius_vs_qmean.png)
  - Stenotic radius (primary failure driver) vs. mean flow; demonstrates failure mechanism.
- **Parameter conditioning on failure:** [outputs/rare_event_parameter_links/prior_vs_failure_distributions.png](outputs/rare_event_parameter_links/prior_vs_failure_distributions.png)
  - Prior vs. conditional-on-failure marginal distributions; reveals parameter shift under failure condition.

*Supporting figures:*
- **Convergence of Pf:** [outputs/rare_event_coronary_flow/pf_convergence.png](outputs/rare_event_coronary_flow/pf_convergence.png)
  - Subset-simulation intermediate-level convergence plot; shows Pf estimation (optional: technical appendix).
- **Sensitivity ranking shift:** [outputs/rare_event_parameter_links/sensitivity_rank_shift.png](outputs/rare_event_parameter_links/sensitivity_rank_shift.png)
  - Input importance ranking changes when conditioned on failure (Spearman rank correlations) (optional: detailed sensitivity appendix).

*Publication-ready composite figures:*
- **Single heartbeat cycle (alternative primary figure):** [outputs/waveforms_comprehensive_single_cycle.png](outputs/waveforms_comprehensive_single_cycle.png)
  - Clean pressure & flow trace with annotated physiological events; use if you prefer a single visual summary.
- **Failure-mechanism overlay:** [outputs/waveforms_failure_mechanism.png](outputs/waveforms_failure_mechanism.png)
  - Cycles triggering low-flow failure under parameter perturbation (alternative to histogram + radius scatter).

**Summary of Recommended Figures for Manuscript**

| Phase | Recommended (main text) | Optional (appendix) |
|-------|-------------------------|---------------------|
| **Phase 1** | deterministic_last3cycles.png | dt_refinement_error_vs_dt.png |
| **Phase 2** | waveforms_uncertainty_bands.png + waveforms_scenario_comparison.png | uq_summary.png, waveforms_pressure_flow_phase_plane_*.png (3 figs) |
| **Phase 3** | q_mean_histogram.png + radius_vs_qmean.png + prior_vs_failure_distributions.png | pf_convergence.png, sensitivity_rank_shift.png |

*Alternative approach:* Use waveforms_comprehensive_single_cycle.png as a standalone Phase 2–3 summary instead of multiple waveform panels.

**Appendix: Supplementary Data & Figures**

Use these for technical appendix, methods validation, or sensitivity deep-dives.

_Sensitivity analysis:_
- [outputs/rare_event_parameter_links/partial_dependence_profiles.png](outputs/rare_event_parameter_links/partial_dependence_profiles.png) — One-dimensional input–output relationships for key parameters.

_Training & surrogate metadata:_
- `outputs/uq_design_metadata.json` — Design point coordinates, fit diagnostics, leave-one-out error.
- `outputs/uq_surrogate_results.json` — PCE coefficients, cross-validation scores, basis function info.
- `outputs/uq_design_samples.npy` — Training design matrix (750 × 5).

_Diagnostic reference:_
- [outputs/baseline_metrics_bar.png](outputs/baseline_metrics_bar.png) — Summary bar chart of baseline and scenario metrics.
- [outputs/solver_demo.png](outputs/solver_demo.png) — Auxiliary solver demonstration figure.

- **Phase 1 (Deterministic):** *"The WK3 solver reproduces the reference waveform (Fig. X). A timestep refinement study confirms numerical convergence at dt=0.002 s, establishing the deterministic baseline used for subsequent uncertainty and reliability analyses."*

- **Phase 2 (Surrogate & UQ):** *"We trained a degree-3 polynomial chaos expansion (56 basis terms) on 750 scaled samples using least-squares regression. The surrogate accurately reproduces coronary model predictions and enables rapid Monte-Carlo propagation of input uncertainties (Fig. X–Y). Uncertainty bands and scenario comparisons identify critical parameter sensitivities."*

- **Phase 3 (Rare-event):** *"Failure is defined as last-cycle mean coronary flow below q_crit = 150 mL/min. Subset Simulation with intermediate thresholds estimated the failure probability, and sensitivity analysis revealed stenotic radius as the dominant failure driver (Fig. X–Y). Parameter conditioning on failure shows systematic shifts in input distributions relative to the prior."*

- **Combined summary:** *"Results span deterministic validation, UQ-enabled surrogate prediction, and rare-event reliability estimation. Key findings include numerical stability, surrogate fidelity, failure probability estimates, and mechanism diagnostics linking stenosis geometry to low-flow failure."*

**Quick Reference: How to Use This Document**

1. **For writing main Results:** Copy figures from the "Recommended (main text)" column above.
2. **For appendix:** Use figures from the "Optional (appendix)" column or Appendix section.
3. **For numerical values:** Extract Pf estimates, confidence intervals, and Spearman ρ values from JSON files and cite in text.
4. **To regenerate:** Re-run `python src/plot_waveforms.py` or `python src/deterministic_benchmark.py` and update links if filenames change.
