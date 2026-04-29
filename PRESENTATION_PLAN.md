# In-Class Presentation Plan for Gemini Slide Generation

This document provides a series of one-at-a-time prompts for Gemini to generate a complete, data-driven slide deck for a 15-20 minute academic presentation.

**Instructions for Presenter:**
1.  Use the "One-Slide-at-a-Time Workflow" below.
2.  Prepend the "Project Context" to every prompt to ensure Gemini has the necessary domain knowledge.
3.  The "Mathematical Context" section is for your reference, not for a slide.
4.  All numerical results in the prompts are from locked, reproducible artifacts.

---

## Project Context To Prepend To Every Gemini Prompt

Use this short project context at the top of every single-slide prompt so Gemini understands the domain before generating the slide:

Project: Risk-Aware Cardiovascular Modeling via Rare Event Simulation. We model a coronary Windkessel system with uncertain inputs Rp, Rd, C0, HR, and P_mean. Phase 1 benchmarked the RK4 solver on a reproducible 200-case subset drawn from the 4,374-case PWDB repository (plus Wk3 comparator cases). Phase 2 is complete and produced a PCE surrogate-based UQ workflow using 750 Sobol design samples. Phase 3 is complete and includes a locked production rare-event result from subset simulation. A follow-on tail-mechanism analysis links rare events back to initial parameters, showing a distinct failure region and a more interpretable risk phenotype. The main rare-event headline is pf = 7.435e-07 for Q_mean < 150 mL/min. Locked references are outputs/reference_numbers_table.csv, outputs/analysis_artifact_lock.json, outputs/mat_benchmark_summary.json, outputs/uq_surrogate_results.json, outputs/rare_event_coronary_flow/rare_event_summary.json, and outputs/rare_event_parameter_links/analysis_summary.json. The presentation should sound like an engineering and clinical risk story, not a generic machine learning talk.

---

## One-Slide-at-a-Time Workflow

Use Gemini in sequence. Paste only one prompt at a time.

1.  Generate Slide 1 only.
2.  Review and edit.
3.  Then generate Slide 2 only.
4.  Continue until the final slide.

**Instruction to append to every prompt:**
`Generate only this one slide. Do not generate any other slide.`

---

## Reorganized Slide-by-Slide Gemini Prompts

### Slide 1: Title and Positioning
**Prompt for Gemini:**
Create one clean academic title slide for a cardiovascular modeling presentation.
-   **Title:** Risk-Aware Coronary Modeling: UQ plus Rare-Event Reliability
-   **Subtitle:** From Deterministic Waveforms to Probability of Adverse Flow
-   **Author/Affiliation:** [Your Name/Affiliation]
-   **Visuals:** Include small status badges showing "Phase 1: Validated", "Phase 2: Complete", "Phase 3: Complete". Use a polished medical-engineering look with a white background, restrained blue-gray accents, and no decorative clutter.

---

### Slide 2: The Clinical Question & Research Gap
**Prompt for Gemini:**
Create one comparison slide that explains why a single point estimate is not enough for clinical risk assessment.
-   **Left Side (Traditional Output):** Show a representative image of a single best-fit pressure waveform. Label it "Deterministic Result: One Answer."
-   **Right Side (Risk-Aware Output):** Show a probability distribution curve for an output like coronary flow (Q_mean), with the tail region highlighted. Label it "Probabilistic Result: A Range of Possibilities."
-   **Central Question:** Prominently display the core clinical question: **What is the probability of adverse coronary flow? (P(Q_mean < 150 mL/min))**
-   **Takeaway:** Add a concluding sentence: "Answering this requires moving from single answers to quantified uncertainty and risk."

---

### Slide 3: State of the Art & Our Approach
**Prompt for Gemini:**
Create one "State of the Art" slide that positions our project.
-   **Structure:** Use three columns or boxes.
-   **Column 1 (Deterministic Models):**
    -   *What it's good for:* Simulating physiology for a known set of parameters.
    -   *What it misses:* The impact of patient-to-patient variability and input uncertainty.
-   **Column 2 (Standard UQ - Monte Carlo):**
    -   *What it's good for:* Quantifying output distributions if the model is fast.
    -   *What it misses:* Impractically slow for complex models and cannot find rare events.
-   **Column 3 (Our Approach - Surrogate + Reliability):**
    -   *What it's good for:* Fast UQ (via PCE surrogate) combined with efficient rare-event estimation (via Subset Simulation).
    -   *What it provides:* Full output distributions, sensitivity analysis, AND the probability of extreme, low-likelihood events.
-   **Takeaway:** "Our work combines fast surrogate UQ with advanced reliability methods to deliver clinically relevant risk probabilities."

---

