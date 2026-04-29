# FEM II - Steps To Do
## Uncertainty Propagation and Rare Event Analysis in a 0D WK3 Model
Author: Arthur Amalir

## Project Status (Current)
- [x] Deterministic WK3 model implemented and validated
- [x] Numerical solver stability/convergence verified
- [x] Deterministic benchmark pipeline completed
- [ ] Stochastic waveform UQ (output-focused, full Phase 2) not yet implemented
- [x] Rare-event probability estimation pipeline implemented (Subset Simulation + validation scripts)

Current data status:
- [x] MAT benchmark generated for Wk3 and PWDB subsets
- [x] Deterministic benchmark report generated (cycle convergence + dt refinement)
- [x] Rare-event outputs generated (quick, production, live folders)
- [x] Seed-sweep validation report generated for rare-event estimates
- [ ] Rare-event estimate stability across seeds/profiles not yet fully satisfactory
- [ ] Wk3 benchmark pass rate still below target and needs calibration/alignment work

## Core Research Focus
Estimate uncertainty in predicted pressure/flow waveforms and quantify probabilities of clinically adverse outcomes.

Model:
- Governing equation: C(t) dP/dt = (Pa(t) - P)/Rp - P/Rd
- Time-varying compliance: C(t) = C0 * (1 + alpha * sin(omega * t))
- Uncertain inputs: Rp, Rd, C0, alpha
- Primary outputs: P(t), Q(t), FFR, SBP, DBP

## Graduate-Level Workflow

### Phase 1 - Deterministic Foundation (Complete)
Goal: establish trust in the forward solver.

Deliverables:
- [x] validated WK3 deterministic solver
- [x] baseline waveform outputs and benchmark metrics
- [x] documented validation assumptions and limits
- [x] cycle-to-cycle periodic convergence checks
- [x] dt refinement order check (approximately second-order behavior)

### Phase 2 - Output-Focused Uncertainty Quantification
Goal: characterize uncertainty of waveform predictions, not parameter inference.

Step 2.1 Input characterization
- [ ] Set nominal values for Rp, Rd, C0, alpha from validated WK3 setup
- [x] Choose practical distributions framework (normal/lognormal already used in reliability module)
- [ ] Define uncertainty levels (example: 10-30 percent)
- [ ] Decide independence vs correlation assumptions
- [x] Basic physical bounds implemented in sampling logic (refine and document final values)

Step 2.2 Build propagation engine (surrogate-first)
- [ ] Generate design set with Sobol or LHS samples (500-1000)
- [ ] Run deterministic solver on design set
- [ ] Train PCE surrogate for target outputs
- [ ] Validate surrogate on held-out test samples

Step 2.3 Quantify waveform uncertainty
- [ ] Compute mean waveforms E[P(t)] and E[Q(t)]
- [ ] Compute percentile envelopes (5th, 50th, 95th)
- [ ] Compute simultaneous confidence bands over full cycle
- [ ] Perform FPCA/KL-style mode decomposition for waveform shape uncertainty
- [ ] Report phase-specific variance concentration (systole vs diastole)

Step 2.4 Sensitivity over the cycle
- [ ] Compute time-resolved Sobol indices from surrogate
- [ ] Identify dominant parameter by cardiac phase
- [ ] Summarize which parameters shift level vs shape of waveform
- [x] Global rank-based sensitivity (Spearman) implemented for rare-event outputs

Phase 2 outputs:
- [ ] waveform uncertainty figures
- [ ] sensitivity heatmaps
- [ ] summary table for FFR, SBP, DBP distributions

### Phase 3 - Rare Event Reliability Analysis (Subset Simulation)
Goal: estimate tail probabilities of clinically relevant failure events efficiently.

Step 3.1 Define failure modes and limit-state functions
- [x] Select primary event (current implementation): Q_mean < 150 mL/min
- [x] Define limit-state function in code (G = Q_mean - Q_crit)
- [x] Confirm event direction/sign convention (failure when G < 0)
- [ ] Add clinically anchored multi-mode failure set (FFR/SBP/DBP) for final report

Step 3.2 Feasibility check
- [x] Run quick profile and prior MC checks
- [x] Confirm event rarity in current setup (tail event)
- [x] Use p0 = 0.1 in current Subset Simulation setup

Step 3.3 Subset Simulation implementation

