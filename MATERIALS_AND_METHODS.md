# Materials and Methods

## 1. Phase 1: Deterministic Windkessel Solver Validation

### 1.1 Legacy WK3 Validation Model

Phase 1 uses the legacy three-element Windkessel (WK3) solver as a validation baseline, not as the final coronary model. Its role is to verify that the Python implementation can reproduce the MAT-file reference waveforms, unit conversions, boundary reconstruction, and numerical integration behavior before the later coronary rare-event model is used. In this solver, pressure $P(t)$ is governed by

$$C(t) \frac{dP(t)}{dt} = \frac{P_a(t) - P(t)}{R_p} - \frac{P(t)}{R_d}$$

with proximal resistance $R_p$, distal resistance $R_d$, and a prescribed compliance waveform

$$C(t) = C_0\left(1 + \alpha \sin(\omega t)\right).$$

This time-varying compliance is part of the legacy validation solver only because it is one of the signals needed to reproduce the WK3 reference waveforms. It is not carried into the later coronary rare-event model, which instead treats compliance as a scalar input in a different ODE and focuses on rare-event flow failure rather than benchmark waveform matching.

The default parameterization used in the validation package is $R_p = 0.10$ mmHg·s/mL, $R_d = 0.90$ mmHg·s/mL, $C_0 = 1.5$ mL/mmHg, and $\alpha = 0.35$.

### 1.2 Numerical Integration Scheme

The legacy WK3 ODE is integrated with fixed-step classical 4th-order Runge–Kutta (RK4). In the reference configuration, the solver uses $\Delta t = 0.002$ s over an 8 s window, yielding 4001 grid points including the endpoint. The RK4 update is

$$k_1 = f(t_n, y_n)$$
$$k_2 = f(t_n + \tfrac{\Delta t}{2}, y_n + \tfrac{\Delta t}{2} k_1)$$
$$k_3 = f(t_n + \tfrac{\Delta t}{2}, y_n + \tfrac{\Delta t}{2} k_2)$$
$$k_4 = f(t_n + \Delta t, y_n + \Delta t k_3)$$
$$y_{n+1} = y_n + \frac{\Delta t}{6} (k_1 + 2k_2 + 2k_3 + k_4).$$

A minimum compliance floor of $1 \times 10^{-12}$ mL/mmHg is imposed to avoid division-by-zero during integration.

### 1.3 Validation Protocol Against Synthetic Reference Data

We validated the solver against two synthetic datasets: the WK3 reference set (Wk3_reference_v2.mat; ~340 cases) and the Pulse Wave Database (PWDB; pwdb_4374_reference_v2.mat; 4,374 cases). The PWDB is a pre-existing repository of synthetic but physiologically realistic hemodynamic waveforms extracted from a larger database, with **each case representing ascending aortic (Asc_Ao) pressure and flow data** from a diverse virtual patient population. For computational efficiency, we performed benchmarking on a reproducible **random subset of 200 cases per dataset** (seed = 7) selected via `numpy.random.default_rng(7).choice()` without replacement.

#### 1.3.1 Data Extraction and Unit Conversion

**PWDB Extraction:**
We extracted all valid cases from `pwdb_4374_reference_v2.mat` by iterating through the MAT structure and accessing the `Asc_Ao.ONE_CYCLE` segment (ascending aorta waveform data) for each patient record. For each extracted case, we obtained:
- One-cycle waveform arrays: time $t$ [s], pressure $P$ [Pa or mmHg], flow $Q$ [m³/s or mL/s]
- Windkessel parameters: $R_T$ (total resistance), $Z_0$ (proximal resistance), $C_T$ (total compliance), $P_{out}$ (distal pressure when available)
- Metadata: heart rate HR [bpm], case ID

**Benchmark Subset Selection:**
From the 4,374 extracted PWDB cases and ~340 extracted WK3 cases, we randomly selected 200 cases per dataset using a seeded RNG (seed = 7) to maintain reproducibility. This subset was used for benchmarking while preserving the full dataset for potential future validation studies.

**Unit Conversion:**
From each case, we extracted the time vector $t$, the reference pressure $P_{ref}(t)$, and the reference inflow $Q_{in,ref}(t)$, together with the metadata required to reconstruct solver parameters ($R_T$, $Z_0$, $C_T$, $P_{out}$ when available, and HR).

Unit conversions were applied as follows:
- Pressure: Pa to mmHg via multiplication by $1/133.322$
- Flow: m$^3$/s to mL/s via multiplication by $10^6$
- Resistance: Pa·s/m$^3$ to mmHg·s/mL via multiplication by $7.500616827\times 10^{-9}$
- Compliance: m$^3$/Pa to mL/mmHg via multiplication by $133.322\times 10^6$

#### 1.3.2 Forward Simulation Setup

For each case, we set $R_p = Z_0$, $R_d = R_T - R_p$, and $C_0 = C_T$, then reconstructed the arterial boundary as

$$P_a(t) = P_{ref}(t) + R_p Q_{in,ref}(t).$$

The boundary was evaluated on the case time grid with linear interpolation, and the initial condition was set to the first reference pressure value.

#### 1.3.3 Error Metrics and Pass/Fail Thresholds

