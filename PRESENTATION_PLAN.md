Final Graduate-Level Presentation Plan
=====================================

Purpose
-------
This is the canonical, graduate-level slide plan for the project. It is concise, data-driven, and engineered for a 20–25 minute technical talk. Use it to produce slides, speaker notes, or prompts to an automated slide tool. All numeric values below are locked production artifacts and should be cited from the `outputs/` folder.

Core production facts to cite (locked artifacts)
- Production tail probability: `outputs/rare_event_coronary_flow/rare_event_summary.json` → pf = 7.435e-07 for `Q_mean < 150 mL/min`.
- Surrogate statistics: `outputs/uq_surrogate_results.json` (Q_mean mean/std/p5-p95 given below).
- Validation: `outputs/mat_benchmark_summary.json` (Phase 1 benchmark metrics).
- Tail analysis & classifier: `outputs/rare_event_parameter_links/analysis_summary.json` and related CSVs.

Timing guidance
- Total talk: 20–25 minutes. Suggested pacing: Intro (2–3m), Methods (6–8m), Results (8–10m), Limitations & Next Steps (2–3m), Q&A.

Slide-by-slide plan (final)
--------------------------------

Slide 1 — Title & One-line Takeaway
- Title: "Risk‑Aware Coronary Modeling: From Validation to 1‑in‑a‑Million Risk Estimates"
- Subtitle: "A physics‑informed 0D coronary core + surrogate UQ + Subset Simulation"
- One-line takeaway (speaker): "We quantify an extreme-tail probability of inadequate coronary flow (pf ≈ 7.4×10⁻⁷) and show geometry-pressure interactions drive failure."

Slide 2 — Clinical Framing & Failure Definition
- Short clinical motivation: why predicting extremely low coronary flow matters for triage and intervention decisions.
- Precise failure definition used in production: `Q_mean < 150 mL/min` (last-cycle mean coronary flow).
- One simple visual: annotated schematic showing coronary inflow / outflow and where Q_mean is computed.

Slide 3 — Project Workflow (high-level diagram)
- Block diagram: Phase1 (Windkessel validation) → Phase2 (PCE surrogate) → Phase3 (Subset Simulation rare-event) → Tail analysis & classifier.
- Annotate which code files implement each block (e.g., `src/core/windkessel.py` (validation), `src/core/coronary_model.py` (production physics), `src/phase3_rare_events/run_production.py` (entry)).

Slide 4 — Production Core: Equations and Key Implementation Notes
- Show exact model equations (compact):
  - Stenosis: \(R_{sten}(r)=G_{sten}\left(\dfrac{r_{ref}}{\max(r,r_{min})}\right)^4,\; R_p=r_{base}+R_{sten}(r)\)
  - Microvascular law: \(R_d(Q)=r_0\left(1+\dfrac{\alpha}{Q+\epsilon}\right)\); implicit relation \(\Delta P=Q R_d(Q)\) solved analytically (quadratic).
  - ODE: \(\dfrac{dP_c}{dt}=(Q_{in}-Q_{out})/C,\; Q_{in}=(P_a(t)-P_c)/R_p\).
- Implementation notes: `C` is a scalar in production; driver waveforms come from `src/core/drivers.py` (period = 60/max(hr,30)). Explain why the Q-dependent R_d introduces collapse behavior.

Slide 5 — Numerical Validation (Phase 1): Purpose & Results
- Short purpose: verify solver correctness and numerical fidelity before UQ.
- Locked metrics: pass rate = 100% on 200 PWDB benchmark cases; median waveform RMSE = 1.83 mmHg; median mean pressure error = 1.1 mmHg. Cite `outputs/mat_benchmark_summary.json`.
- Visual: overlay example waveform (reference vs solver); include small numeric table.

Slide 6 — Surrogate Construction & Validation (Phase 2)
- Design: 750 Sobol samples used to build a PCE surrogate. Summarize how surrogate was validated (holdout or CV).
- Locked result table (from `outputs/uq_surrogate_results.json`):
  - Q_mean (mL/min): mean = 3189, std = 1117, p5–p95 = 1,575–5,193
  - P_sys (mmHg): mean = 84.4, std = 7.1
  - P_dia (mmHg): mean = 76.3, std = 8.3
  - FFR proxy: mean = 0.848, std = 0.049
- Show parity plot and state estimated speedup (~130×) compared to direct Monte Carlo.

Slide 7 — Rare-event Estimation Method (Phase 3): Subset Simulation
- Succinct explanation of Subset Simulation (levels, conditional sampling, MCMC within levels). Include algorithm box, not pseudocode.
- Production settings used: 7 cascaded levels; ~2,000 samples/level (see `run_production.py`); ~14,000 model evaluations total.