### Slide 4: Project Overview: A Three-Phase Journey
**Prompt for Gemini:**
Create one slide that explains the three project phases clearly.
-   **Phase 1: Deterministic Validation.**
    -   *What:* Validated our RK4 Windkessel solver on a reproducible 200-case benchmark subset drawn from the 4,374-case PWDB repository.
    -   *Why:* To prove the model is numerically correct before adding uncertainty.
-   **Phase 2: Surrogate-Based UQ.**
    -   *What:* Built a fast Polynomial Chaos Expansion (PCE) surrogate from 750 Sobol design samples.
    -   *Why:* To enable large-scale uncertainty propagation and sensitivity analysis without running the slow solver thousands of times.
-   **Phase 3: Rare-Event Reliability Analysis.**
    -   *What:* Used Subset Simulation to efficiently calculate the probability of an extreme clinical event.
    -   *Why:* To find the "needle in the haystack" and answer the core clinical risk question.
-   **Takeaway:** "The project logically progressed from validation → uncertainty propagation → risk estimation."

---

### Slide 5: The Model: Architecture & Mathematics
**Prompt for Gemini:**
Create one slide detailing the model architecture and governing equation.
-   **Diagram:** Show a simple block diagram with these layers:
    1.  **Physics Core:** 3-Element Windkessel Model
    2.  **Numerical Solver:** RK4 Integrator
    3.  **Statistical Layers:** PCE Surrogate → Subset Simulation
-   **Governing Equation:** Display the core ODE clearly:
    $$ C(t)\frac{dP(t)}{dt} = \frac{P_a(t)-P(t)}{R_p} - \frac{P(t)}{R_d} $$
-   **Inputs & Outputs:**
    -   *Uncertain Inputs:* Show a list: `p_mean`, `radius_mm`, `r0`, `c0`, `hr`.
    -   *Outputs of Interest:* Show a list: `Q_mean`, `P_sys`, `P_dia`, `FFR_proxy`.
-   **Caption:** "A layered architecture linking physics, numerics, and statistical analysis."

---

### Slide 6: Phase 1 Results: Rock-Solid Validation
**Prompt for Gemini:**
Create one validation results slide showing Phase 1 success.
-   **Headline:** "Solver Validated Against PWDB Database with 100% Pass Rate."
-   **Summary Table:** Show these key metrics from the validation run against 200 PWDB cases:
    | Metric | Value |
    |---|---|
    | Pass Rate | 100% (200/200 cases) |
    | Median Waveform RMSE | 1.83 mmHg |
    | Median Mean Pressure Error | 1.1 mmHg |
-   **Interpretation:** "Conclusion: The solver is numerically correct and provides a reliable foundation for uncertainty analysis."
-   **Footer:** "Cite: `outputs/mat_benchmark_summary.json`. Full PWDB dataset contains 4,374 reference cases."
-   **Footer:** "Cite: `outputs/mat_benchmark_summary.json`. Reported benchmark uses 200 reproducible PWDB cases sampled from the 4,374-case repository."

---

### Slide 7: Phase 2 Results: UQ & Sensitivity
**Prompt for Gemini:**
Create one clean, data-driven results slide for Phase 2 with a 2-column layout, using these ACTUAL locked numbers from `outputs/uq_surrogate_results.json`.
-   **Left Column — Output Distributions:**
    -   Show a compact table:
        | Output | Mean | Std | p5–p95 Range |
        |---|---|---|---|
        | Q_mean (mL/min) | 3189 | 1117 | 1,575–5,193 |
        | P_sys (mmHg) | 84.4 | 7.1 | 73.4–96.5 |
        | P_dia (mmHg) | 76.3 | 8.3 | 62.9–90.0 |
        | FFR proxy | 0.848 | 0.049 | 0.760–0.917 |
-   **Right Column — Key Conclusions & Sensitivity:**
    -   Use 3 bullets for conclusions:
        1.  **Surrogate is Efficient & Accurate:** Achieved ≈130x speedup vs. direct Monte Carlo, enabling large-scale UQ.
        2.  **Mean Pressure Dominates:** `p_mean` is the top sensitivity driver for flow and pressure.
        3.  **FFR is Geometry-Driven:** `radius_mm` and `r0` are the top drivers for the FFR proxy.
-   **Footer:** "Cite: `outputs/uq_surrogate_results.json`. All numbers are locked production values."

---

### Slide 8: Phase 3 Results: The Rare-Event Headline
**Prompt for Gemini:**
Create one data-driven slide for the Phase 3 rare-event results, using ONLY these locked production numbers from `outputs/rare_event_coronary_flow/rare_event_summary.json`.
-   **HEADLINE RESULT (make this visually dominant):**
    -   **Probability of Adverse Flow (pf) = 7.435 × 10⁻⁷**
    -   (Equivalent to 1 in 1.35 million)
    -   *Failure event: Mean Coronary Flow (Q_mean) < 150 mL/min*