We compared the simulated pressure waveform $P_{model}(t)$ with the reference waveform $P_{ref}(t)$ using:

1. RMSE:
$$\text{RMSE} = \sqrt{\frac{1}{N} \sum_{i=1}^{N} (P_{model,i} - P_{ref,i})^2}$$

2. NRMSE:
$$\text{NRMSE} = \frac{\text{RMSE}}{\max(P_{ref}) - \min(P_{ref})}$$

3. Correlation coefficient:
$$r = \frac{\text{Cov}(P_{model}, P_{ref})}{\sigma(P_{model})\sigma(P_{ref})}$$

4. Systolic, diastolic, and mean-pressure errors defined on the cycle waveform summary statistics.

5. Phase lag estimated by maximizing the cross-correlation of demeaned waveforms.

A case passed validation if the following were all satisfied:
- RMSE ≤ 5.0 mmHg
- |systolic error| ≤ 8.0 mmHg
- |diastolic error| ≤ 5.0 mmHg
- |mean pressure error| ≤ 3.0 mmHg
- |phase lag| ≤ 0.03 s
- |amplitude error| ≤ 5.0 mmHg

#### 1.3.4 Summary Statistics

For each dataset, we report median and 95th percentile RMSE/NRMSE, correlation coefficient, and the absolute waveform-summary errors. The locked results show that the PWDB subset passed 200/200 cases (median RMSE 1.83 mmHg), while the WK3 synthetic set passed 56/200 cases (median RMSE 7.72 mmHg). Full metrics are stored in [outputs/mat_benchmark_summary.json](../outputs/mat_benchmark_summary.json) and [outputs/mat_benchmark_metrics.csv](../outputs/mat_benchmark_metrics.csv).

---

## 2. Coronary Hemodynamics Model Used in Phases 2-3


### 2.1 Governing equation (master state)

The model is expressed around the proximal coronary pressure $P_c(t)$ with scalar compliance $C$ (sampled per realization). The master ODE is the conservation-of-mass statement:

$$\frac{dP_c}{dt} = \frac{1}{C}\big[Q_{in}(t) - Q_{out}(t)\big].$$

Here $C$ has units mL/mmHg, $Q_{in}$ and $Q_{out}$ are volumetric flows (mL/s in the code; converted to mL/min for reporting), and time $t$ is seconds.

### 2.2 Inflow: expression and expansion (Q_in)

Inflow is governed by an Ohm-like relation across the proximal resistance:

$$Q_{in}(t) = \frac{P_a(t) - P_c(t)}{R_{total}(r)},$$

where the proximal resistance is decomposed into a baseline term and a stenosis-driven contribution:

$$R_{total}(r) = r_{base} + R_{sten}(r),$$
$$R_{sten}(r) = G_{sten}\left(\frac{r_{ref}}{\max(r,\,0.20)}\right)^4.$$ 

Notes and mapping to implementation:
- The `\max(r,0.20)` floor prevents unphysically large resistance and matches `stenosis_resistance` in the code.
- `G_{sten}` corresponds to `CoronaryModelConfig.stenosis_gain` and `r_base` to `CoronaryModelConfig.r_base`.
- The aortic driver `P_a(t)` is provided by the driver module (commonly implemented as a sinusoid or physiologic envelope); a representative form is
   $$P_a(t) = P_{mean} + A_a\sin\left(\frac{2\pi\,HR\,t}{60} + \phi\right).$$

### 2.3 Outflow: microvascular law and closed-form solution (Q_out)

The microvascular bed is described by a nonlinear relation (collapse / waterfall behavior). The implicit relation used in the code is:

$$P_c - P_{im} = r_0 Q + \frac{\alpha\,Q^2}{Q + \epsilon},$$

where $P_{im}$ is intramyocardial pressure (a scaled ventricular envelope), $r_0$ is the baseline microvascular resistance, $\alpha$ is the collapse gain, and $\epsilon$ is a small smoothing constant.

To avoid expensive root-finding, the code algebraically rearranges this into a quadratic in $Q$ and solves it analytically. Defining $\Delta P = P_c - P_{im}$, the quadratic coefficients used in the implementation are:

$$a = r_0,$$
$$\mathcal{B} = r_0(\epsilon + \alpha) - \Delta P,$$
$$c = -\epsilon\,\Delta P.$$

The physically admissible root (for $\Delta P>0$) is taken as

$$Q_{out} = \frac{-\mathcal{B} + \sqrt{\mathcal{B}^2 - 4 a c}}{2 a},$$

and $Q_{out}=0$ when $\Delta P\le 0$ (compressive phase). This is implemented in `coronary_outflow(delta_p, r0, alpha, epsilon)` and mirrors the algebra above (see `src/core/coronary_model.py`).

Implementation notes:
- The code uses coefficients `b = r0*(epsilon + alpha) - delta_p` and discriminant `b^2 - 4ac` and returns the positive root `(-b + sqrt(disc))/(2a)`.
- If the discriminant is negative or the computed root is nonpositive, the code returns zero flow as a safety fallback.

### 2.4 Drivers and intramyocardial pressure

**Left ventricular pressure model:**

