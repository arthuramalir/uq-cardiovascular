import numpy as np


# Initial validation package for proximal aorta WK3 (RCR)
# Units: resistance [mmHg*s/mL], compliance [mL/mmHg]
INITIAL_RP_DEFAULT = 0.10
INITIAL_RD_DEFAULT = 0.90
INITIAL_C_DEFAULT = 1.5

# Suggested search bounds for initial validation
INITIAL_RP_BOUNDS = (0.01, 0.20)
INITIAL_RD_BOUNDS = (0.50, 1.50)
INITIAL_C_BOUNDS = (0.5, 3.0)


# -----------------------------------------------------------------------------
# Fluid assumptions copied from reference paper (SI units).
# These values are not directly used by the 0D Windkessel ODE in this skeleton,
# but we store them here to keep model assumptions explicit and reproducible.
# -----------------------------------------------------------------------------
# Blood density [kg/m^3]
BLOOD_DENSITY = 1060.0
# Blood kinematic viscosity [m^2/s]
BLOOD_KINEMATIC_VISCOSITY = 3.3e-6
# Dynamic viscosity [Pa*s] = rho * nu
BLOOD_DYNAMIC_VISCOSITY = BLOOD_DENSITY * BLOOD_KINEMATIC_VISCOSITY


class WindkesselParams:
    """Container for model parameters."""

    def __init__(self, rp, rd, c0, alpha, omega):
        if rp <= 0.0 or rd <= 0.0 or c0 <= 0.0:
            raise ValueError("Windkessel parameters rp, rd, and c0 must be strictly positive.")
        # Proximal resistance (inlet-to-capacitor resistance)
        self.rp = rp
        # Distal resistance (capacitor-to-outlet resistance)
        self.rd = rd
        # Baseline compliance
        self.c0 = c0
        # Amplitude in C(t) = C0*(1 + alpha*sin(omega*t))
        self.alpha = alpha
        # Angular frequency [rad/time]
        self.omega = omega


class SimulationConfig:
    """Container for simulation settings."""

    def __init__(self, t0=0.0, t1=10.0, dt=1e-3, p0=80.0, min_compliance=1e-12):
        # Start time
        self.t0 = t0
        # End time
        self.t1 = t1
        # Time step for RK4 integration
        self.dt = dt
        # Initial pressure value at t0
        self.p0 = p0
        # Safety floor to prevent division by zero if C(t) becomes too small
        self.min_compliance = min_compliance


def default_arterial_pressure(t):
    """Simple periodic arterial pressure waveform in mmHg.

    This is a placeholder waveform used for initial testing.
    Later you we replace this with a measured physiologic waveform.
    """
    # Mean arterial level.
    p_mean = 95.0
    # Fundamental pulsation amplitude.
    p_amp_1 = 25.0
    # Second harmonic to make shape less purely sinusoidal.
    p_amp_2 = 8.0
    return p_mean + p_amp_1 * np.sin(2.0 * np.pi * t) + p_amp_2 * np.sin(4.0 * np.pi * t + 0.5)


def compliance(t, params, min_c):
    # Time-varying compliance prescribed by your project model.
    c_t = params.c0 * (1.0 + params.alpha * np.sin(params.omega * t))
    # Clip to a positive floor so the ODE remains numerically safe.
    return np.maximum(c_t, min_c)


def rhs(
    t,
    p,
    params,
    p_a_fn,
    min_compliance,
):
    # Evaluate current compliance C(t).
    c_t = compliance(t, params, min_compliance)

    # Inflow through proximal resistance: (Pa - P)/Rp.
    q_in = (p_a_fn(t) - p) / params.rp

    # Outflow through distal resistance: P/Rd.
    q_out = p / params.rd

    # ODE: C(t) dP/dt = Qin - Qout  => dP/dt = (Qin - Qout)/C(t)
    return (q_in - q_out) / c_t


def rk4_integrate(
    f,
    t_grid,
    y0,
):
    # Allocate output array with same length as time grid.
    y = np.zeros_like(t_grid, dtype=float)
    # Set initial condition.
    y[0] = y0

    # March one step at a time with classical 4th-order Runge-Kutta.
    for i in range(len(t_grid) - 1):
        t_n = t_grid[i]
        dt = t_grid[i + 1] - t_n
        y_n = y[i]

        # RK4 stage evaluations (slope estimates).
        k1 = f(t_n, y_n)
        k2 = f(t_n + 0.5 * dt, y_n + 0.5 * dt * k1)
        k3 = f(t_n + 0.5 * dt, y_n + 0.5 * dt * k2)
        k4 = f(t_n + dt, y_n + dt * k3)

        # Weighted average of slopes.
        y[i + 1] = y_n + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
    return y


