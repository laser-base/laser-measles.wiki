# One Prompt, Three Models, One Calibration: LASER Measles via JENNER MCP

## The Actual Story

This entire session -- three calibrated biennial measles models, a comparative analysis, and the figures below -- was produced from a single starting prompt to Claude Code:

> "Using just the JENNER MCP services for laser-measles and laser-core to learn about LASER, create biennial measles models using all 3 base model types, and then use the documented calibration approach to calibrate the parameters for all 3 to produce similar but not identical results. Visualize and document the convergences and divergences."

No source code was read. No documentation PDFs were opened. The `jenner-measles-mcp` and `jenner-mcp` MCP services answered every API question interactively as the code was being written. The result is a principled comparison of `laser-measles`'s three model types -- **Biweekly (BWK)**, **Compartmental (CMP)**, and **Agent-Based (ABM)** -- all tuned to the same endemic regime, with their structural differences quantified.

That's the lede: **two MCP services + Claude Code + one prompt** produced working, calibrated, scientifically meaningful code in a single session.

---

## What the Three Models Are

`laser-measles` ships three distinct model types with very different performance and fidelity trade-offs:

- **Biweekly (BWK)**: A fast SIR stepping in 14-day ticks. Best for parameter sweeps over large spaces.
- **Compartmental (CMP)**: A daily SEIR. Best for deterministic outbreak timing and growth-rate estimation.
- **Agent-Based (ABM)**: A stochastic daily SEIR where individual agents can go extinct. Best when stochastic fadeout and critical community size matter.

## What We Were Trying to Show

Measles in large, partially-vaccinated populations produces **biennial cycles**: a large epidemic every two years, with a subdued off-year. This is driven by the two-year accumulation of susceptible births after a major epidemic depletes the immune pool. Getting all three model types to reproduce this behaviour -- at the *same effective reproduction number* -- is the prerequisite for any honest comparison.

## The Calibration

Our first runs produced annual cycles, not biennial. The culprit was the default importation rate re-seeding infections every year, preventing susceptible accumulation. Lowering importation to ~0.1/1k/yr allowed biennial dynamics to emerge.

We then calibrated each model with Optuna, jointly optimising beta and importation rate toward two targets:

- **Mean S/N ~= 0.117** (effective R0 ~= 8.5, matched across all three)
- **Biennial ratio >= 3x** (on-year peak at least 3x the off-year peak)

BWK was calibrated first (200 trials), then CMP (200 trials), then ABM, warm-started from CMP's best parameters. A two-phase ABM approach used 10-year search runs to explore the space, then a 20-year validation run for the best candidate.

## Convergences and Divergences

All three models hit the S/N target within +/- 0.002 -- confirming they're genuinely comparing the same epidemic regime. The biennial ratios diverged instructively: **BWK 3.6x, CMP 4.9x, ABM 7.1x**.

The ABM's higher ratio isn't a calibration failure. With low importation, agents genuinely go extinct in off-years; the off-year floor drops to zero, then importation re-seeds the next epidemic. This **extinction-recolonisation** dynamic produces higher peak-to-trough ratios than any deterministic model can achieve, because the floor isn't "small but continuous infectious" -- it's actually zero. Compartmental and biweekly models cannot represent this; they have a continuous infectious compartment that never fully empties.

## Why This Demonstration Matters

The calibration framework here gives you a principled way to set the same epidemic baseline across all three model types before asking comparative questions. The takeaway:

- Use **BWK** for fast sweeps over parameter space.
- Use **CMP** for precise outbreak timing and growth-rate estimation.
- Use **ABM** when stochastic fadeout, critical community size, or extinction-recolonisation dynamics are the question.

And the meta-takeaway: the JENNER MCP services plus Claude Code are sufficient to go from zero to three calibrated models in a single session, without ever opening a documentation PDF or reading source.

---

## Appendix: API Gotchas

A few sharp edges surfaced during the session that aren't obvious from the documentation. These are place the AI agent had to iterate a couple times to get perfect code.

- `VitalDynamicsProcess` must be the *first* component in an ABM component list or numba crashes at runtime.
- `ABMModel` accepts a raw polars DataFrame directly -- no `BaseScenario` wrapper needed.
- `StateTracker` returns a `StateArray` object that requires an explicit `np.array(..., dtype=float)` cast before arithmetic.
- The default importation rate (~1.0/1k/yr) is high enough to suppress biennial cycling; ~0.1/1k/yr is needed.

<img width="2847" alt="biennial_writeup" src="https://github.com/user-attachments/assets/a2b0b261-8088-4652-9307-4a4ef9dbfedd" />