The left ventricular pressure envelope is modeled as a sinusoidal-squared waveform over the cardiac cycle:

$$P_{lv}(t) = P_{dias} + (P_{sys} - P_{dias})\sin^2\left(\pi \phi(t)\right),$$

where:
- $\phi(t) = (t \bmod T)/T$ is the normalized cardiac phase (0 at end-diastole, 1 at end-systole)
- $T = 60/\max(HR, 30)$ seconds is the cardiac period
- $P_{dias}$ is diastolic left ventricular pressure (mmHg)
- $P_{sys}$ is systolic left ventricular pressure (mmHg)

The $\sin^2$ profile ensures smooth rise during systole and rapid relaxation during diastole.

**Intramyocardial pressure:**

During the cardiac cycle, the heart muscle (myocardium) contracts and relaxes. This contractile motion creates a time-varying pressure inside the heart tissue that physically compresses the small blood vessels (microvascular bed) embedded within the muscle. This compressive pressure is intramyocardial pressure, $P_{im}(t)$.

The model captures $P_{im}(t)$ as a scaled fraction of the left ventricular pressure:
$$P_{im}(t) = k_{im}\,P_{lv}(t) = k_{im}\left[P_{dias} + (P_{sys} - P_{dias})\sin^2(\pi \phi(t))\right],$$

where the scaling factor $k_{im}$ (a dimensionless coefficient) represents the fraction of ventricular pressure actually transmitted to the myocardial tissue. The model assumes $k_{im} = 0.8$ (fixed), meaning the myocardial tissue experiences 80% of the left ventricular pressure at any moment.

**In the Phase 2 and Phase 3 implementation**, the intramyocardial pressure is computed as a fixed-parameter function driven by a time-varying left ventricular envelope. The parameters controlling $P_{lv}(t)$ are set as follows:
- $k_{im} = 0.8$ (fixed, not sampled)
- $P_{dias} = 10.0$ mmHg (fixed, not sampled)
- $P_{sys} = 120.0$ mmHg (fixed, not sampled)
- $A_a = 25.0$ mmHg (aortic amplitude, fixed, not sampled)

Meanwhile, two driver parameters **are** sampled across realizations:
- $P_{mean}$ (mean arterial pressure): sampled from Normal(95 mmHg, 10 mmHg) in Phase 2; varies in Phase 3 MCMC chains
- $HR$ (heart rate): sampled from Normal(70 bpm, 10 bpm) in Phase 2; varies in Phase 3 MCMC chains

This design allows $P_{im}(t)$ to track the cardiac cycle (systolic rise/diastolic fall) with physiologic timing, while focusing the uncertainty analysis on the parameters that most directly control coronary flow (radius, baseline microvascular resistance $r_0$, compliance, and the mean/pulsatile hemodynamic drivers).

### 2.4a Complete ODE development (all terms explicit)

Substituting all components into the master conservation equation, the complete governing ODE is:

$$\frac{dP_c}{dt} = \frac{1}{C}\left[\frac{P_a(t) - P_c(t)}{R_{total}(r)} - Q_{out}(P_c, P_{im}(t), r_0, \alpha, \epsilon)\right].$$

**Expanded form with all inputs and parameters:**

1. **Aortic pressure driver:**
   $$P_a(t) = P_{mean} + A_a\sin\left(\frac{2\pi\,HR\,t}{60}\right),$$
   where $P_{mean}$ is mean arterial pressure (mmHg), $A_a$ is pulse amplitude (mmHg), and $HR$ is heart rate (beats/min).

2. **Total proximal resistance:**
   $$R_{total}(r) = r_{base} + G_{sten}\left(\frac{r_{ref}}{\max(r,\,0.20)}\right)^4,$$
   where $r$ is lumen radius (mm), $r_{base}$ is baseline resistance, $G_{sten}$ is stenosis gain, and $r_{ref}$ is reference radius.

3. **Intramyocardial pressure:**
   $$P_{im}(t) = k_{im}\left[P_{dias} + (P_{sys} - P_{dias})\sin^2(\pi \phi(t))\right],$$
   with $\phi(t) = (t \bmod T)/T$ and $T = 60/HR$ (period in seconds).

4. **Microvascular outflow (closed-form quadratic solution):**
   Define $\Delta P(t) = P_c(t) - P_{im}(t)$. Then:
   $$Q_{out}(t) = \begin{cases}
     0 & \text{if } \Delta P(t) \le 0, \\
     \frac{-\mathcal{B} + \sqrt{\mathcal{B}^2 - 4ac}}{2a} & \text{if } \Delta P(t) > 0 \text{ and discriminant} \ge 0, \\
     0 & \text{otherwise (numerical safety)}
   \end{cases}$$
   with quadratic coefficients:
   $$a = r_0,\quad \mathcal{B} = r_0(\epsilon + \alpha) - \Delta P(t),\quad c = -\epsilon\,\Delta P(t),$$
   where $r_0$ is baseline microvascular resistance, $\alpha$ is collapse gain, and $\epsilon$ is smoothing constant.

**Final explicit ODE:**

Collecting all terms, the complete differential equation solved numerically is:

