# Phase 3 README: Rare-Event Reliability Analysis

## Purpose

Phase 3 is the reliability layer of the project. The goal is to estimate the probability of clinically adverse flow events using Subset Simulation and to report results in a way that is reproducible, defensible, and easy to explain in class or in the final report.

This phase should be treated as the main scientific result after the deterministic validation and Phase 2 uncertainty characterization.

---

## What Phase 3 Should Answer

- How rare is the event of interest under the frozen uncertainty model?
- Which parameters most influence the event probability?
- How stable is the estimate across random seeds / repeated runs?
- Does the rare-event estimate remain consistent when the intermediate thresholds change?
- Can the result be communicated as a clear risk statement rather than only a technical number?

---

## Current Locked Setup

Use the locked analysis artifacts below as the citation source for the current project state:

- `outputs/analysis_artifact_lock.json`
- `outputs/reference_numbers_table.csv`

Primary locked production result:
- `pf_estimate = 7.435e-07` for the event `Q_mean < 150 mL/min`
- Production profile: 7 levels, 2000 samples per level

Do not mix these locked values with smoke-test or quick validation values in the report or presentation.

---

## Recommended Run Order

### 1. Confirm environment

From the project root in PowerShell:

```powershell
cd "C:\Users\ARTHUR AMALIR\OneDrive\Documents\1.ColumbiaClasses\S2\FEM II\PROJET\CODE"
python --version
python -m pip install -r requirements.txt
```

If PowerShell complains about execution policy for scripts, use a process-local bypass only if needed:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

### 2. Run the Phase 3 production experiment

```powershell
python -u src\main.py --profile production --out-dir rare_event_coronary_flow --seed 123 2>&1 | Tee-Object outputs\phase3_live.log
```

If you want to watch the log in a second terminal:

```powershell
Get-Content outputs\phase3_live.log -Wait
```

### 3. Run a repeatability check

Repeat the same production run with a different seed and compare:

- `pf_estimate`
- number of levels
- acceptance rates by level
- number of failures at the final level
- top sensitivity rankings

Example:

```powershell
python -u src\main.py --profile production --out-dir rare_event_coronary_flow_repeat --seed 321 2>&1 | Tee-Object outputs\phase3_repeat.log
```

### 4. Compare against the locked baseline

Check whether the new run is consistent with the locked result:

- Same failure definition
- Similar order of magnitude for `pf`
- Acceptable acceptance rates
- Similar dominant sensitivities

---

## Expected Outputs

Main outputs are written to `outputs/rare_event_coronary_flow/`.

Typical files:

- `rare_event_summary.json`
- `rare_event_samples.csv`
- `run_manifest.json`
- `q_mean_histogram.png`
- `pf_convergence.png`
- `radius_vs_qmean.png`

A good run should also leave a live log file in `outputs/phase3_live.log`.

---

## What to Check After the Run

### Basic sanity checks

- The script exits with code 0.
- The summary JSON exists and is readable.
- The final `pf_estimate` is in the expected rare-event range.
- Acceptance rates stay in a reasonable MCMC range.
- The final-level failure count is nonzero.

### Scientific checks

- The failure definition is explicit and unchanged.
- The probability estimate is not reported without uncertainty discussion.
- Seed variation does not change the conclusion dramatically.
- Sensitivity ranking matches the physical intuition of the model.

### Reporting checks

- Every number used in slides or report matches the locked table.
- Quick/smoke values are not mixed with production values.
- The summary wording explains what is estimated, what assumptions were frozen, and what the limitations are.

---

## How to Read the Results

Use the summary file as the main source of truth.

Interpretation guide:

- `pf_estimate`: estimated probability of the rare event
- `n_levels`: how many Subset Simulation layers were needed
- `levels[*].threshold`: intermediate thresholds used to reach the rare region
- `levels[*].acceptance_rate`: MCMC acceptance by level
- `q_mean_stats`: flow distribution under the final sample set
- `sensitivity`: rank-based importance of parameters

If `pf_estimate` is extremely small, that is not automatically a problem. The key questions are whether the estimate is stable, whether the algorithm reached the failure region, and whether the diagnostics look credible.

---

## Phase 3 Deliverables

Minimum deliverables for Phase 3:

1. A stable rare-event estimate with a clear failure definition.
2. A short table of seed-sweep results.
3. A sentence explaining what the estimate means clinically.
4. One figure showing convergence or final distribution.
5. A clear distinction between production results and exploratory validation results.

Optional but useful:

- A confidence interval or coefficient of variation for the estimate.
- A second failure mode for comparison.
- A short comparison against the Phase 2 surrogate-based results.

---

## Suggested Writing Template for the Report

You can summarize Phase 3 in one paragraph like this:

> Phase 3 used Subset Simulation to estimate the probability of a rare adverse flow event under the frozen uncertainty model. The production run reached the failure region in seven levels with 2000 samples per level and yielded a rare-event estimate of order 10^-7 for the primary failure definition Q_mean < 150 mL/min. Sensitivity analysis showed that lumen radius and mean pressure were the dominant drivers of the event probability.

Replace the exact wording only if the locked artifact table changes.

---

## Suggested Presentation Message

Keep the slide message simple:

- Phase 2 explains uncertainty structure.
- Phase 3 converts that uncertainty into quantified tail risk.
- The result is a probability statement, not just a waveform band.

---

## Common Pitfalls

- Mixing exploratory smoke runs with the production result.
- Using inconsistent failure definitions across files.
- Reporting `output_0`, `output_1`, etc. without mapping them to physical variables.
- Claiming FFR significance if the FFR proxy is not yet physically validated.
- Forgetting to mention the frozen distribution assumptions.

---

## Next Actions

1. Run the production Phase 3 experiment and save the live log.
2. Run one repeat seed to check stability.
3. Extract the final summary table for the report.
4. Update the presentation only from locked artifacts.
5. Write the Phase 3 paragraph in the report with the exact production numbers.

---

## Short Checklist

- [ ] Production run completed
- [ ] Repeat run completed
- [ ] Summary JSON verified
- [ ] Convergence plot saved
- [ ] Sensitivity ranking extracted
- [ ] Locked numbers copied into report/presentation
- [ ] Phase 3 paragraph drafted
