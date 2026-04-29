# Phase 3: Rare-Event Reliability Study

## Purpose

This folder is the working home for Phase 3 of the project: estimating rare-event probabilities and turning the model uncertainty into a clinically interpretable risk statement.

Phase 3 should stay broad at first. The goal is not to force a single thesis too early, but to keep the study centered on:

- a clear failure definition,
- a frozen uncertainty model,
- a reproducible rare-event estimation workflow,
- and a defensible report of stability, sensitivity, and limitations.

---

## Current Status

The project already contains a working Phase 3 engine in `src/main.py` and `src/reliability.py`.

That means this folder is not the solver itself. It is the study workspace for:

- run planning,
- result interpretation,
- report writing,
- presentation support,
- and any future Phase 3 refinements.

---

## Locked Reference Results

For the current project state, use the locked artifacts below as the citation source:

- `outputs/analysis_artifact_lock.json`
- `outputs/reference_numbers_table.csv`

Locked production result:
- `pf_estimate = 7.435e-07`
- failure definition: `Q_mean < 150 mL/min`
- production configuration: 7 levels, 2000 samples per level

Do not mix locked production values with smoke tests or exploratory validation values.

---

## What Phase 3 Should Help You Study

Keep the study broad enough to support both the report and the presentation:

1. **Failure definition**
   - What exactly counts as failure?
   - Is it only `Q_mean < 150 mL/min`, or do you also want one or two clinical alternatives later?

2. **Stability**
   - Does the probability estimate stay stable when the seed changes?
   - Do acceptance rates remain reasonable?
   - Do the final-level failure counts make sense?

3. **Sensitivity**
   - Which parameters actually drive the tail event?
   - Are the results physically plausible?

4. **Interpretation**
   - What does the number mean clinically?
   - Is it a deep-tail event or a moderate-risk event?
   - How should it be explained in one sentence to a non-specialist?

5. **Reporting**
   - What number belongs in the report?
   - What number belongs in the slide deck?
   - What belongs only in internal notes?

---

## Recommended Folder Structure

Use this folder as a lightweight study workspace.

```text
phase3/
├── README.md
├── architecture.md
├── run_notes.md
├── report_notes.md
├── presentation_notes.md
├── validation/
│   ├── seed_sweep.md
│   └── convergence.md
└── tables/
    └── reference_numbers.md
```

Only create the extra files when you need them. The point is to keep the study organized, not to create paperwork.

---

## How Phase 3 Fits the Existing Code

Current implementation points:

- `src/main.py` runs the production rare-event experiment.
- `src/reliability.py` contains distributions, sampling, and Subset Simulation logic.
- `src/failure.py` defines the limit-state function.
- `src/simulation.py` evaluates the model.

This folder should document the study around those files, not duplicate their code.

---

## Suggested Run Order

### 1. Confirm environment

Run from the project root in PowerShell:

```powershell
cd "C:\Users\ARTHUR AMALIR\OneDrive\Documents\1.ColumbiaClasses\S2\FEM II\PROJET\CODE"
python --version
python -m pip install -r requirements.txt
```

### 2. Run the production experiment

```powershell
python -u src\main.py --profile production --out-dir rare_event_coronary_flow --seed 123 2>&1 | Tee-Object outputs\phase3_live.log
```

### 3. Watch the log in a second terminal

```powershell
Get-Content outputs\phase3_live.log -Wait
```

### 4. Compare with the locked baseline

Check the new run against the locked reference numbers table before writing any report text.

---

## What To Record in This Folder

Once you start running Phase 3 repeatedly, store your reasoning here:

- why you chose the failure threshold,
- why the result is stable or unstable,
- what parameters dominate the result,
- which plots you trust,
- which artifacts should be cited in the report,
- and what should be left out.

---

## Broad Study Questions

These are the questions your Phase 3 study should keep open until the evidence closes them:

- Is the production rare-event estimate stable enough to defend?
- Does the model show physically plausible sensitivity structure?
- Does the event remain rare across reasonable seeds and profiles?
- Are any alternative failure thresholds worth adding later?
- Can the result be summarized in one clinically readable sentence?

---

## Practical Guidance

- Keep the study centered on one primary failure event first.
- Treat validation runs as support, not the headline.
- Do not overwrite the locked numbers without a clear reason.
- Distinguish exploratory runs from production runs in every note.
- When in doubt, store the uncertainty, not just the answer.

---

## Next Steps

1. Add a short `run_notes.md` after each major Phase 3 run.
2. Add a `validation/seed_sweep.md` note when you repeat seeds.
3. Add a `tables/reference_numbers.md` file if you want a human-readable copy of the locked metrics.
4. Use `architecture.md` to define the study layout before expanding the code.
5. Keep the report and presentation tied to the locked production artifacts.