-   **Method & Efficiency:**
    -   *Method:* Subset Simulation with 7 cascaded levels.
    -   *Efficiency:* 14,000 total model evaluations to find a 1-in-a-million event.
-   **Rare-Event Drivers (Spearman Correlation in the failure region):**
    -   Create a simple ranked list:
        1.  **Vessel Radius** (ρ = +0.438): Geometry is the #1 driver of failure.
        2.  **Mean Arterial Pressure** (ρ = +0.391): Perfusion pressure is #2.
        3.  **Downstream Resistance** (ρ = -0.167): Load is a minor factor.
-   **Footer:** "Cite: `outputs/rare_event_coronary_flow/rare_event_summary.json`. All numbers are locked, reproducible production results."

---

### Slide 9: Interpretation & Clinical Relevance
**Prompt for Gemini:**
Create one interpretation slide that translates the results into plain language.
-   **Structure:** Use three key takeaway bullets.
-   **Takeaway 1: Rarity Confirmed.**
    -   "The model predicts that critically low coronary flow is a sub-micro probability event under the assumed patient population variability, confirming its rarity."
-   **Takeaway 2: Drivers Identified.**
    -   "In the rare instances where failure occurs, it is overwhelmingly driven by vessel geometry (small radius) and low systemic blood pressure, not heart rate or compliance. A tail-mechanism analysis also shows that the failure region is not identical to the global sensitivity picture."
-   **Takeaway 3: A Risk-Aware Workflow.**
    -   "This workflow provides a quantitative, model-based tool to stratify risk and understand the 'why' behind potential failure modes."
-   **Caution:** Add a small, subtle footer: "Note: This is a model-based risk estimate under the stated parameter distributions."

---

### Slide 10: Tail Mechanism: Linking Rare Events to Inputs
**Prompt for Gemini:**
Create exactly one academic slide (16:9) from the data below. Assume you have zero memory of prior prompts.

Project context (self-contained):
This slide is from a presentation titled "Risk-Aware Cardiovascular Modeling via Rare Event Simulation." The model predicts coronary flow under uncertain inputs and defines failure as Q_mean < 150 mL/min. A production Subset Simulation run estimated pf = 7.435e-07. This slide is specifically about tail mechanism: how the rare-event population differs from the global population and which inputs dominate inside the failure tail.

Slide goal:
Explain that the failure tail is a distinct regime with shifted parameter distributions, shifted sensitivity ranking, and strong interaction effects in an interpretable classifier.

Use this exact slide title:
"Tail Mechanism: Linking Rare Events to Inputs"

Use a 3-panel layout with concise text and data callouts.

Panel A (left): Population Shift (Prior vs Failure)
- Include a compact table with these exact values:
    - radius_mm: prior mean 1.5000 -> failure mean 0.4224 (delta -1.0775; standardized shift -4.31 sigma)
    - p_mean: prior mean 94.99 -> failure mean 86.64 (delta -8.36; standardized shift -0.83 sigma)
    - hr: prior mean 70.00 -> failure mean 61.24 (delta -8.76; standardized shift -0.88 sigma)
- Add one sentence: "Failure samples are strongly enriched for small vessel radius and lower perfusion pressure."

Panel B (middle): Rank Shift (Global vs Tail)
- Show this before/after ranking comparison for Q_mean sensitivity (Spearman |rho|):
    - Global top driver: p_mean (|rho| = 0.726, rank 1)
    - Tail top driver: radius_mm (|rho| = 0.438, rank 1)
    - radius_mm rank shift: 3 -> 1
- Include this interpretation line verbatim:
    "What matters globally is not always what matters in the tail."

Panel C (right): Interpretable Tail-Risk Classifier
- Report classifier metrics exactly:
    - Logistic AUC with interactions: 0.9644
    - Baseline logistic AUC (no interactions): 0.9258
    - AUC gain from interactions: +0.0386
- Highlight top interaction terms:
    - radius_mm x p_mean
    - radius_mm x r0
- Risk phenotype result (top decile predicted risk):
    - probability cutoff: 0.8829
    - high-risk failure rate: 1.000
    - overall failure rate: 0.5407
    - lift: 1.85

Design/style constraints:
- Academic, clean, high-information visual style.
- White background; restrained blue-gray palette; minimal clutter.
- Keep all text readable from classroom distance.
- Prefer one small table + two compact comparison graphics/callouts.

Speaker-note line at bottom (single sentence):
"Tail analysis shows a regime change: geometry and geometry-pressure interactions become dominant in the failure region."