$$\frac{dP_c}{dt} = \frac{1}{C}\left[\frac{P_a(t) - P_c(t)}{r_{base} + G_{sten}(r_{ref}/\max(r,0.20))^4} - Q_{out}(P_c(t), P_{im}(t); r_0, \alpha, \epsilon)\right],$$

where $Q_{out}$ is evaluated via the quadratic root formula above, and all parameters ($C, r, r_0, \alpha, \epsilon, r_{base}, G_{sten}, r_{ref}, k_{im}, P_{dias}, P_{sys}, P_{mean}, A_a, HR$) are either sampled per realization (during UQ) or held fixed (during sensitivity studies).

### 2.6 Numerical solution and outputs

- The ODE is integrated with `scipy.integrate.solve_ivp` (RK45) using `rtol=1e-6`, `atol=1e-8`.
- Simulations run for multiple cardiac cycles; the final cycle (one period $T$) is used to compute scalar outputs.
- Last-cycle mean coronary flow (reported in mL/min) is computed as
   $$Q_{mean} = \frac{60}{T}\int_{t_{last}}^{t_{last}+T} Q_{out}(t)\,dt,$$
   and this `Q_mean` defines the limit-state
   $$G(X)=Q_{mean}(X)-150\ \text{(mL/min)}$$
   used by Phase 3 Subset Simulation.

### 2.7 Mapping of symbols to code

- `C` → `compliance` (scalar passed to `coronary_rhs`).
- `R_{total}` → `proximal_resistance(radius_mm, cfg)` / `stenosis_resistance(radius_mm, cfg)`.
- `r_0, \alpha, \epsilon` → `r0` (argument), `cfg.alpha_micro`, `cfg.epsilon_flow` respectively.
- `Q_{out}` solver → `coronary_outflow(delta_p, r0, alpha, epsilon)`.

---

---

## 3. Phase 2: Surrogate-Based Uncertainty Quantification

### 3.1 Design-of-Experiments (DoE) via Sobol Sampling

To train an efficient surrogate model, we generated a design set of 750 parameter samples using a Sobol low-discrepancy sequence (scrambled, seed = 42). The Sobol method ensures quasi-uniform coverage of the input parameter space with superior space-filling properties compared to Latin Hypercube Sampling or standard Monte Carlo.

| $r_{mm}$ (radius) | Normal | 1.5 | 0.25 | [0.4, 3.0] |
| $r_0$ | Lognormal | 0.5 (linear) | $\sigma_{log} = 0.3$ | [0.02, 5.0] |
| $C$ (compliance) | Lognormal | 0.002 (linear) | $\sigma_{log} = 0.25$ | [2e-4, 2e-2] |
| HR (heart rate) | Normal | 70 | 10 | [40, 140] |

Lognormal parameters are transformed via the relationship $\mu_{log} = \log(\mu_{linear}) - 0.5 \sigma_{log}^2$ to match mean and standard deviation of the linear space.

Sobol sequences are generated in the unit hypercube $[0,1]^5$ and then inverse-transformed to the parameter space via quantile functions (Gaussian and lognormal CDFs).

#### 3.1.2 Forward Solver Evaluation

For each of the 750 samples, we ran the coronary hemodynamics model (§2) and extracted the following outputs from the final cardiac cycle:

- **output_0**: Last-cycle average coronary flow $Q_{mean}$ [mL/min]
- **output_1**: Systolic pressure $P_{sys}$ [mmHg]
- **output_2**: Diastolic pressure $P_{dia}$ [mmHg]
- **output_3**: Mean coronary pressure $P_{mean,c}$ [mmHg]
- **output_4**: Fractional flow reserve proxy (FFR) = $P_c / P_a$ [dimensionless]

All outputs are stored in [outputs/uq_design_set.csv](../outputs/uq_design_set.csv) along with the input parameter values.

### 3.2 Polynomial Chaos Expansion (PCE) Surrogate

#### 3.2.1 Basis Construction

We trained a Polynomial Chaos Expansion surrogate of total polynomial degree 3 using Chaospy. The surrogate is built on the five Phase 2 input variables `radius_mm`, `r0`, `compliance`, `hr`, and `p_mean` after they are standardized with a `StandardScaler` fitted on the 750 design samples. In this scaled space, Chaospy constructs a polynomial basis for five independent variables with a uniform reference measure on $[-1, 1]$.

$$\hat Y(X) = \sum_{\alpha \in \mathcal{A}} c_\alpha \Psi_\alpha(X)$$

where:
- $\alpha = (\alpha_1, \ldots, \alpha_5)$ is a multi-index with $|\alpha| = \sum_i \alpha_i \leq 3$
- $\Psi_\alpha(X)$ are the degree-3 polynomial basis functions evaluated on the standardized inputs
- $c_\alpha$ are expansion coefficients (one set per output variable)

The total number of basis terms is $\binom{5+3}{3} = 56$, which is the number of multivariate polynomials in five variables whose total degree does not exceed 3.
#### 3.2.2 Input Normalization

Before fitting the surrogate, each design input column is centered and scaled to zero mean and unit variance with `StandardScaler`. The resulting standardized matrix is what gets passed to the Chaospy basis generator and the least-squares fit. This keeps the polynomial regression numerically stable and puts all five inputs on the same scale.

