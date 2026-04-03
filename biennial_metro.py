"""
Biennial endemic measles in a large metropolitan node.

Strategy:
  Phase 1 - Parameter identifiability sweep (grid R0 × seasonality)
             to map which regions produce biennial cycles without
             extinction and without importation.
  Phase 2 - Optuna fine-tuning in the promising region.
  Phase 3 - Final 30-year showcase with diagnostics and plots.

Fixed: N=10_000_000 (large metro), CBR=32/1000/yr, CDR=10/1000/yr,
       no MCV1, no ImportationPressureProcess.
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import optuna
optuna.logging.set_verbosity(optuna.logging.WARNING)

from laser.measles.compartmental import (
    CompartmentalModel, CompartmentalParams,
    InitializeEquilibriumStatesProcess, InitializeEquilibriumStatesParams,
    InfectionSeedingProcess, InfectionSeedingParams,
    InfectionProcess, InfectionParams,
    VitalDynamicsProcess, VitalDynamicsParams,
    StateTracker, StateTrackerParams,
)
from laser.measles.scenarios import single_patch_scenario
from laser.measles import create_component

# ── Constants ─────────────────────────────────────────────────────────────────

N          = 10_000_000   # large metro population
CBR        = 32.0         # crude birth rate /1000/yr
CDR        = 10.0         # crude death rate /1000/yr
INF_MU     = 8.0          # mean infectious period (days) — SEIR default
YEARS_TOTAL = 20          # total simulation length
BURNIN_YRS  = 5           # burn-in before analysis
DAYS        = 365

# ── Core model runner ─────────────────────────────────────────────────────────

def run_model(R0, seasonality, seed=42):
    """
    Run compartmental SEIR for YEARS_TOTAL years.
    Returns the daily I time series as a float array (shape: YEARS_TOTAL*365).
    No ImportationPressureProcess — initial seed only.
    """
    beta = R0 / INF_MU
    scenario = single_patch_scenario(population=N, mcv1_coverage=0.0)
    params   = CompartmentalParams(num_ticks=YEARS_TOTAL * DAYS, seed=seed)
    model    = CompartmentalModel(scenario, params)

    model.add_component(
        create_component(InitializeEquilibriumStatesProcess,
                         params=InitializeEquilibriumStatesParams(R0=R0))
    )
    model.add_component(
        create_component(InfectionSeedingProcess,
                         params=InfectionSeedingParams(num_infections=10_000))
    )
    model.add_component(
        create_component(VitalDynamicsProcess,
                         params=VitalDynamicsParams(
                             crude_birth_rate=CBR,
                             crude_death_rate=CDR,
                         ))
    )
    model.add_component(
        create_component(InfectionProcess,
                         params=InfectionParams(beta=beta, seasonality=seasonality))
    )
    model.add_component(
        create_component(StateTracker,
                         params=StateTrackerParams(aggregation_level=0))
    )
    model.run()

    tracker = model.get_instance("StateTracker")[0]
    return tracker.state_tracker[2, :, 0].astype(np.float64)   # I(t)


# ── Biennial score ────────────────────────────────────────────────────────────

def biennial_score(I_daily, burnin=BURNIN_YRS):
    """
    Returns a score in [0, 1] measuring how strongly biennial the epidemic is.

    Strategy:
      1. Compute annual peak I for each post-burn-in year.
      2. Split odd / even years and compute the ratio.
      3. A ratio far from 1 (and infection not extinct) → high score.
      4. Penalise any year of total extinction (I_max == 0).
    """
    I = I_daily[burnin * DAYS:]
    n_years = len(I) // DAYS

    if n_years < 4:
        return 0.0

    annual_maxes = np.array([I[y * DAYS:(y + 1) * DAYS].max() for y in range(n_years)])

    # Hard penalty: any year with zero cases → score 0
    if (annual_maxes == 0).any():
        return 0.0

    # Alternate years: try both phase assignments, pick the one that maximises ratio
    even = annual_maxes[0::2]
    odd  = annual_maxes[1::2]

    ratio_A = even.mean() / (odd.mean()  + 1e-6)   # even-year epidemic
    ratio_B = odd.mean()  / (even.mean() + 1e-6)   # odd-year epidemic
    best_ratio = max(ratio_A, ratio_B)

    # Score: maps ratio → [0, 1]
    # ratio=1 → score≈0 (annual), ratio=5 → score≈0.8, ratio=10 → score≈0.9
    amplitude_score = 1.0 - 1.0 / best_ratio

    # Bonus: confirm spectral peak at 0.5/yr
    freqs = np.fft.rfftfreq(len(I), d=1.0 / DAYS)
    power = np.abs(np.fft.rfft(I))**2
    power[0] = 0
    bi_mask  = (freqs >= 0.40) & (freqs <= 0.60)
    ann_mask = (freqs >= 0.85) & (freqs <= 1.15)
    p_bi  = power[bi_mask].sum()  if bi_mask.any()  else 0.0
    p_ann = power[ann_mask].sum() if ann_mask.any() else 0.0
    spectral_frac = p_bi / (p_bi + p_ann + 1e-12)

    return float(amplitude_score * spectral_frac)


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 1: Parameter identifiability sweep
# ─────────────────────────────────────────────────────────────────────────────

print("=" * 65)
print("PHASE 1: Parameter identifiability sweep")
print(f"  N={N:,}  CBR={CBR}  CDR={CDR}  No importation")
print("=" * 65)

R0_grid   = [6, 8, 10, 12, 14, 16]
seas_grid = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]

sweep_scores     = np.zeros((len(R0_grid), len(seas_grid)))
sweep_extinct    = np.zeros((len(R0_grid), len(seas_grid)), dtype=bool)
sweep_yr_ratio   = np.zeros((len(R0_grid), len(seas_grid)))

n_total = len(R0_grid) * len(seas_grid)
n_done  = 0

for i, R0 in enumerate(R0_grid):
    for j, seas in enumerate(seas_grid):
        I = run_model(R0, seas, seed=42)
        score = biennial_score(I)
        sweep_scores[i, j] = score

        # Annual maxes post-burnin
        I_post = I[BURNIN_YRS * DAYS:]
        yr_max = np.array([I_post[y*DAYS:(y+1)*DAYS].max()
                           for y in range((YEARS_TOTAL - BURNIN_YRS))])
        extinct = (yr_max == 0).any()
        sweep_extinct[i, j] = extinct

        if not extinct and yr_max.min() > 0:
            even = yr_max[0::2]; odd = yr_max[1::2]
            r_A = even.mean() / (odd.mean() + 1e-6)
            r_B = odd.mean()  / (even.mean() + 1e-6)
            sweep_yr_ratio[i, j] = max(r_A, r_B)

        n_done += 1
        print(f"  [{n_done:2d}/{n_total}] R0={R0:5.1f} seas={seas:.2f}  "
              f"score={score:.3f}  extinct={extinct}  yr_ratio={sweep_yr_ratio[i,j]:.2f}")

# ── Sweep heatmap plot ────────────────────────────────────────────────────────

fig, axes = plt.subplots(1, 2, figsize=(14, 6))

im0 = axes[0].imshow(sweep_scores, origin="lower", aspect="auto",
                     extent=[0, len(seas_grid), 0, len(R0_grid)],
                     cmap="viridis", vmin=0, vmax=1)
axes[0].set_xticks(np.arange(len(seas_grid)) + 0.5)
axes[0].set_xticklabels([f"{s:.2f}" for s in seas_grid], rotation=45, ha="right")
axes[0].set_yticks(np.arange(len(R0_grid)) + 0.5)
axes[0].set_yticklabels([f"{r:.0f}" for r in R0_grid])
axes[0].set_xlabel("Seasonality amplitude")
axes[0].set_ylabel("R₀")
axes[0].set_title("Biennial score")
plt.colorbar(im0, ax=axes[0])

# Annotate extinction with X
for i in range(len(R0_grid)):
    for j in range(len(seas_grid)):
        if sweep_extinct[i, j]:
            axes[0].text(j + 0.5, i + 0.5, "✕", ha="center", va="center",
                         color="red", fontsize=8, fontweight="bold")

im1 = axes[1].imshow(np.log1p(sweep_yr_ratio), origin="lower", aspect="auto",
                     extent=[0, len(seas_grid), 0, len(R0_grid)],
                     cmap="plasma", vmin=0)
axes[1].set_xticks(np.arange(len(seas_grid)) + 0.5)
axes[1].set_xticklabels([f"{s:.2f}" for s in seas_grid], rotation=45, ha="right")
axes[1].set_yticks(np.arange(len(R0_grid)) + 0.5)
axes[1].set_yticklabels([f"{r:.0f}" for r in R0_grid])
axes[1].set_xlabel("Seasonality amplitude")
axes[1].set_ylabel("R₀")
axes[1].set_title("log(1+biennial ratio) — epidemic/off-year peak ratio")
plt.colorbar(im1, ax=axes[1])
for i in range(len(R0_grid)):
    for j in range(len(seas_grid)):
        if sweep_extinct[i, j]:
            axes[1].text(j + 0.5, i + 0.5, "✕", ha="center", va="center",
                         color="red", fontsize=8, fontweight="bold")

plt.suptitle(f"Parameter sweep: N={N//1_000_000}M, CBR={CBR}, CDR={CDR}, no importation",
             fontsize=12, fontweight="bold")
plt.tight_layout()
plt.savefig("phase1_sweep.png", dpi=150, bbox_inches="tight")
plt.close()
print("\nPhase 1 heatmaps saved to phase1_sweep.png")

best_score_idx = np.argmax(sweep_scores)
bi, bj = np.unravel_index(best_score_idx, sweep_scores.shape)
R0_best_sweep   = R0_grid[bi]
seas_best_sweep = seas_grid[bj]
print(f"\nBest sweep point: R0={R0_best_sweep}, seas={seas_best_sweep:.2f}, "
      f"score={sweep_scores[bi,bj]:.3f}, ratio={sweep_yr_ratio[bi,bj]:.2f}")


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 2: Optuna calibration
# ─────────────────────────────────────────────────────────────────────────────

print("\n" + "=" * 65)
print("PHASE 2: Optuna calibration")
print("=" * 65)

# Search around the promising region found in phase 1.
# Extend range slightly to allow Optuna to find a sharper optimum.
R0_lo   = max(6.0,  R0_best_sweep   - 4.0)
R0_hi   = min(18.0, R0_best_sweep   + 4.0)
seas_lo = max(0.01, seas_best_sweep - 0.15)
seas_hi = min(0.50, seas_best_sweep + 0.15)

print(f"  Search range: R0 ∈ [{R0_lo}, {R0_hi}]  seas ∈ [{seas_lo:.2f}, {seas_hi:.2f}]")

def optuna_objective(trial):
    R0   = trial.suggest_float("R0",          R0_lo,   R0_hi)
    seas = trial.suggest_float("seasonality", seas_lo, seas_hi)
    I    = run_model(R0, seas, seed=trial.number % 5)
    return biennial_score(I)

study = optuna.create_study(direction="maximize",
                            sampler=optuna.samplers.TPESampler(seed=0))
study.enqueue_trial({"R0": R0_best_sweep, "seasonality": seas_best_sweep})
study.optimize(optuna_objective, n_trials=60, show_progress_bar=False)

best = study.best_trial
R0_opt   = best.params["R0"]
seas_opt = best.params["seasonality"]
print(f"\n  Optuna best: R0={R0_opt:.3f}  seas={seas_opt:.3f}  "
      f"biennial_score={best.value:.4f}")

# Optuna convergence plot
trial_nums   = [t.number  for t in study.trials if t.value is not None]
trial_values = [t.value   for t in study.trials if t.value is not None]
best_so_far  = np.maximum.accumulate(trial_values)

fig, ax = plt.subplots(figsize=(8, 4))
ax.scatter(trial_nums, trial_values, s=20, alpha=0.5, label="trial score")
ax.plot(trial_nums, best_so_far, "r-", lw=2, label="best so far")
ax.set_xlabel("Trial")
ax.set_ylabel("Biennial score")
ax.set_title("Optuna calibration convergence")
ax.legend()
plt.tight_layout()
plt.savefig("phase2_optuna.png", dpi=150, bbox_inches="tight")
plt.close()
print("  Optuna convergence plot saved to phase2_optuna.png")


# ─────────────────────────────────────────────────────────────────────────────
# PHASE 3: Final 30-year showcase
# ─────────────────────────────────────────────────────────────────────────────

print("\n" + "=" * 65)
print("PHASE 3: Final 30-year endemic biennial showcase")
print("=" * 65)

FINAL_YEARS = 30
FINAL_BURNIN = 5

def run_model_long(R0, seasonality, n_years, seed=42):
    """Run for n_years, return (I_daily, S_daily) both float64."""
    beta = R0 / INF_MU
    scenario = single_patch_scenario(population=N, mcv1_coverage=0.0)
    params   = CompartmentalParams(num_ticks=n_years * DAYS, seed=seed)
    model    = CompartmentalModel(scenario, params)

    model.add_component(
        create_component(InitializeEquilibriumStatesProcess,
                         params=InitializeEquilibriumStatesParams(R0=R0))
    )
    model.add_component(
        create_component(InfectionSeedingProcess,
                         params=InfectionSeedingParams(num_infections=10_000))
    )
    model.add_component(
        create_component(VitalDynamicsProcess,
                         params=VitalDynamicsParams(crude_birth_rate=CBR,
                                                    crude_death_rate=CDR))
    )
    model.add_component(
        create_component(InfectionProcess,
                         params=InfectionParams(beta=R0 / INF_MU,
                                               seasonality=seasonality))
    )
    model.add_component(
        create_component(StateTracker,
                         params=StateTrackerParams(aggregation_level=0))
    )
    model.run()

    st = model.get_instance("StateTracker")[0].state_tracker
    I  = st[2, :, 0].astype(np.float64)
    S  = st[0, :, 0].astype(np.float64)
    E  = st[1, :, 0].astype(np.float64)
    return I, S, E

print(f"  Running 30yr model: R0={R0_opt:.3f}, seas={seas_opt:.3f}")
I_full, S_full, E_full = run_model_long(R0_opt, seas_opt, n_years=FINAL_YEARS)

# Skip burn-in for analysis
I_analysis = I_full[FINAL_BURNIN * DAYS:]
S_analysis = S_full[FINAL_BURNIN * DAYS:]
n_analysis = FINAL_YEARS - FINAL_BURNIN

# Annual peaks
yr_peaks = np.array([I_analysis[y * DAYS:(y + 1) * DAYS].max() for y in range(n_analysis)])
yr_means = np.array([I_analysis[y * DAYS:(y + 1) * DAYS].mean() for y in range(n_analysis)])
print(f"\n  Annual peak I (post burn-in):")
for y, (pk, mn) in enumerate(zip(yr_peaks, yr_means)):
    print(f"    Year {y + FINAL_BURNIN + 1:3d}: peak={pk:8.0f}  mean={mn:7.1f}")

even_pks = np.array(yr_peaks[0::2])
odd_pks  = np.array(yr_peaks[1::2])
best_r   = max(even_pks.mean() / (odd_pks.mean() + 1e-6),
               odd_pks.mean()  / (even_pks.mean() + 1e-6))
print(f"\n  Biennial peak ratio (epidemic/off-year): {best_r:.2f}x")
print(f"  Biennial score: {biennial_score(I_full):.4f}")

# ── Spectral analysis ─────────────────────────────────────────────────────────
# Biennial modulation lives in the annual-peaks series, not in the raw daily
# signal (which is dominated by within-year seasonal forcing at 1 yr⁻¹).
# So we compute the FFT on the series of annual peak values.

# --- daily FFT (for within-year seasonal structure) ---
freqs_day = np.fft.rfftfreq(len(I_analysis), d=1.0 / DAYS)
power_day = np.abs(np.fft.rfft(I_analysis))**2
power_day[0] = 0

# --- annual-peak FFT (for multi-year cycle) ---
freqs_yr = np.fft.rfftfreq(n_analysis, d=1.0)   # in cycles per year
power_yr = np.abs(np.fft.rfft(yr_peaks - yr_peaks.mean()))**2
power_yr[0] = 0

dominant_idx  = power_yr.argmax()
dominant_freq = freqs_yr[dominant_idx] if freqs_yr[dominant_idx] > 0 else 1e-9
dominant_per  = 1.0 / dominant_freq
print(f"\n  Dominant annual-peak spectral period: {dominant_per:.2f} years "
      f"(freq={dominant_freq:.3f}/yr)")

# ── Plotting ──────────────────────────────────────────────────────────────────

fig = plt.figure(figsize=(16, 12))
gs  = fig.add_gridspec(3, 2, hspace=0.40, wspace=0.35)

# ── (A) Full I(t) time series ─────────────────────────────────────────────────
ax_ts = fig.add_subplot(gs[0, :])
t_days = np.arange(len(I_full))
t_yrs  = t_days / DAYS

ax_ts.fill_between(t_yrs, I_full, alpha=0.3, color="steelblue")
ax_ts.plot(t_yrs, I_full, color="steelblue", lw=0.8)
ax_ts.axvline(FINAL_BURNIN, color="gray", ls="--", lw=1, label="burn-in end")
ax_ts.set_xlabel("Year")
ax_ts.set_ylabel("Infectious (I)")
ax_ts.set_title(
    f"Endemic biennial measles  |  N={N//1_000_000}M, R₀={R0_opt:.2f}, "
    f"seas={seas_opt:.3f}, CBR={CBR:.0f}, CDR={CDR:.0f}  (no importation)",
    fontsize=11, fontweight="bold"
)
ax_ts.legend(loc="upper right")

# ── (B) Post-burnin I(t) — annual bar chart of peaks ─────────────────────────
ax_bar = fig.add_subplot(gs[1, 0])
years_axis = np.arange(FINAL_BURNIN + 1, FINAL_YEARS + 1)
colors = ["#d62728" if pk == max(yr_peaks) or pk > np.median(yr_peaks) * 1.5
          else "#1f77b4" for pk in yr_peaks]
ax_bar.bar(years_axis, yr_peaks, color=colors)
ax_bar.set_xlabel("Year")
ax_bar.set_ylabel("Annual peak I")
ax_bar.set_title("Annual epidemic peaks\n(red=epidemic year, blue=off-year)")

# ── (C) Post-burnin I(t) zoom ─────────────────────────────────────────────────
ax_zoom = fig.add_subplot(gs[1, 1])
zoom_start = FINAL_BURNIN * DAYS
zoom_end   = min(zoom_start + 12 * DAYS, len(I_full))
t_zoom = t_yrs[zoom_start:zoom_end]
ax_zoom.fill_between(t_zoom, I_full[zoom_start:zoom_end], alpha=0.4, color="steelblue")
ax_zoom.plot(t_zoom, I_full[zoom_start:zoom_end], color="steelblue", lw=1)
ax_zoom.set_xlabel("Year")
ax_zoom.set_ylabel("Infectious (I)")
ax_zoom.set_title("12-year zoom (post burn-in)\nshowing biennial cycle structure")

# ── (D) FFT of annual peaks (multi-year cycle detection) ─────────────────────
ax_fft = fig.add_subplot(gs[2, 0])
# periods >= 1 year (the annual-peak series can't resolve sub-annual)
mask_yr = freqs_yr > 0
period_yr = np.where(mask_yr, 1.0 / freqs_yr, np.inf)
ax_fft.semilogy(period_yr[mask_yr], power_yr[mask_yr] + 1,
                color="darkorange", lw=1.5)
ax_fft.axvline(dominant_per, color="red", ls="--", lw=1.5,
               label=f"dominant: {dominant_per:.1f} yr")
ax_fft.axvline(2.0, color="green", ls=":", lw=1.2, label="2-year ref")
ax_fft.set_xlabel("Period (years)")
ax_fft.set_ylabel("Power (log scale)")
ax_fft.set_title("FFT of annual peak series\n(multi-year epidemic cycle)")
ax_fft.legend(fontsize=8)

# ── (E) Biennial ratio trajectory ────────────────────────────────────────────
ax_ratio = fig.add_subplot(gs[2, 1])
yr_idx   = np.arange(n_analysis)
colors2  = ["#d62728" if pk >= np.median(yr_peaks) * 1.5 else "#1f77b4"
            for pk in yr_peaks]
ax_ratio.scatter(years_axis, yr_peaks / N * 100, c=colors2, s=50, zorder=3)
ax_ratio.plot(years_axis, np.array(yr_peaks) / N * 100, "k-", lw=0.8, alpha=0.5)
ax_ratio.set_xlabel("Year")
ax_ratio.set_ylabel("Annual peak I (% of N)")
ax_ratio.set_title(f"Annual peak I/N (%)  |  biennial ratio: {best_r:.1f}x")

plt.suptitle(
    f"Classic biennial endemic measles  ·  N={N//1_000_000}M, CBR={CBR:.0f}, CDR={CDR:.0f}\n"
    f"No importation  ·  R₀={R0_opt:.3f}, seasonality={seas_opt:.3f}",
    fontsize=12, fontweight="bold", y=1.01
)
plt.savefig("phase3_biennial.png", dpi=150, bbox_inches="tight")
plt.close()

print("\nFinal plot saved to phase3_biennial.png")

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("SUMMARY")
print("=" * 65)
print(f"  Population:        {N:>12,}  (large metropolitan node)")
print(f"  CBR:               {CBR:>12.1f}  /1000/yr")
print(f"  CDR:               {CDR:>12.1f}  /1000/yr")
print(f"  R₀ (calibrated):   {R0_opt:>12.3f}")
print(f"  Seasonality:       {seas_opt:>12.3f}  (max allowed: 0.5)")
print(f"  Dominant period:   {dominant_per:>12.2f}  years")
print(f"  Biennial ratio:    {best_r:>12.2f}x  (epidemic/off-year peak)")
print(f"  Biennial score:    {biennial_score(I_full):>12.4f}  (target > 0.3)")
print(f"  No importation:    {'YES':>12}  (self-sustaining endemic)")
print("=" * 65)