def simulate(
    params,
    cfg,
    p_a_fn=None,
):
    # If no custom arterial pressure function is passed, use default one.
    if p_a_fn is None:
        p_a_fn = default_arterial_pressure

    # Build time grid, including final point.
    t = np.arange(cfg.t0, cfg.t1 + cfg.dt, cfg.dt)

    # Wrap RHS into a two-argument function f(t, p) for the RK4 integrator.
    def dyn(ti, pi):
        return rhs(ti, pi, params, p_a_fn, cfg.min_compliance)

    # Integrate pressure ODE over time.
    p = rk4_integrate(dyn, t, cfg.p0)

    # Evaluate driving pressure waveform on the same grid.
    p_a = np.array([p_a_fn(ti) for ti in t], dtype=float)

    # Recompute compliance and flows for post-processing/plotting.
    c_t = compliance(t, params, cfg.min_compliance)
    q_in = (p_a - p) / params.rp
    q_out = p / params.rd

    # Return all primary simulation arrays in one dictionary.
    return {
        "t": t,
        "p": p,
        "p_a": p_a,
        "c": c_t,
        "q_in": q_in,
        "q_out": q_out,
    }


def sample_parameters(
    base,
    sigma,
    n_samples,
    rng,
):
    # Generate random parameter realizations from multiplicative Gaussian noise.
    for _ in range(n_samples):
        # Independent standard-normal samples for (rp, rd, c0).
        xi = rng.standard_normal(3)

        # theta_i = theta_i0 * (1 + sigma_i * xi_i)
        rp = base.rp * (1.0 + sigma[0] * xi[0])
        rd = base.rd * (1.0 + sigma[1] * xi[1])
        c0 = base.c0 * (1.0 + sigma[2] * xi[2])

        # Keep samples inside initial validation bounds and physically positive.
        rp = float(np.clip(rp, INITIAL_RP_BOUNDS[0], INITIAL_RP_BOUNDS[1]))
        rd = float(np.clip(rd, INITIAL_RD_BOUNDS[0], INITIAL_RD_BOUNDS[1]))
        c0 = float(np.clip(c0, INITIAL_C_BOUNDS[0], INITIAL_C_BOUNDS[1]))

        yield WindkesselParams(rp=rp, rd=rd, c0=c0, alpha=base.alpha, omega=base.omega)


def monte_carlo_pressure_stats(
    base,
    sigma,
    cfg,
    n_samples=200,
    seed=42,
):
    # Deterministic RNG for reproducibility.
    rng = np.random.default_rng(seed)
    # Will store pressure trajectory from each random parameter draw.
    trajectories = []
    # We keep one reference time grid.
    t_ref = None

    # Run repeated forward solves.
    for prm in sample_parameters(base, sigma, n_samples, rng):
        out = simulate(prm, cfg)
        if t_ref is None:
            t_ref = out["t"]
        trajectories.append(out["p"])

    # Stack shape: (n_samples, n_time_points)
    p_samples = np.vstack(trajectories)

    # Return timewise empirical moments.
    return {
        "t": t_ref,
        "p_mean": np.mean(p_samples, axis=0),
        "p_var": np.var(p_samples, axis=0),
        "p_samples": p_samples,
    }


def sensitivity_matrix_fd(
    base,
    cfg,
    rel_step=1e-4,
):
    # Parameters included in local sensitivity analysis.
    names = ["rp", "rd", "c0"]
    # Baseline parameter vector.
    theta0 = np.array([base.rp, base.rd, base.c0], dtype=float)

    # Baseline forward simulation.
    ref = simulate(base, cfg)
    p_ref = ref["p"]
    t = ref["t"]

    # S[i, j] = dP(t_i)/dtheta_j
    s_mat = np.zeros((len(t), len(names)), dtype=float)

    # Finite-difference each parameter one-by-one.
    for j, name in enumerate(names):
        # Relative perturbation size.
        step = rel_step * max(abs(theta0[j]), 1e-12)

        # Build plus/minus perturbation parameter objects.
        plus = WindkesselParams(**base.__dict__)
        minus = WindkesselParams(**base.__dict__)
        setattr(plus, name, theta0[j] + step)
        setattr(minus, name, max(theta0[j] - step, 1e-12))

        # Evaluate model at perturbed parameters.
        p_plus = simulate(plus, cfg)["p"]
        p_minus = simulate(minus, cfg)["p"]

        # Centered finite difference derivative.
        s_mat[:, j] = (p_plus - p_minus) / (2.0 * step)

    # Fisher information approximation (assuming unit noise covariance).
    fim = s_mat.T @ s_mat
    # Large condition number indicates potential identifiability issues.
    cond = np.linalg.cond(fim)

    return {
        "t": t,
        "p_ref": p_ref,
        "S": s_mat,
        "F": fim,
        "F_cond": np.array([cond]),
    }
