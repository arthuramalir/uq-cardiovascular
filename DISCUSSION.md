% Discussion — Report-ready (LaTeX-compatible Markdown)

\section*{Discussion}

\subsection*{Overview of main findings}
We present three sequential analyses: deterministic validation, surrogate-based uncertainty quantification (UQ), and rare-event reliability estimation. Key quantitative outcomes extracted from the results database are:

- Estimated failure probability: $\widehat{P_f} = 7.435\times10^{-7}$ (see outputs/rare_event_coronary_flow/rare_event_summary.json).
- Last-cycle mean flow statistics: $\overline{Q}_{mean}=137.21\ \mathrm{mL/min}$, $\sigma_{Q}=16.06\ \mathrm{mL/min}$, 5\%--95\% interval $[107.61,\;159.66]\ \mathrm{mL/min}$.
- Rare-event sampling: Subset Simulation used 7 intermediate levels; final level had $n_{final}=2000$ samples with $n_{fail}=1487$ failures at the final threshold (see `rare_event_summary.json`).
- Surrogate configuration: Polynomial chaos expansion (total-degree $p=3$), $n_{design}=750$ training samples, $n_{mc}=10{,}000$ surrogate MC samples; surrogate fit and variance diagnostics are in `outputs/uq_surrogate_results.json`.
- Deterministic solver convergence: estimated order $\approx 1.999$ (consistent with second-order convergence behaviour observed in the timestep refinement study; see `outputs/deterministic_benchmark.json`).

\subsection*{Interpretation and mechanistic insight}
The estimated failure probability is extremely small ($\sim 7.4\times10^{-7}$), indicating that, under the current prior and model assumptions, the model predicts low-flow events are rare. The conditional statistics and sensitivity measures reveal the mechanism:

- The Spearman rank correlations computed on rare-event samples (see `rare_event_summary.json`) identify stenotic radius (`radius_mm`) as a leading positive correlate with mean flow ($\rho_{S}\approx 0.438$, $p\ll 10^{-6}$). This indicates that smaller radius values are strongly associated with lower $Q_{mean}$ and therefore with failure.
- The baseline inlet pressure (`p_mean`) also correlates positively with flow ($\rho_{S}\approx 0.391$), while the parameter `r0` shows a negative correlation (weaker magnitude) consistent with geometric/viscous resistance effects. System compliance is a minor negative correlate in these samples.

Physiologically, these results align with the expectation that stenosis geometry critically controls downstream perfusion: radius reduction nonlinearly increases resistance and reduces mean flow. The surrogate-enabled UQ results (uncertainty bands and scenario analysis) show that under realistic parameter dispersion the model's waveform morphology is preserved, but amplitude and mean-flow scalars shift, which explains why rare low-flow events require atypical combinations of parameters.

\subsection*{Implications for modelling choices and validation}
- Retaining the WK3 deterministic benchmark facilitated reproducible comparison to reference MAT-file data and confirmed the deterministic solver's convergence properties (useful for trust in time-integration). However, the coronary model used for the rare-event analysis employs different state variables and compliance guards (see Methods), so the WK3 role is a replication baseline rather than the final analysis engine.
- The PCE surrogate (degree 3) effectively reduced evaluation cost for Monte Carlo propagation; reported surrogate variance and cross-validation metrics (see `outputs/uq_surrogate_results.json`) support its fidelity for summary metrics (mean and percentiles). Use caution when using the surrogate to represent extreme tail events — surrogate extrapolation beyond the training design can mis-estimate rare tails.

\subsection*{Limitations and assumptions}
- The failure criterion is a single-threshold event ($Q_{mean}<q_{crit}=150\ \mathrm{mL/min}$). This choice is physiologically motivated but binary; alternative continuous health metrics or multiple thresholds could yield complementary insight.
- The rare-event estimate is conditional on the prior distributions used for inputs and on modelling assumptions (e.g., lumped-parameter coronary representation, compliance floor). If priors or structural model choices change, $P_f$ can change substantially.
- The Subset Simulation estimate reported lacks an explicit confidence interval in the exported `rare_event_summary.json`. We therefore recommend computing uncertainty on $\widehat{P_f}$ (bootstrap over seed / replicate Subset Simulation runs, or use Subset Simulation variance estimators) before reporting final numerical uncertainty.

