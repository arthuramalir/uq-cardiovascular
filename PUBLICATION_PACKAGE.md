# Publication Package (Manuscript-Ready)

## Purpose
Use this file as the master scaffold to convert the class project into a publishable technical manuscript with claim-safe language and artifact-backed evidence.

## Working Title
Risk-Aware Coronary Hemodynamics via Surrogate UQ and Subset Simulation

## One-Paragraph Abstract (Draft)
Deterministic cardiovascular models provide single-point predictions but do not quantify adverse-event risk under patient variability. We present a three-phase computational workflow for risk-aware coronary modeling using a 3-element Windkessel system. Phase 1 validates the RK4 solver against reference waveform data using a reproducible benchmark subset from the PWDB repository; the reported PWDB benchmark achieves 100% pass rate (200/200) with median waveform RMSE 1.83 mmHg. Phase 2 trains a degree-3 Polynomial Chaos Expansion surrogate from 750 Sobol design samples and performs fast uncertainty propagation with 10,000 Monte Carlo evaluations. Phase 3 estimates rare-event probability for the failure event Q_mean < 150 mL/min using Subset Simulation (7 levels, 2000 samples/level), yielding a locked production estimate pf = 7.435e-07. Sensitivity analyses identify vessel radius and mean arterial pressure as dominant rare-event drivers. This workflow provides an evidence-traceable path from model validation to clinically interpretable risk quantification.

## Main Contributions (Use in Intro)
1. End-to-end framework from deterministic validation to rare-event probability estimation.
2. Artifact-locked reproducibility with checksums and traceable numeric references.
3. Efficient rare-event estimation in a low-probability regime without brute-force Monte Carlo.
4. Clinically relevant interpretation of dominant risk drivers in the failure region.

## Claim-Safe Language Rules
- Say "validated on a reproducible 200-case benchmark subset drawn from the 4,374-case PWDB repository."
- Do not say "validated on all 4,374 cases" unless you actually run and report that experiment.
- Label quick/smoke outputs as validation diagnostics, not production results.
- Every numeric claim in text must map to one locked artifact path.

## Manuscript Structure (Recommended)
1. Introduction
2. Methods
3. Phase 1 Validation Results
4. Phase 2 UQ and Sensitivity Results
5. Phase 3 Rare-Event Reliability Results
6. Discussion and Limitations
7. Reproducibility Statement
8. Conclusion

## Methods Section Checklist
- Governing ODE and units.
- RK4 implementation details and time-step controls.
- Dataset extraction protocol from MAT files.
- Validation thresholds and pass/fail logic.
- Surrogate architecture (PCE degree, training sample count).
- Rare-event estimator (Subset Simulation levels, per-level sample count).

## Figures to Include
1. Workflow diagram: validation -> UQ -> rare-event.
2. Phase 1: benchmark metric distributions (RMSE and pressure errors).
3. Phase 2: output uncertainty distributions and sensitivity bars.
4. Phase 3: level thresholds and convergence to pf estimate.
5. Failure-region sensitivity ranking.

## Tables to Include
1. Validation thresholds and pass criteria.
2. Phase 1 benchmark summary (PWDB and Wk3).
3. Phase 2 UQ statistics (mean/std/p5/p95 for each output).
4. Phase 3 rare-event summary (pf, levels, evaluations, top drivers).

## Evidence Map (Artifact -> Claim)
- `outputs/mat_benchmark_summary.json` -> Phase 1 pass rate and validation metrics.
- `outputs/uq_surrogate_results.json` -> Phase 2 UQ statistics and sensitivity coefficients.
- `outputs/rare_event_coronary_flow/rare_event_summary.json` -> Phase 3 pf estimate and rare-event sensitivities.
- `outputs/reference_numbers_table.csv` -> Canonical report values.
- `outputs/analysis_artifact_lock.json` -> Checksum-verified reproducibility.

## Reproducibility Statement (Draft)
All headline results are traceable to locked artifact files and checksum metadata. Numerical values reported in this manuscript are sourced from `outputs/reference_numbers_table.csv` and linked to their generating files via `outputs/analysis_artifact_lock.json`. Reproduction commands and configuration snapshots are provided in repository scripts and output manifests.

## Limitations (Publishable Tone)
- Modeling fidelity: 0D Windkessel abstraction cannot resolve 3D local hemodynamics.
- Input distribution assumptions may omit physiologic correlation structure.
- Rare-event uncertainty quantification can be improved with additional seed sweeps and formal confidence-interval reporting.

## Immediate Next Steps to Submit
1. Add a short `paper/` folder with `manuscript.md` and `figures/` exports.
2. Regenerate all three production artifacts in one clean run and re-check hashes.
3. Freeze final figures with captions that include artifact paths.
4. Run one additional robustness experiment (alternative seed list) and report sensitivity of pf.
5. Final pass for claim-language consistency using the rules above.
