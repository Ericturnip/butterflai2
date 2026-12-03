# Week 02 — Fitting the emergence rate in 1D

**Phase A — Classical**

> Can we recover the sunspot-number bell curve as the rate of a Poisson process?

## Concepts

- The point-process log-likelihood on event times, and why the integral term is not optional
- Candidate shapes for the rate λ(s) on the wing-aligned coordinate `s`
- **Thinning** simulation: generate data from a known rate, fit it, recover the parameters, then break the fitter on purpose
- **Time-rescaling**: transform event times with the fitted cumulative rate; a correct model gives Exp(1) gaps
- QQ plots as the goodness-of-fit test

## Deliverable

A 1D rate fit for each hemispheric cycle, validated on simulated data and checked with a time-rescaling QQ plot.

## Notes

- Fits are per hemispheric cycle and independent this week. Pooling comes later.

## Notebook

_Released at the start of the week._ Task numbering continues from the previous week.

## Saved submission — 2026-12-01

[`02_rate_1d.ipynb`](02_rate_1d.ipynb) contains Tasks 10–19, populated with assistant help at the student's
request. All 53 code cells were executed, with eight embedded figures and no recorded errors. The original
teaching template remains in `weeks/week_02/`.

The run fits the 18 development hemicycles on the fixed window `s ∈ [−6, +11]` years; cycles 16, 20 and 22
remain withheld. In-sample NLL improves from −164.57 to −203.87 nats per hemicycle-year. The pooled,
day-jittered gamma KS statistic is 0.0139, and 11 of 18 onset estimates reach the window boundary. The
notebook includes the simulation recovery, deliberate failure demonstrations, onset profiles, and
interpretation caveats. Its results section is computed from the saved run.

The selected results discussion was wrapped up on 2026-12-03. See
[`vocal_handoff.md`](vocal_handoff.md) for the student's explanations, corrected misconceptions and
remaining concepts. This was a retrospective discussion after execution; no pre-run predictions or
completion of every vocal-prompt exercise are claimed.

Verification: `python -m pytest submissions/weeks/week_02/test_rate_1d.py -q` passes all 14 checks.
The original mixed local checkout reports 22 passed and one unrelated failure in its Week 4 work:
`CatalogTests.test_width_plot_accepts_supplied_figure_three_calls` calls `draw_width` without the required
`a_hc` and `a_ref` arguments. Week 4 files were not changed during this task.

The isolated publication checkout, based on the current `origin/main` plus these four Week 2
submission files, passes its full discovered suite: 14 tests. The unrelated local Week 4 edits and
untracked test are excluded from this submission.