Footer citation (small text):
"Sources: outputs/rare_event_parameter_links/analysis_summary.json; parameter_distribution_shift.csv; sensitivity_rank_comparison.csv; logistic_odds_ratios.csv; risk_phenotype_region.json"

Generate only this one slide. Do not generate any other slide.

---

### Slide 11: Credibility & Reproducibility
**Prompt for Gemini:**
Create one slide on credibility and reproducibility.
-   **Headline:** "All Results are Locked and Reproducible."
-   **Column 1: Credibility.**
    -   *Validation:* Model validated on a reproducible 200-case benchmark subset drawn from the 4,374-case PWDB repository.
    -   *Artifact Locking:* All key results (UQ stats, pf estimate) are tied to checksummed files (`analysis_artifact_lock.json`).
    -   *Human-Readable Metrics:* Key numbers are stored in a simple table (`reference_numbers_table.csv`).
-   **Column 2: Reproducibility.**
    -   Show a simplified command to re-run the analysis:
        ```bash
        # 1. Reproduce the Phase 1 benchmark summary
        python src/benchmark_mat_dataset.py --dataset-dir dataset_simulatedpressurenbloodflows --subset-per-dataset 200 --seed 7 --out-dir outputs

        # 2. Optional reliability validation pass (quality gates)
        python src/validation_pass.py --profile quick --out-dir outputs/rare_event_validation
        
        # 3. Run the full reliability analysis
        python src/main.py --profile=rare_event_coronary_flow
        ```
-   **Takeaway:** "This framework ensures that all claims are evidence-backed and can be independently verified."

---

### Slide 12: Limitations & Future Work
**Prompt for Gemini:**
Create one slide discussing limitations and future work. Use a neutral, honest tone.
-   **Column 1: Current Limitations.**
    -   **Input Assumptions:** Assumes independent, uniform/normal parameter distributions. Real-world correlations are not yet modeled.
    -   **Model Fidelity:** The 0D Windkessel model simplifies complex 3D hemodynamics.
    -   **Uncertainty on pf:** The confidence interval on the `pf` estimate is still being formalized.
-   **Column 2: Future Work.**
    -   **Correlated Inputs:** Incorporate correlated parameter distributions from clinical data.
    -   **Waveform-Level UQ:** Extend UQ from scalar outputs (like Q_mean) to the entire pressure/flow waveform.
    -   **Clinical Validation:** Compare model-based risk predictions with actual patient outcomes.

---

### Slide 13: Conclusion & Thank You
**Prompt for Gemini:**
Create one polished closing slide.
-   **Core Conclusion (single, powerful sentence):**
    -   "We successfully transformed a deterministic cardiovascular model into a risk-aware tool, capable of quantifying the probability of rare, adverse clinical events."
-   **Visuals:** Add a simple "Thank You" and "Questions?"
-   **Contact Info:** [Your Name], [Your Email/Website]

---

## Mathematical Context (For Presenter's Notes, Not a Slide)

This section describes the precise mathematical models, numerical schemes, and statistical estimators used in Phases 1–3.

### Phase 1 — Deterministic model & numerical validation

- Governing ODE (3-element Windkessel with time-varying compliance):
  $$ C(t)\frac{dP(t)}{dt} = \frac{P_a(t)-P(t)}{R_p} - \frac{P(t)}{R_d} $$
- Numerical integration: 4th-order Runge–Kutta (RK4).
- Validation metrics: Root-mean-square error (RMSE) and absolute errors on summary statistics, reported in `outputs/mat_benchmark_summary.json`.

### Phase 2 — Surrogate construction and uncertainty propagation

- Surrogate: Polynomial Chaos Expansion (PCE) of degree 3.
  $$ Y \approx \hat Y(X) = \sum_{\alpha\in\mathcal{A}} c_{\alpha}\,\Psi_{\alpha}(X) $$
- Design: 750 samples from a Sobol low-discrepancy sequence.
- UQ: 10,000 Monte Carlo draws on the fast PCE surrogate to compute statistics.
- Sensitivity: Spearman rank correlations, reported in `outputs/uq_surrogate_results.json`.

### Phase 3 — Rare-event estimation via Subset Simulation

- Failure event: $F=\{x:\,Q_{\mathrm{mean}}(x) < 150\ \mathrm{mL/min}\}$.
- Estimator: $\hat p_f = \prod_{j=1}^m \hat p_j$, where $\hat p_j$ are conditional probabilities from 7 cascaded simulation levels.
- Results: Final estimate $\hat p_f$ and level-by-level data are in `outputs/rare_event_coronary_flow/rare_event_summary.json`.

---

## Final Consistency Checklist

- No quick or smoke numbers presented as final.
- Rare-event headline matches locked table exactly.
- Validation statements are evidence-backed.
- Slide density is low and readable at classroom distance.
- Main deck stays within 15-20 minutes.

