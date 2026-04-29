# Phase 3 Architecture

## Goal

Phase 3 turns the validated cardiovascular model into a rare-event reliability study.

The architecture should support three things:

1. A frozen probabilistic model.
2. A rare-event estimator that can be rerun and compared across seeds.
3. A clean reporting layer that turns technical outputs into defensible claims.

---

## Current Code Backbone

The main code already exists in `src/`:

- `src/main.py`
  - command-line entry point
  - run manifest creation
  - output saving
  - plotting of results

- `src/reliability.py`
  - distributions and priors
  - prior sampling
  - likelihood / log-prior helpers
  - Subset Simulation loop
  - sensitivity indices

- `src/failure.py`
  - failure threshold definition
  - limit-state function

- `src/simulation.py`
  - model evaluation for a sample
  - cycle-level outputs

This folder is for the study architecture and documentation around that backbone.

---

## Recommended Phase 3 Layers

### 1. Inputs Layer

Responsibilities:
- store the frozen uncertainty assumptions,
- store the selected failure definition,
- keep the run configuration reproducible,
- record what is considered production vs exploratory.

Possible artifacts:
- `run_notes.md`
- `tables/reference_numbers.md`
- `validation/seed_sweep.md`

### 2. Estimation Layer

Responsibilities:
- sample from the prior,
- run Subset Simulation,
- compute probability estimates,
- store intermediate thresholds and acceptance rates,
- keep the output interpretable.

Existing implementation:
- `src/reliability.py`
- `src/main.py`

### 3. Validation Layer

Responsibilities:
- compare multiple seeds,
- check convergence behavior,
- verify final-level failures are nonzero,
- identify whether the result is stable enough to report.

Recommended outputs:
- convergence plots,
- seed sweep tables,
- short interpretation notes.

### 4. Reporting Layer

Responsibilities:
- convert technical outputs into a thesis statement,
- distinguish locked numbers from exploratory values,
- prepare report-ready sentences,
- prepare slide-ready summaries.

Recommended outputs:
- `report_notes.md`
- `presentation_notes.md`
- `summary_tables.md`

---

## Data Flow

```text
Frozen distributions
    ↓
Sample prior / initialize chains
    ↓
Subset Simulation levels
    ↓
Thresholds + acceptance rates + final failures
    ↓
Probability estimate + sensitivity summary
    ↓
Report / presentation / locked references
```

---

## Recommended File Roles

### `phase3/README.md`
Broad study guidance and the current status of the phase.

### `phase3/architecture.md`
High-level design of the study and how the code fits together.

### `phase3/run_notes.md`
Short log after each important run: what changed, what looked stable, what looked odd.

### `phase3/validation/seed_sweep.md`
Table of repeated seeds and the stability verdict.

### `phase3/tables/reference_numbers.md`
Human-readable version of the locked numbers table.

---

## What Not To Do

- Do not let exploratory smoke tests overwrite the production story.
- Do not mix different failure definitions in one comparison table.
- Do not claim stability without seed variation evidence.
- Do not bury the locked artifact table.
- Do not rename the physical meaning of variables after the report has started.

---

## Immediate Next Build Steps

1. Add `phase3/run_notes.md` and start logging every production run.
2. Add `phase3/validation/seed_sweep.md` for repeated seeds.
3. Add `phase3/tables/reference_numbers.md` with the locked production metrics.
4. Add a small Phase 3 summary script later if you want to auto-build report tables from JSON outputs.
5. Keep the architecture broad until the study questions are fully settled.