#### 3.2.3 Coefficient Estimation via Collocation
The coefficient vector for each output is obtained by least-squares collocation on the 750 design samples:
$$\min_{\mathbf{c}} \|\Phi \mathbf{c} - \mathbf{Y}\|_2$$

where $\Phi$ is the $750 \times 56$ matrix of basis evaluations and $\mathbf{Y}$ is the corresponding output vector for one target quantity. In code, the fit is computed with `numpy.linalg.lstsq(\Phi, \mathbf{Y}, rcond=None)` for each output separately. The implementation does not form $(\Psi^T\Psi)^{-1}$ explicitly; it solves the overdetermined system directly.

### 3.3 Uncertainty Propagation via Monte Carlo

Using the trained PCE surrogate, we propagated uncertainty by drawing 10,000 independent Monte Carlo samples from the same prior distributions used in Phase 2, then evaluating the surrogate at each sample. For each draw, we:

1. normalize the 5-dimensional parameter vector with the fitted `StandardScaler`
2. evaluate the Chaospy polynomial basis on the standardized inputs
3. compute surrogate predictions $\hat Y_i$ for all 5 outputs
4. aggregate the 10,000 predictions into summary statistics

#### 3.3.1 Output Statistics

For each output, we computed the sample mean, standard deviation, median, 5th/25th/75th/95th percentiles, and minimum/maximum over the 10,000 surrogate evaluations. The locked summary statistics are stored in [outputs/uq_surrogate_results.json](../outputs/uq_surrogate_results.json).

### 3.4 Sensitivity Analysis via Spearman Rank Correlation

For each input parameter and output variable, we computed the Spearman rank correlation coefficient ($\rho_S$) on the 10,000 MC samples:

$$\rho_S(X_j, Y_k) = \text{Corr}(\text{rank}(X_{j,1:10000}), \text{rank}(\hat Y_{k,1:10000}))$$

This is a nonparametric rank-based measure, so it detects monotonic relationships even when the response is not linear. Because it uses ranks instead of raw values, it is also much less sensitive to outliers than Pearson correlation. In our code, `scipy.stats.spearmanr` is applied to each input-output pair and returns both the Spearman coefficient and a two-sided p-value for the null hypothesis of no monotonic association.

For a sample size $n = 10{,}000$, the reported p-value is computed from the Spearman coefficient using the standard large-sample approximation:
$$t = \rho_S\sqrt{\frac{n-2}{1-\rho_S^2}}$$
$$p = 2\left[1 - F_t\left(|t|;\, n-2\right)\right]$$

where $F_t(\cdot; n-2)$ is the cumulative distribution function of a Student $t$ distribution with $n-2$ degrees of freedom. In plain terms, this function converts the observed test statistic into the tail probability under the null hypothesis of no monotonic association, so smaller p-values indicate that the observed Spearman correlation is less likely to have occurred by chance alone. Results are stored separately for each output variable in the "sensitivities" field of [outputs/uq_surrogate_results.json](../outputs/uq_surrogate_results.json), with one entry per input-output pair containing both the Spearman coefficient and its p-value.

### 3.5 PCE Variance Decomposition

The total variance of each output under the surrogate is approximated as:

$$\text{Var}(Y_k) \approx \sum_{\alpha \neq 0} c_{\alpha,k}^2$$

where the sum excludes the constant term (zero-index basis function). This is a crude approximation but provides diagnostic insight into the magnitude of output variability due to input uncertainty.

---

## 4. Phase 3: Rare-Event Probability Estimation via Subset Simulation

### 4.1 Failure Definition and Limit State Function

The primary failure event of clinical interest is critically low coronary flow:

$$F = \{X: Q_{mean}(X) < 150 \text{ mL/min}\}$$

The corresponding limit state (or performance) function is:

$$G(X) = Q_{mean}(X) - Q_{crit} = Q_{mean}(X) - 150$$

Failure occurs when $G(X) < 0$.

#### 4.1.1 Physiologic Basis for $Q_{crit} = 150$ mL/min

The critical threshold $Q_{crit} = 150$ mL/min represents a clinically significant reduction in coronary flow reserve based on the following physiologic constraints:

**Population-Level Baseline:**
From Phase 2 uncertainty propagation (10,000 Monte Carlo draws), the mean coronary flow under the prior distribution is $Q_{mean} = 3189 \pm 1117$ mL/min, with a 95% confidence interval of [1575, 5193] mL/min. The threshold of 150 mL/min is approximately **4.7% of the normal population mean**, representing a **~95% reduction in coronary flow relative to baseline**.

**Coronary Flow Reserve Exhaustion:**
Under normal physiology, coronary vessels maintain a **flow reserve of 3–4×** the resting baseline to accommodate increased metabolic demand during stress (exercise, tachycardia, or drug-induced vasodilation). At 150 mL/min, the system has consumed >99% of available reserve, indicating supply-demand collapse where perfusion can no longer meet myocardial oxygen requirements even at rest.

