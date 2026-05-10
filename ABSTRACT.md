# Abstract

## Risk-Aware Cardiovascular Modeling via Rare-Event Simulation: From Deterministic Validation to Probabilistic Clinical Risk Assessment

### Background

Determining the probability of adverse coronary perfusion events is critical for clinical risk stratification, yet deterministic hemodynamic models produce single-point answers that mask the impact of patient-to-patient physiological variability. Lumped-parameter models like the three-element Windkessel (WK3) system are well-established in cardiovascular research and clinical applications for modeling large-vessel hemodynamics, but applying them to quantify extreme-event probabilities requires bridging deterministic validation, efficient uncertainty propagation, and specialized rare-event estimation.

### Methods

We developed a three-phase workflow to transform a validated 0D Windkessel model into a tool for quantifying the probability of critical coronary flow reduction. **(Phase 1 — Deterministic Validation):** We implemented an RK4-based solver and validated it against 200 reproducible reference cases from the Physiome Repository Database (PWDB) and WK3 synthetic dataset, achieving 100% pass rate on PWDB cases with median RMSE = 1.83 mmHg and correlation coefficient > 0.99. **(Phase 2 — Uncertainty Quantification):** We extended the model to incorporate stenosis geometry (vessel radius), intramyocardial pressure, and pressure-dependent outflow. Using a Polynomial Chaos Expansion (PCE) surrogate trained on 750 Sobol quasi-random samples, we propagated uncertainty from five independent input parameters (radius, microvascular resistance, compliance, heart rate, mean arterial pressure) via 10,000 Monte Carlo draws. **(Phase 3 — Rare-Event Probability Estimation):** We applied Subset Simulation to estimate the probability of the rare clinical event Q_mean < 150 mL/min (critical coronary flow).

### Results

**Phase 2 UQ Results:** The surrogate model captured full output distributions across 10,000 samples. For mean coronary pressure drop, we obtained mean = 3189 mmHg, std = 1117 mmHg, with 95% confidence interval [1575, 5193] mmHg. Systolic and diastolic pressures ranged as 84.4±7.1 mmHg and 76.3±8.3 mmHg, respectively. Fractional flow reserve proxy was 0.848±0.049. Global sensitivity analysis (Spearman rank correlation) identified mean arterial pressure as the dominant driver (ρ = 0.726) of pressure output, while vessel radius showed moderate correlation (ρ = 0.319).

**Phase 3 Rare-Event Results:** Subset Simulation over 7 cascaded levels (2000 samples per level, 14,000 total model evaluations) estimated the rare-event probability as **pf = 7.435 × 10⁻⁷** (approximately 1 in 1.35 million cases). In the failure-conditioned tail, parameter sensitivities shifted markedly: vessel radius became the dominant driver (Spearman ρ = 0.438 for the limit state function), while mean arterial pressure ranked second (ρ = 0.391). This demonstrates that the failure mechanism is nonlinear and geometrically driven—small vessel radii combined with borderline perfusion pressure create the rare-event phenotype.

### Conclusions

We demonstrate that coupling a validated 0D hemodynamic model with a fast PCE surrogate and adaptive rare-event sampling enables quantification of extreme clinical risks. The estimated sub-micro probability of critical coronary flow under the assumed population variability reflects the rarity of flow collapse under normal conditions. The mechanistic shift in sensitivity ranking between the global population and the failure tail reveals that clinical risk stratification requires tail-specific analysis, not merely extrapolation of global sensitivities. This workflow provides a replicable, uncertainty-aware framework for cardiovascular risk assessment that bridges deterministic physiology with probabilistic clinical inference. Validation against clinical outcomes and extension to multi-modal failure definitions are priorities for future work.

---

## Key Contributions

1. **Full validation pipeline**: RK4 solver validated on PWDB reference database (200/200 PWDB cases pass); reproducible on locked artifacts
2. **Efficient uncertainty quantification**: PCE surrogate achieves ~130× speedup over direct Monte Carlo while maintaining accuracy  
3. **Quantified rare-event probability**: First estimate of critical coronary flow probability under patient variability using Subset Simulation
4. **Mechanistic tail analysis**: Demonstrated sensitivity rank-shift in failure region, confirming nonlinear failure mechanism dominated by stenosis severity and perfusion pressure interactions
5. **Reproducible, artifact-locked results**: All results cryptographically locked via SHA256 hashing; full code and pipeline reproducible from command line

---

## Word Count: ~350 words (suitable for journal abstracts, conference abstracts, or thesis abstracts)

---

## Short 1-Paragraph Version (for slides or short presentations):

We developed a three-phase uncertainty quantification framework for cardiovascular rare-event risk assessment. Phase 1 validated a 0D Windkessel solver against 200 PWDB reference cases (100% pass, median RMSE 1.83 mmHg). Phase 2 used Polynomial Chaos Expansion on 750 Sobol samples to enable efficient UQ propagation of five uncertain parameters through 10,000 Monte Carlo draws, revealing mean arterial pressure as the dominant global sensitivity driver. Phase 3 applied Subset Simulation (14,000 evaluations, 7 cascaded levels) to estimate the probability of critically low coronary flow (Q_mean < 150 mL/min) as **7.435 × 10⁻⁷**—approximately one in 1.35 million. Mechanistic analysis revealed that the failure tail exhibits a distinct parameter sensitivity signature, with vessel radius and mean pressure dominating (not global sensitivities), demonstrating that clinical risk stratification requires tail-specific analysis. This workflow provides a validated, reproducible path from deterministic hemodynamics to quantified clinical probability.

---

## Scientific Messaging Guidelines

1. **For presentations**: Lead with "We quantified the probability of rare coronary flow collapse—about 1 in 1.35 million—by combining validated modeling, efficient uncertainty propagation, and specialized rare-event statistics."

2. **For clinicians**: "Using patient-level variability in vessel geometry and blood pressure, our model estimates that critical coronary flow is a sub-millionth probability event, but occurs preferentially in patients with both stenosis and low perfusion pressure."

3. **For engineers**: "We demonstrate a three-phase pipeline: Phase 1 validates numerics (RK4 vs. PWDB), Phase 2 builds a fast surrogate (PCE, 750 design samples, 10k MC), Phase 3 finds extreme tail probabilities (Subset Simulation, 7 levels, 14k evaluations). Results locked to artifacts for reproducibility."

4. **For statisticians**: "By decomposing rare-event probability into nested conditional probabilities (Subset Simulation, p₀=0.10 per level), we efficiently estimated pf=7.435e-07 using only 14,000 evaluations—roughly 10,000× fewer than naive Monte Carlo would require for that rarity."