\subsection*{Equations and estimators}
Failure probability (definition):
$$
P_f \,=\, P\big( Q_{mean} < q_{crit} \big) .
$$

In Subset Simulation, with $m$ intermediate levels and conditional probabilities $p_i$, an estimator is
$$
\widehat{P_f} \,=\, \prod_{i=1}^m \widehat{p_i},
$$
where each $\widehat{p_i}$ is estimated from MCMC/conditional sampling at level $i$. See Au and Beck (2001) for variance estimators and level bookkeeping; if you want I can compute the Subset Simulation variance estimate from the run manifests.

Polynomial chaos surrogate representation (total-degree basis):
$$
Y(\boldsymbol{\xi}) \,=\, \sum_{\boldsymbol{\alpha}} c_{\boldsymbol{\alpha}} \Psi_{\boldsymbol{\alpha}}(\boldsymbol{\xi}),
$$
where $\Psi_{\boldsymbol{\alpha}}$ are orthonormal polynomials in the transformed reference variables $\xi$, and coefficients $c_{\alpha}$ were obtained by least-squares on standardized inputs (see `outputs/uq_surrogate_results.json`).

\subsection*{Specific items I could not compute automatically (actionable notes)}
The following items are not available directly from the JSON summaries and will require one of the actions indicated:

1. Confidence interval for $\widehat{P_f}$ (95\% CI): not present in `rare_event_summary.json`. Options:
   - Re-run Subset Simulation multiple times with different random seeds (e.g., 10–30 replicates) and compute empirical CI across runs.
   - Implement the Subset Simulation variance estimator (Au & Beck) from level acceptance rates and correlated-sample corrections; I can add a small script to compute this from `outputs/rare_event_coronary_flow/run_manifest.json` if you want.

2. Tail accuracy of the PCE surrogate for extreme quantiles: surrogate diagnostics report variances and cross-validation but not explicit tail-error estimates. Options:
   - Run targeted validation samples in the important tail region (importance sampling or conditional design) and compute relative error vs high-fidelity model.
   - Use leave-one-out prediction residuals restricted to high-output quantiles to assess extrapolation risk.

3. Exact reproducibility metadata for the final Subset Simulation seeds and proposal scales: these are in run manifests but need aggregation. I can collect and tabulate them into a small table for Methods/appendix.

\subsection*{Focused discussion addressing hypotheses and checklist items}

\subsubsection*{Hypotheses and support}
We evaluated the following implicit hypotheses and report the extent to which each is supported by our analyses:

- H1 — The deterministic WK3 implementation reproduces the reference waveform and provides a numerically converged baseline. Supported: deterministic benchmarks show cycle-to-cycle convergence and an estimated timestep order $\approx 1.999$ (see `outputs/deterministic_benchmark.json`). The last three cycles match the reference waveform visually and in L\infty convergence metrics.

- H2 — A degree-3 PCE surrogate trained on $n=750$ samples reproduces summary metrics with sufficient fidelity for UQ. Partially supported: surrogate variance and cross-validation metrics in `outputs/uq_surrogate_results.json` indicate strong fidelity for bulk statistics (means, percentiles of the outputs), but explicit tail-error diagnostics were not computed — see actionable notes below.

- H3 — The rare-event probability for the chosen failure definition is vanishingly small (model predicts rare low-flow events). Supported (under current priors and modelling assumptions): $\widehat{P_f}=7.435\times10^{-7}$ from Subset Simulation. This estimate should be reported with an uncertainty interval (not present in the summary file) before strong claims are made.

- H4 — Stenotic radius is the dominant mechanistic driver of low-flow failures. Supported: Spearman correlations on rare-event samples show `radius_mm` with the largest positive correlation to $Q_{mean}$ ($\rho_S\approx0.438$, $p\ll 10^{-6}$). Conditional marginals and scatterplots (see `outputs/rare_event_coronary_flow/`) corroborate this mechanism.