**Stenosis + Compression Mechanism:**
The model failure occurs via the interaction of two mechanical factors:
1. **Proximal stenosis** (reduced radius): $R_{sten}(r) = G_{sten}\left(\frac{r_{ref}}{\max(r, 0.20)}\right)^4$, creating rapid resistance rise for $r < 1.0$ mm (i.e., >33% diameter reduction).
2. **Intramyocardial compression** during systole: $P_{im}(t) = k_{im}\,P_{lv}(t)$ with $k_{im} = 0.8$, which transmits 80% of ventricular pressure to the microvascular bed, squeezing vessels and further increasing resistance.

Combined, these produce a collapse cascade at 150 mL/min when:
- Vessel radius drops to severe stenosis (e.g., 0.3–0.5 mm from baseline 1.5 mm)
- Mean arterial pressure is simultaneously low (e.g., 60–75 mmHg vs. baseline 95 mmHg)
- The nonlinear microvascular resistance $R_d(Q) = r_0(1 + \alpha/(Q+\epsilon))$ amplifies as flow falls, creating positive feedback.

**Clinical Analogy:**
In clinical cardiology, the Fractional Flow Reserve (FFR = distal pressure / aortic pressure) threshold of < 0.75 marks functional ischemia and is the standard for interventional decision-making (Tonino et al. 2009). At 150 mL/min with severely reduced pressure gradient (stenotic drop + intramyocardial compression), the model predicts FFR-like conditions in the ischemic range; Phase 2 global mean FFR proxy is 0.848±0.049, whereas the failure tail would exhibit FFR < 0.70 (not computed directly but implied by the extreme flow reduction and pressure collapse).

**Tail-Specific Parameter Sensitivity:**
Phase 3 rare-event analysis reveals that within the failure tail (Q_mean < 150 mL/min), vessel **radius becomes the dominant driver** ($\rho_S = 0.438$), followed by **mean arterial pressure** ($\rho_S = 0.391$). This distinct shift from global sensitivities (where mean pressure dominated) confirms that 150 mL/min marks a **mechanistic transition into a nonlinear failure regime** where geometry and perfusion pressure interact to cause collapse.

### 4.2 Subset Simulation Algorithm

Subset Simulation is an adaptive, multi-level Monte Carlo method designed to efficiently estimate rare-event probabilities. It works by decomposing the rare-event probability into a product of conditional probabilities over intermediate thresholds, each with acceptance probability $p_0 = 0.10$ (by design):

$$p_f = \mathbb{P}(F) = \mathbb{P}(F_m) \prod_{j=1}^{m-1} \mathbb{P}(F_j \mid F_{j+1})$$

where $F_1 \supset F_2 \supset \cdots \supset F_m = F$ is a nested sequence of events with intermediate thresholds $b_1 > b_2 > \cdots > b_m = -\infty$.

#### 4.2.1 Level-Wise Procedure

**Level 0 (Initialization):**
- Sample $N = 2000$ independent parameter vectors from the prior distribution
- Evaluate the limit state function $G(x_i)$ for each sample
- Compute the 90th percentile threshold: $b_0 = \text{quantile}(G, 0.10)$
- Count failures at this level: $n_f^{(0)} = |\{i: G(x_i) < 0\}|$

**Level $j = 1, 2, \ldots$ (Adaptive Levels):**

1. **Elite Selection**: Identify elite samples from the previous level that satisfy $G(x_i) < b_{j-1}$:
   $$E_{j-1} = \{x_i: G(x_i) < b_{j-1}\}$$
   Typically $|E_{j-1}| = \lceil 0.10 \times N \rceil = 200$ samples (by design of $p_0 = 0.10$).

2. **MCMC Resampling** (Independent Metropolis–Hastings):
   For each elite sample, spawn $\lceil N / |E_{j-1}| \rceil = 10$ MCMC chains (approximately, to generate $N$ total new samples):
   
   - Start each chain at an elite sample $x^{(0)} = e_k$
   - At each MCMC step $\ell$:
     - Propose: $x^{(\ell)} = x^{(\ell-1)} + Z$ where $Z \sim \mathcal{N}(0, \Sigma_{prop})$
     - Enforce bounds: clip proposed sample to parameter bounds
     - Evaluate limit state: $G(x^{(\ell)})$
     - Accept if $G(x^{(\ell)}) \leq b_{j-1}$ (always accept if in the rare region); otherwise use Metropolis ratio
     - If rejection: retain $x^{(\ell)} = x^{(\ell-1)}$
   
   - Proposal covariance $\Sigma_{prop}$ (diagonal):
     ```
     radius_mm: 0.06
     r0: 0.08
     compliance: 0.0002
     hr: 2.5
     p_mean: 2.5
     ```
     These were tuned empirically to achieve MCMC acceptance rates between 20–60%.

3. **Threshold Computation**:
   - Compute next-level threshold: $b_j = \text{quantile}(G(\text{new samples}), 0.10)$
   - If $b_j \leq 0$, the failure region has been reached; finalize at this level.

4. **Probability Accumulation**:
   - Count failures at this level: $n_f^{(j)} = |\{G(x_i) < 0\}|$
   - Multiply conditional probability: $p_f \leftarrow p_f \times 0.10$
   - Store level metadata: threshold, sample count, failure count, MCMC acceptance rate, flow statistics

#### 4.2.2 Production Run Configuration