Slide 8 — Headline Production Result
- Prominent figure: pf = 7.435 × 10⁻⁷ (locked) for `Q_mean < 150 mL/min`.
- Equivalent phrasing: ~1 in 1.35 million under the assumed priors and model.
- Brief table: failure threshold, levels, total evals, random seed (if locked), artifact path.

Slide 9 — Tail Drivers: Spearman Correlations in Failure Region
- Table / bar chart of Spearman |rho| restricted to failure samples (locked values):
  1. radius_mm: 0.438
  2. p_mean: 0.391
  3. r0: -0.167 (sign indicates direction)
- Compare with global sensitivity ranking (small inset) to show rank shifts.

Slide 10 — Tail Mechanism: Distribution Shifts (compact, exact numbers)
- Compact table (locked):
  - `radius_mm`: prior mean 1.5000 → failure mean 0.4224 (Δ = -1.0776; standardized shift ≈ -4.31σ)
  - `p_mean`: prior mean 94.99 → failure mean 86.64 (Δ = -8.35; shift ≈ -0.83σ)
  - `hr`: prior mean 70.00 → failure mean 61.24 (Δ = -8.76; shift ≈ -0.88σ)
- One-line interpretation: failure tail enriched for extremely small radius and lower perfusion pressure; HR shifts are present but secondary.

Slide 11 — Interpretable Classifier & Interactions
- Classifier metrics (locked): logistic AUC (with interactions) = 0.9644; baseline logistic AUC = 0.9258; AUC gain = +0.0386.
- Top interactions: `radius_mm × p_mean`, `radius_mm × r0` (visualize partial dependence or interaction heatmap).
- Risk-phenotype summary (top decile): cutoff = 0.8829; high-risk decile failure rate = 1.000; overall failure rate in that decile = 0.5407; lift = 1.85.

Slide 12 — Robustness & Sensitivity Checks (summary)
- List of checks done and key outcomes (cite artifacts):
  - Surrogate parity and holdout errors: pass.
  - Prior perturbation (±10% p_mean): pf qualitatively stable (report direction and approximate factor change if available).
  - Subset Simulation sensitivity to MCMC proposal / seed: stable within an order-of-magnitude; report exact rerun values if available.
- Recommend displaying a small table of pf under alternate checks if space allows.

Slide 13 — Modeling Limitations & Caveats (explicit)
- Bullet list for expert audience:
  - Compliance `C` is scalar in current pipeline; C(t) not wired in production.
  - Driver waveform simplification (sinusoidal) — patient waveform variability not fully captured.
  - Structural model uncertainty: 0D simplification vs 3D haemodynamics; tail estimates conditional on chosen model form.
  - Prior choices exert strong influence in extreme tails — quantify if audience asks.

Slide 14 — Reproducibility & Commands (exact)
- Reproduce production run:
```powershell
python src/phase3_rare_events/run_production.py --profile production
```
- Quick verification commands:
```powershell
python -c "from src import CoronaryModelConfig, simulate_coronary_cycle; print('✓ core import OK')"
python -c "import json; print(json.load(open('outputs/rare_event_coronary_flow/rare_event_summary.json'))['pf'])"
```
- Artifact checklist for slides: `outputs/rare_event_coronary_flow/rare_event_summary.json`, `outputs/uq_surrogate_results.json`, `outputs/mat_benchmark_summary.json`, `outputs/rare_event_parameter_links/analysis_summary.json`.

Slide 15 — Conclusions & Next Research Steps
- One-line conclusion: "A physics-informed 0D coronary model capturing Q‑dependent collapse combined with surrogate UQ and Subset Simulation yields an estimated pf ≈ 7.4×10⁻⁷; geometry and pressure interactions dominate failure." 
- Concrete next steps:
  1. Implement optional time-varying compliance `C(t)` and re-evaluate pf.
  2. Calibrate driver waveforms to larger patient cohorts (Wk3/PWDB signals).
  3. Quantify model structural uncertainty via an ensemble of 0D cores.

Appendix / Backup Slides (generate on demand)
- Detailed Subset Simulation algorithm and settings (proposal scales, acceptance rates).
- Full surrogate diagnostics: PCE basis, term sparsity, holdout error distributions.
- Input priors table, parameter bounds, and full sensitivity rankings (global vs tail).

Speaker timing and cues
- Recommended pacing: Intro (Slides 1–3, 3–4 min), Methods (Slides 4–7, 6–8 min), Results (Slides 8–11, 8–10 min), Robustness/Limitations/Next steps (Slides 12–15, 3–4 min). Reserve 3–5 minutes for Q&A.

How to use this file
- This is the final plan: use as a script for slide generation, slide deck editing, or speaker notes. Cite the `outputs/` JSONs on slides that present locked numbers.

End of plan.
