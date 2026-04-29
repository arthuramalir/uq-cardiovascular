# Failure Mode Discovery and Uncertainty-Driven Evaluation in Complex Dynamical Systems

## Abstract
This is a short note on failure mode discovery in complex dynamical systems.
Complex dynamical systems often appear well behaved under nominal operating conditions, while hiding sharply localized failure modes in the tails of the input distribution. 
This note reframes an existing study of a Windkessel cardiovascular model as a general methodology for uncertainty propagation, surrogate evaluation, and rare-event discovery in nonlinear dynamic models. 
The broader lesson is not domain-specific: if the goal is failure mode discovery, the most important quantities are not only accuracy and fit, but stability under distribution shift, sensitivity re-ordering in the tail, and the ability to search efficiently in regions that standard sampling rarely visits.

## 1. Introduction
Many modeling studies emphasize point prediction, but many scientific and engineering questions are closer to the opposite problem: where does the model break? what part of parameter space controls that breakdown? How can we detect it before brute-force simulation becomes infeasibly expensive? This note treats uncertainty propagation as a discovery problem rather than a forecasting problem. The objective is not only to estimate nominal outputs, but to identify low-probability regions where the system transitions into a failure state cheaply

The project summarized here uses a nonlinear dynamical system (WK3) as a testbed for that question. The core contribution is methodological: We define an input uncertainty model, learn a surrogate for fast exploration, and then refine sampling around rare-event regions to expose failure mechanisms. This framing is directly relevant to computational science, machine learning evaluation, and any setting where the critical behavior is concentrated in a small subset of the input space and where computational cost is a serious limitation.

## 2. System as a Testbed
The underlying model is a 0D Windkessel-like dynamical system, which is used to simulate the finer branches of arterial trees quickly and accurately. Its value in this context is not its realism (although WK3 models have wide applications in medical research and industry) but the combination of nonlinear response, parameter coupling, and computable outputs that make it suitable for studying failure discovery under uncertainty.

Because the system is compact, it supports repeated sampling, surrogate construction, and targeted rare-event search without hiding the methodological issues behind an expensive simulator. That makes it a useful stand-in for many complex systems in which one wants to learn how a model behaves under perturbation, shift, and tail exploration.

## 3. Experimental Design Pipeline
The experimental design follows four steps.

First, input uncertainty is represented as a stochastic parameter space over the model parameters. The goal is not to assign a single best value, but to define a plausible population over which system behavior may vary.

Second, the system is sampled using a low-discrepancy (Sobol sequencing) design for broad coverage, together with Monte Carlo evaluation of the surrogate for large-scale uncertainty propagation. In the locked analysis, 750 Sobol design samples were used to train a degree-3 Polynomial Chaos Expansion surrogate, followed by 10,000 surrogate-driven Monte Carlo draws for output statistics.

Third, the surrogate is evaluated not only on average accuracy, but on its usefulness for exploration: whether it preserves output variance, whether it remains stable under shifted inputs, and whether it supports ranking of influential parameters. In other words, the main question is not whether the surrogate matches the simulator at a single point, but whether it supports trustworthy reasoning over a distribution.

Fourth, the surrogate is coupled to a rare-event search procedure. This creates a two-stage workflow: wide coverage of nominal behavior, followed by targeted refinement where the output approaches a failure boundary.

## 4. Failure Mode Definition
Failure is defined as threshold crossing in output space rather than as a generic model error. In the project analyzed here, the failure event is a low-output tail region, but the conceptual choice is broader: a failure mode is any region where the system enters an operationally unacceptable regime.

This definition matters because naive sampling is structurally weak in the tail. If failure occupies a tiny fraction of the admissible input space, direct Monte Carlo will spend most evaluations in uninformative regions. That is acceptable for estimating central moments, but inefficient for discovering the boundary of a rare event or for learning which parameters control the transition into failure.

