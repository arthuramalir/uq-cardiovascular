## Conditional Mechanism Analysis: Linking Rare Events to Initial Parameters

We defined two populations to isolate tail mechanisms: (i) the prior/UQ population (all design samples), and (ii) the failure population from the final subset level with q_mean_ml_min < 150.0.

Distribution-shift analysis (prior vs failure) was quantified using mean/median shifts, standardized mean shift, and two-sample KS statistics (see `parameter_distribution_shift.csv`). This identifies parameters enriched in failure states.

To compare global and tail behavior, we contrasted global Q_mean sensitivity from UQ with failure-conditional sensitivity from subset simulation (see `sensitivity_rank_comparison.csv`). Rank-shift highlights variables whose importance increases inside the failure region.

We then fit an interpretable logistic classifier for I(Q_mean < 150.0) using surrogate samples, including interaction terms radius_mm x p_mean and radius_mm x r0. Odds ratios are reported in `logistic_odds_ratios.csv`. Model discrimination was AUC=0.964 (base model AUC=0.926, interaction gain=0.039).

Partial dependence profiles for radius_mm, p_mean, and r0 (`partial_dependence_profiles.csv`) provide a direct param-to-failure map.

Finally, we defined a practical risk phenotype as the top decile of predicted failure risk (`risk_phenotype_region.json`). In this region, observed failure rate was 1.000 versus overall 0.541 (risk lift=1.85). This converts statistical findings into a clinically interpretable high-risk input regime.