- [x] Initialize N samples (quick and production profiles)
- [x] Select worst p0 fraction as seeds
- [x] Run Metropolis-Hastings MCMC from seeds
- [x] Build nested intermediate failure sets F1 superset F2 superset ... superset Fk
- [x] Estimate probability using product of conditional terms:
	P(F) = P(F1) * product_i P(Fi | F(i-1))

Step 3.4 Diagnostics and credibility checks
- [x] Track acceptance rate by level
- [ ] Check chain mixing and autocorrelation with explicit diagnostics plots
- [x] Run repeated SS trials for seed sensitivity
- [x] Compare against brute-force MC on less rare thresholds (intermediate event)
- [ ] Increase MC sample size in intermediate calibration to reduce zero-failure ambiguity

Phase 3 outputs:
- [x] rare-event probability estimates generated
- [x] convergence traces generated
- [ ] uncertainty bounds (confidence intervals / CoV) still to formalize
- [ ] clinical risk statements still to align with FFR/SBP/DBP thresholds

### Phase 3.5 - Wk3 Alignment and Diagnostic Refinement
Goal: improve Wk3 benchmark performance and ensure fairness of validation criteria.

- [x] Parameter-recovery diagnostic script implemented
- [x] Waveform diagnostic visualization script implemented
- [ ] Complete recovery experiment on larger stratified sample (at least 30 cases)
- [ ] Quantify dominant failure modes (phase lag, baseline offset, systolic mismatch)
- [ ] Finalize Wk3-specific threshold policy and justify in report

## Reporting Structure (What to Present)
- [x] Deterministic validation summary (short, foundation only)
- [ ] Output-waveform UQ results (mean/envelopes/modes)
- [ ] Time-resolved sensitivity interpretation (surrogate-based)
- [x] Rare-event probabilities (Q_mean threshold) with caveats
- [ ] Rare-event clinical implications in FFR/SBP/DBP terms
- [ ] Limitations: threshold choice, distribution assumptions, correlation assumptions

## Immediate Next Actions (This Week)
1. Freeze baseline distribution assumptions and publish them in config + report table.
2. Run a larger seed study for Subset Simulation (at least 10 seeds) and compute estimator CoV.
3. Re-run intermediate-event MC with larger N (for example 20k to 50k) to avoid zero-failure artifacts.
4. Execute parameter-recovery and waveform diagnostics on a stratified Wk3 sample and prioritize fixes.
5. Start Phase 2 surrogate dataset generation (Sobol/LHS) for waveform UQ.
6. Define one clinically anchored failure event (FFR/SBP/DBP) in parallel with Q_mean for translation.

## Suggested Next Milestones (2-4 weeks)
- [ ] Milestone A: Robust rare-event estimation package with CI/CoV and reproducibility notebook.
- [ ] Milestone B: Wk3 pass-rate improvement or clear diagnostic explanation with defended thresholds.
- [ ] Milestone C: Phase 2 surrogate-based waveform UQ (mean, quantiles, sensitivity heatmaps).
- [ ] Milestone D: Comparative study (Subset Simulation vs WPI candidate method).

## WPI Comparison Notes (0D Model Context)
Note: WPI can refer to different methods in different fields. Here we treat it as a weighted-probability/importance-style integration family for rare-event estimation.

Potential advantages in a 0D model:
- [x] Easy integration cost: 0D forward solves are cheap, so testing a second estimator is practical.
- [x] Useful cross-check: independent estimator can expose Subset Simulation bias/tuning artifacts.
- [x] Strong for smooth low-dimensional integrals: 0D models often have fewer uncertain inputs than 3D CFD.
- [x] Better interpretability in some formulations (explicit weighted contributions to probability estimate).

Potential disadvantages in a 0D model:
- [ ] Weight degeneracy risk for very rare events (few samples dominate estimate).
- [ ] Proposal/distribution design is sensitive; poor importance density can underperform Subset Simulation.
- [ ] Can be less robust for disconnected or strongly nonlinear failure domains.
- [ ] May require careful variance-reduction tuning to compete in deep-tail regimes (for example Pf smaller than 1e-6).

Practical recommendation:
- [ ] Keep Subset Simulation as primary estimator for the final thesis pipeline.
- [ ] Add one WPI-style comparator as secondary method on the same failure definition and budgets.
- [ ] Compare by: bias proxy, variance/CoV, runtime, implementation complexity, and reproducibility.

## Success Criteria
- [ ] Reproducible workflow from parameter sampling to risk estimate
- [ ] Stable rare-event probability estimate for at least one clinical threshold
- [ ] Clear clinical statement based on probability, not only mean waveform
- [ ] Methods and assumptions documented for report defense