\subsubsection*{Comparison with prior research}
Our mechanistic conclusion (radius strongly affects downstream mean flow) aligns qualitatively with established hemodynamic findings: geometric constriction increases resistance and reduces perfusion. Quantitative comparison with published numerical or experimental studies is recommended: assemble 2–3 canonical references in the introduction (e.g. works on stenosis flow resistance and lumped-parameter coronary models) and report whether our predicted sensitivity magnitudes (Spearman ρ values) are comparable. If quantitative discrepancies appear, investigate prior choices (parameter ranges) and model structural differences.

\subsubsection*{Unexpected variables and data issues}
- The inlet pressure (`p_mean`) shows a relatively strong positive correlation with mean flow in both surrogate and rare-event analyses. This is expected physically, but its large effect size suggests careful prior specification for `p_mean` is important; if the prior range is wide, `p_mean` will dominate uncertainty in $Q_{mean}$.
- Compliance exhibited only a weak negative correlation in the current experiments. This may reflect the compliance floor and enforcement in the coronary model (compliance guards reduce sensitivity), or it may indicate that, for the output metric chosen (last-cycle mean flow), geometry and pressure dominate.
- Data-management note: the exported `rare_event_summary.json` lacks Pf uncertainty and full run-manifest aggregation; these limit formal claims about statistical precision.

\subsubsection*{Adequacy of sampling and methods}
- Surrogate training: $n_{design}=750$ and $n_{mc}=10{,}000$ surrogate samples are reasonable for capturing bulk behaviour in a 5-dimensional input space with PCE degree 3 (56 terms). However, tail coverage is typically sparse under standard LHS designs; targeted tail enrichment is recommended if tails are critical.
- Subset Simulation: 2,000 samples per level and observed acceptance rates (levels show decline to ~0.19) are typical; however, MCMC correlation within chains and dependence between samples can inflate variance. For reporting statistical uncertainty in $\widehat{P_f}$, either compute the Subset Simulation variance estimator or run multiple independent replicates and report empirical CI.
- Model numerical stability: RK45 tolerances (rtol=1e-6, atol=1e-8) and compliance floors were used; deterministic convergence tests support chosen solver settings.

\subsubsection*{Reconciliation with other studies and possible differences}
Where numerical studies report higher Pf values or different sensitivity rankings, plausible explanations include (a) different prior distributions or parameter ranges, (b) different failure metrics (e.g., time-below-threshold vs. last-cycle mean), (c) structural model differences (1D/3D CFD vs. lumped coronary approximation), and (d) boundary condition choices. Explicit sensitivity studies that vary priors and failure definitions will help reconcile differences.

\subsubsection*{Conclusions and practical implications}
- The primary scientific takeaway is robust at the mechanistic level: stenosis geometry is the critical control of low-flow failure within the model assumptions. Quantitative claims about absolute risk (Pf) should be presented with uncertainty intervals and caveats about model and prior dependence.
- For translational relevance, emphasize mechanistic diagnostics (radius vs. flow relationships, conditional marginals) rather than the singlepoint Pf estimate; these are more stable across reasonable modelling choices.

\subsubsection*{Actionable recommendations}
1. Compute and report a 95\% CI for $\widehat{P_f}$ (either via replicate Subset Simulation or the variance estimator). I can implement and run this if you approve.
2. Perform targeted surrogate validation in the tail (importance-sampled evaluations) to quantify tail errors before relying on surrogate-derived tail probabilities.
3. Prepare a short comparison paragraph referencing 2–3 literature sources on stenosis–flow sensitivity; I can draft it if you provide or allow me to propose references.

\subsection*{Practical next steps and commands}
Run the canonical rare-event job (example):

```bash
# from repository root
python src/main.py --profile rare_event --out-dir outputs/rare_event_coronary_flow_new --seed 42
```

Bootstrap Pf by repeating the run with different seeds and aggregating `rare_event_summary.json` `pf_estimate` values to form an empirical CI.

If you want, I will:
- implement a small script to compute the Subset Simulation variance/CIs from the run manifests,
- run 10 replicate Subset Simulations and report mean ± 95\% empirical CI for $\widehat{P_f}$, or
- perform targeted high-fidelity evaluations in the surrogate tail region to quantify tail error.

\vspace{1em}
\noindent---

% End of DISCUSSION.md
