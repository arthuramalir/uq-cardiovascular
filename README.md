# Uncertainty quantification for a 0D three-element Windkessel model

How much does the simulated pressure waveform vary when proximal resistance, distal resistance and compliance are uncertain? The public pilot solves the pressure-driven WK3 equation directly with RK4 for 32 parameter draws. It uses the synthetic periodic arterial pressure driver, independent Gaussian perturbations (relative standard deviations 15%, 15%, 20%), the solver's parameter bounds, and seed 7. Configuration is in `config/experiment_config.json`.

From the repository root:

```sh
python -m pip install numpy==2.0.2 matplotlib==3.10.1
python src/wk3_pilot.py
```

![Median capacitor pressure and pointwise 5th–95th percentile envelope over the final simulated cycle](outputs/wk3_pilot.png)

The shaded interval describes variation among these 32 simulated waveforms at each time point. Its width depends on the assumed input distributions.

## Earlier coronary modelling and rare-event experiments

This repository implements a three-phase workflow to move from deterministic coronary modeling to probabilistic clinical risk estimation.

- Phase 1: Deterministic validation of the RK4 Windkessel solver against waveform references.
- Phase 2: Surrogate-based uncertainty quantification (UQ) using Polynomial Chaos Expansion (PCE).
- Phase 3: Rare-event probability estimation using Subset Simulation.

## Problem Statement

Deterministic cardiovascular simulations produce a single answer for one parameter set. Clinical risk questions require probabilities under patient variability. This project estimates:

$$p_f = \mathbb{P}(Q_{mean} < 150\,\mathrm{mL/min})$$

under uncertain inputs 
`radius_mm`, `r0`, `compliance`, `hr`, and `p_mean`.

## Locked Headline Results

- Rare-event estimate (production): `pf_estimate = 7.435e-07` (about 1 in 1.35 million).
- Subset Simulation setup: 7 levels, 2000 samples/level.
- Phase 1 PWDB benchmark (tested subset): 200/200 pass, median RMSE 1.83 mmHg.

Authoritative references for all reported numbers:

- `outputs/reference_numbers_table.csv`
- `outputs/analysis_artifact_lock.json`
- `outputs/rare_event_coronary_flow/rare_event_summary.json`
- `outputs/mat_benchmark_summary.json`
- `outputs/uq_surrogate_results.json`

## Repository Layout

- `src/benchmark_mat_dataset.py`: Phase 1 validation pipeline on MAT references (PWDB and Wk3).
- `src/windkessel_solver.py`: core 3-element Windkessel ODE and RK4 integrator.
- `src/main.py`: Phase 2 and Phase 3 production orchestration.
- `src/validation_pass.py`: reproducibility and quality-gate checks for rare-event outputs.
- `config/experiment_config.json`: experiment configuration.
- `outputs/`: locked and intermediate artifacts.

## Reproducibility (Minimal Publishable Run)

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Phase 1 validation benchmark (same protocol used in reportable summary):

```bash
python src/benchmark_mat_dataset.py \
	--dataset-dir dataset_simulatedpressurenbloodflows \
	--subset-per-dataset 200 \
	--seed 7 \
	--out-dir outputs
```

3. Optional reliability validation pass (seed-sweep + calibration checks):

```bash
python src/validation_pass.py --profile quick --out-dir outputs/rare_event_validation
```

4. Phase 3 production run:

```bash
python src/main.py --profile=rare_event_coronary_flow
```

## Reporting Rules (Important)

- Do not report quick/smoke values as final production numbers.
- If slide/report text conflicts with `outputs/reference_numbers_table.csv`, update the text.
- Phrase Phase 1 claims precisely:
	- Correct: validated on a reproducible 200-case subset drawn from the 4,374-case PWDB repository.
	- Avoid: implying all 4,374 PWDB cases were numerically benchmarked in the reported run.

## Methods Summary

- Governing ODE:

$$ C(t)\frac{dP(t)}{dt} = \frac{P_a(t)-P(t)}{R_p} - \frac{P(t)}{R_d} $$

- Numerical integration: 4th-order Runge-Kutta (RK4).
- Surrogate model: PCE (degree 3) trained from 750 Sobol samples.
- UQ propagation: 10,000 Monte Carlo draws on the surrogate.
- Rare-event estimator: Subset Simulation with chained conditional probabilities.

## Citation Guidance

For class report and presentation, cite artifacts directly:

- Validation: `outputs/mat_benchmark_summary.json`
- UQ: `outputs/uq_surrogate_results.json`
- Rare-event: `outputs/rare_event_coronary_flow/rare_event_summary.json`
- Hash lock: `outputs/analysis_artifact_lock.json`

## Project Architecture (concise)

A short architecture overview is included here so the repository is self-contained for reviewers.

- Start at `src/core/coronary_model.py` — the core 0D coronary model and helper functions.
- `src/simulation.py` runs `simulate_coronary_cycle()` (forward solver returning `t, pc, q_out, ...`).
- Phase pipelines:
	- `src/phase1_validation/` — deterministic validation and benchmark scripts.
	- `src/phase2_uncertainty/` — design-of-experiments, surrogate training (PCE), and UQ propagation.
	- `src/phase3_rare_events/` — Subset Simulation production pipeline for rare-event probability estimation.
- `src/diagnostics/` contains analysis helpers used for debugging and plotting.

Quick commands:

```bash
# Install deps
pip install -r requirements.txt

# Run a minimal validation
python src/phase1_validation/benchmark_mat_dataset.py --subset-per-dataset 200 --out-dir outputs

# Run a quick demo
python src/demos/run_smoke_sim.py
```

If you need the full architecture notes, they are archived locally in the project backup (not pushed).