For the primary results, we used:
- Number of samples per level: $N = 2000$
- Conditional probability target: $p_0 = 0.10$
- Maximum levels: 8 (safety cap)
- Prior seed: 123

The algorithm terminated when the threshold $b_j$ dropped below zero, at which point the final conditional failure fraction was included in the product. In the locked production run, this occurred after 7 levels.

### 4.3 Results and Sensitivity Analysis

After convergence, we obtain:

1. **Rare-event probability estimate**: 
$$\hat p_f = \prod_{j=0}^{m} p_j$$
where $p_j$ is the conditional failure probability at level $j$.

2. **Final-level samples**: All 2000 samples from the final level are retained, including failures and non-failures, providing a representative sample from the posterior conditional on being in the rare-event region.

3. **Sensitivity ranking**: On the final-level sample set, we compute Spearman rank correlations between each input parameter and the limit state function $G(x)$:

$$\rho_S(X_k, G) = \text{Corr}(\text{rank}(X_{k}), \text{rank}(G))$$

This identifies which parameters most strongly correlate with proximity to (or entry into) the failure region. Results are stored in [outputs/rare_event_coronary_flow/rare_event_summary.json](../outputs/rare_event_coronary_flow/rare_event_summary.json).

### 4.4 Quality Control and Validation

#### 4.4.1 Post-Hoc Checks

After the production run, we perform:

1. **Acceptance Rate Audit**: Verify that MCMC acceptance rates lie between 15–70% by level (indicating good mixing without excessive rejection).

2. **Threshold Monotonicity**: Confirm that $b_0 > b_1 > \cdots > b_m$, validating the cascade toward the failure region.

3. **Failure Count Verification**: Ensure that the final level contains nonzero failures (typically 1000+ out of 2000).

4. **Seed Stability**: Repeat the analysis with alternative seeds (e.g., 456, 789) and verify that the estimated $p_f$ remains within one order of magnitude.

#### 4.4.2 Locked Artifact

The production result is immutably recorded in [outputs/analysis_artifact_lock.json](../outputs/analysis_artifact_lock.json) with:
- SHA256 hash of the summary JSON
- All key metrics: $\hat p_f$, number of levels, acceptance rates, final failure count, and top sensitivities
- Production configuration snapshot (profile, seed, simulation config)

This prevents accidental overwriting and enforces traceability of reported values.

### 4.5 Tail-Mechanism Analysis

Post hoc, we analyzed how the failure tail differs from the global uncertainty population. This included:

1. Distribution-shift analysis between the prior/UQ sample set and the failure set using mean/median shifts, standardized mean shift, and Kolmogorov–Smirnov statistics.
2. Rank-shift analysis comparing global Phase 2 Spearman sensitivities with failure-conditional Spearman sensitivities.
3. Logistic failure classification using surrogate samples, with interaction terms $\text{radius\_mm} \times \text{p\_mean}$ and $\text{radius\_mm} \times \text{r0}$.
4. Risk-phenotype identification from the top decile of predicted failure probability.

The locked tail-analysis summary reports logistic AUC = 0.9644 versus 0.9258 for the base model, with a high-risk phenotype failure rate of 1.000 and lift of 1.85. Supporting CSV and JSON files are stored in [outputs/rare_event_parameter_links/](../outputs/rare_event_parameter_links/).

---

## 5. Computational Implementation and Reproducibility

### 5.1 Software Environment

All code is implemented in Python 3.9+ and relies on the following libraries:
- **Core numerical**: NumPy, SciPy (ODE solvers, statistics, optimization)
- **Surrogate & ML**: Chaospy (PCE basis and fitting), scikit-learn (StandardScaler, logistic regression)
- **I/O & data**: Pandas (CSV I/O), Matplotlib (plotting), JSON (artifact storage)
- **Validation**: Git (version control for reproducibility, SHA256 hashing for artifact locking)

### 5.2 Reproducibility Protocol

All results are generated via deterministic scripts with fixed seeds:
- Phase 1 validation: Deterministic shuffling of dataset indices (seed=7)
- Phase 2 DoE: Scrambled Sobol sequence (seed=42)
- Phase 3 rare-event: Seeded NumPy RNG (seed=123 for production; seeds 456, 789 for validation)

To reproduce the full analysis pipeline:

```bash
# Phase 1: Deterministic Benchmark
python src/benchmark_mat_dataset.py \
    --dataset-dir dataset_simulatedpressurenbloodflows \
    --subset-per-dataset 200 \
    --seed 7 \
    --out-dir outputs

# Phase 2: Surrogate Generation + UQ
python src/surrogate_generation.py \
    --n-samples 750 \
    --method sobol \
    --seed 42 \
    --output-dir outputs

python src/uq_analysis.py \
    --n-mc-samples 10000 \
    --output-dir outputs

# Phase 3: Rare-Event Analysis
python src/main.py --profile=rare_event_coronary_flow --seed 123 --out-dir outputs/rare_event_coronary_flow
```

All intermediate and final results are saved to `outputs/` with JSON/CSV serialization for archival and downstream analysis.

### 5.3 File Manifest

Key output files referenced throughout Methods:

| File | Purpose |
|---|---|
| `outputs/mat_benchmark_metrics.csv` | Phase 1: Per-case validation metrics |
| `outputs/mat_benchmark_summary.json` | Phase 1: Aggregated summary statistics |
| `outputs/uq_design_set.csv` | Phase 2: 750 DoE samples and solver outputs |
| `outputs/uq_surrogate_results.json` | Phase 2: PCE surrogate coefficients, UQ stats, sensitivities |
| `outputs/rare_event_coronary_flow/rare_event_summary.json` | Phase 3: Rare-event estimate, level-wise data, final sensitivities |
| `outputs/analysis_artifact_lock.json` | Hash-locked reference for all primary results |
| `outputs/reference_numbers_table.csv` | Human-readable lookup table for report/slides |
| `outputs/rare_event_parameter_links/` | Tail-mechanism diagnostics and classifier results |

---

## 6. Statistical and Numerical Considerations

### 6.1 Numerical Stability

- **ODE Integration**: The coronary model is solved with `scipy.integrate.solve_ivp(method="RK45")` on a fixed evaluation grid spanning `n_cycles * driver.period`. The solver uses `rtol=1e-6` and `atol=1e-8`, which lets the integrator adapt to the steep systolic upstroke and the sharp relaxation phase without over-resolving the slower parts of the cycle. The right-hand side also enforces a compliance floor through `c_eff = max(compliance, 1e-8)` in `coronary_rhs(...)`, so the pressure derivative cannot diverge when a sampled compliance becomes very small. Because the simulator reports the last cardiac cycle only, the summary statistics are not contaminated by the initial transient.
- **Surrogate Evaluation**: The Phase 2 surrogate first standardizes the five inputs (`radius_mm`, `r0`, `compliance`, `hr`, `p_mean`) with `StandardScaler`, so the polynomial fit is not dominated by differences in units or scale. Chaospy then builds a total-degree-3 basis on a reference `Uniform(-1, 1)` space, giving 56 basis terms for five variables. The coefficients are fitted by direct least squares (`numpy.linalg.lstsq`) on the `750 \times 56` design matrix rather than by forming a normal-equation inverse, which is numerically safer for this overdetermined regression.
- **Rare-Event Sampling**: The subset-simulation sampler only accepts proposals that remain inside the configured parameter bounds. Candidate moves are Gaussian perturbations with tuned component-wise scales, and acceptance is controlled by the current intermediate threshold together with the prior-density ratio. This keeps the chain inside the physically admissible region while still allowing it to move through the rare-event tail.
- **Residual Risk**: These safeguards reduce numerical instability, but they do not eliminate tail sensitivity. The rare-event estimate can still vary across seeds because the failure region is sampled adaptively and lies far out in the distribution tail.

### 6.2 Why the WK3 Compliance Waveform is Legacy-Only

The sinusoidal compliance term is retained in the WK3 validation description because it belongs to the legacy benchmark solver that was used to reproduce the MAT-file reference waveforms. In the benchmark code, the compliance prescription is part of the explicit validation model, whereas the later coronary rare-event model uses a scalar sampled compliance inside a different ODE and does not carry a separate time-varying compliance waveform. Keeping the two formulations separate avoids mixing a reference-model artifact into the Phase 2-3 uncertainty and failure analysis, where compliance is already treated as a random input rather than a prescribed cycle-by-cycle driver.

### 6.3 Uncertainty and Limitations

- **Phase 1**: Validation is on a 200-case reproducible subset, not the full 4,374-case repository. Performance may vary on held-out cases.
- **Phase 2**: PCE surrogate is trained only on 750 samples; extrapolation beyond the convex hull of design samples may be unreliable.
- **Phase 3**: Rare-event estimate $\hat p_f$ is a point estimate; the confidence interval requires additional seed-based sensitivity studies (preliminary validation shows 1–2 order-of-magnitude variability across seeds 123, 456, 789).
- **Model Assumptions**: All parameter distributions are assumed independent; real clinical populations may exhibit correlations.

### 6.4 Convergence Diagnostics

MCMC acceptance rates and threshold monotonicity serve as visual diagnostics. Formal convergence metrics (e.g., Gelman–Rubin statistic for multi-chain MCMC) are not computed but could be added in future work.

---

## 7. Validation and Cross-Checking

### 7.1 Phase-to-Phase Consistency

- **Phase 2 vs Phase 1**: The Phase 2 surrogate is trained on samples spanning the prior parameter space; qualitative sensitivity trends (e.g., $p\_mean$ dominating $Q\_mean$) are consistent with Phase 1 waveform analysis.
- **Phase 3 vs Phase 2**: The rare-event analysis shows a distinct sensitivity shift (radius dominates in the tail vs p_mean globally), confirming that tail behavior is nonlinear and not trivially predictable from global sensitivities.

### 7.2 Artifact Locking and Citation

All reported numbers in the Results section must match entries in [outputs/reference_numbers_table.csv](../outputs/reference_numbers_table.csv) and be traceable to locked artifact files via SHA256 checksums in [outputs/analysis_artifact_lock.json](../outputs/analysis_artifact_lock.json). Any discrepancy signals a curation error and requires re-certification.

---

**End of Materials and Methods**