The analysis also showed that the failure region can differ sharply from the global behavior of the model. Inputs that dominate average response are not necessarily the same inputs that dominate the tail, which is precisely why failure mode discovery requires a dedicated tail analysis.

## 5. Rare-Event Estimation Strategy
Rare-event estimation was handled with subset simulation, which can be viewed as iterative refinement toward informative regions of parameter space. Rather than attempting to sample the failure event directly, the method progressively concentrates samples closer to the rare region by passing through a sequence of intermediate thresholds.

Conceptually, this is a form of adaptive dataset "reweighting:. Early samples provide broad coverage; later samples are enriched for the part of the input space that matters most for the failure boundary. This makes the procedure far more effective than uniform brute-force search when the failure region is small.

In the locked production run, the event was rare enough that the final estimate was on the order of 10^{-7}, which is exactly the regime where iterative rare-event methods matter. The point is not the specific number alone, but the fact that the workflow can resolve such a small probability without requiring infeasible brute-force evaluation counts.

## 6. Key Insights
- A small subset of parameter space dominates the failure regime, even when global output behavior appears smoother and more diffuse.
- Naive Monte Carlo is efficient for averages but inefficient for discovering rare regions, especially when the event probability is extremely small.
- Surrogate modeling is valuable not just because it is faster, but because it enables structured exploration, sensitivity ranking, and tail-focused evaluation.
- Sensitivity structure can change under distribution shift: the inputs that matter globally can be different from the inputs that matter in the failure region.
- Interactions matter. In the follow-on tail analysis, a logistic failure classifier with interaction terms materially improved discrimination, with AUC rising from 0.926 to 0.964, indicating that the failure boundary is shaped by coupled effects rather than only by main effects.

## 7. Generalization
Although the original project comes from a dynamical systems setting, the methodology generalizes directly to other complex systems. Any model with uncertain inputs, a measurable output, and a rare failure region can use the same pipeline: define the stochastic input space, train a fast surrogate, evaluate stability under shift, and apply targeted rare-event search.

This maps naturally to machine learning systems as well. Input uncertainty corresponds to dataset design; surrogate evaluation corresponds to fast approximate scoring or learned emulation; failure mode discovery corresponds to identifying adversarial, out-of-distribution, or high-loss regions; and subset simulation corresponds to active, targeted sampling of informative regimes. In that sense, the method is not specific to physics-based simulation. It is a general framework for robustness testing and failure discovery in any high-dimensional system where the tail matters more than the mean.

## 8. Connection to LLMs
The direct link to LLM research is that both problems are about how a system behaves under structured uncertainty and how to efficiently find the regimes where it fails.
In an LLM setting, the "input space" becomes prompts, documents, annotations, preference data, etc...; the "output space" becomes model behavior, task success, safety, calibration, alignment quality, etc... The same experimental logic applies: We want to define a data distribution, measure how model behavior changes under shift, and identify the small regions of the data space that produce disproportionate failure rates.

From this perspective, the framework could be relevant to data-centric LLM work in four ways. First, it studies dataset design by treating sampling as a controlled way to cover the space of behaviors the model may encounter. Second, it studies failure-mode discovery by searching for rare regions where the system crosses a threshold, analogous to harmful outputs and faulty/incomplete reasoning. Third, it studies evaluation under distribution shift, which is central to understanding whether a model or dataset remains robust outside the nominal regime. Fourth, it uses surrogate models and targeted refinement as a practical way to search large spaces efficiently, which is closely aligned with iterative dataset curation, red-teaming, and active evaluation for frontier LLMs.


## Conclusion
The main lesson of the project is methodological rather than domain-specific. When the objective is uncertainty-driven evaluation of a complex dynamical system, the critical outputs are not only nominal statistics, but the structure of the rare-event tail, the stability of the surrogate under shift, and the sensitivity re-ordering that appears once one conditions on failure. This makes failure mode discovery a critical scientific objective.