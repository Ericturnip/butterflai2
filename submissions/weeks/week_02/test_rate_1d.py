"""Numerical contract checks without loading the catalog or executing the full notebook."""
import ast
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose, assert_array_equal
from scipy.integrate import cumulative_trapezoid, trapezoid
from scipy.optimize import minimize
from scipy.stats import gamma, kstest


@pytest.fixture(scope="module")
def ns():
    path = Path(__file__).with_name("02_rate_1d.ipynb")
    if not path.exists():
        path = Path(__file__).resolve().parents[3] / "weeks/week_02/02_rate_1d.ipynb"
    notebook = json.loads(path.read_text())
    scope = dict(np=np, pd=pd, trapezoid=trapezoid,
                 cumulative_trapezoid=cumulative_trapezoid, minimize=minimize,
                 S_A=-6.0, S_B=11.0, S_MESH=np.linspace(-6.0, 11.0, 4001),
                 ONE_DAY=1.0 / 365.25)
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        tree = ast.parse("".join(cell["source"]))
        definitions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
        exec(compile(ast.Module(body=definitions, type_ignores=[]), str(path), "exec"), scope)
    return scope


def function(ns, name):
    assert name in ns, f"{name} has not been implemented"
    return ns[name]


def test_likelihood_penalizes_full_window_and_handles_no_events(ns):
    ll = function(ns, "log_likelihood")
    rate = lambda s: np.full_like(np.asarray(s, float), 2.0)
    assert_allclose(ll([1.0, 3.0], rate), 2.0 * np.log(2.0) - 34.0)
    assert_allclose(ll([], rate), -34.0)
    assert_allclose(ll([1.0, 3.0], rate, np.linspace(0, 5, 101)),
                    2.0 * np.log(2.0) - 10.0)


@pytest.mark.parametrize("bad", [0.0, -1.0, np.inf, np.nan])
def test_likelihood_rejects_impossible_observed_events(ns, bad):
    ll = function(ns, "log_likelihood")
    assert ll([1.0], lambda s: np.full_like(np.asarray(s, float), bad)) == -np.inf


def test_likelihood_rejects_negative_rate_between_events(ns):
    ll = function(ns, "log_likelihood")
    assert ll([0.0], lambda s: np.where(np.asarray(s) > 1, -1.0, 2.0)) == -np.inf


def test_parameterization_matches_hand_values_and_preserves_support(ns):
    unpack = function(ns, "unpack")
    assert_allclose(unpack([0.0, np.log(2), np.log(3), 0.0], -4.0), [1, 2, 4, -5])
    for z in [-1000.0, 1000.0]:
        assert -6.0 < unpack([0, 0, 0, z], -4.0)[3] < -4.0
    rate = function(ns, "gamma_rate")
    assert_allclose(rate([-6, -5, -4], [0, np.log(2), np.log(3), 0], -4),
                    [0, 0, np.exp(-0.5)])


def test_thinning_is_reproducible_and_retains_all_at_the_bound(ns):
    simulate = function(ns, "simulate_by_thinning")
    fn = lambda s: np.full_like(s, 10.0)
    result = simulate(fn, 10.0, 0.0, 2.0, np.random.default_rng(12))
    again = simulate(fn, 10.0, 0.0, 2.0, np.random.default_rng(12))
    for a, b in zip(result, again):
        assert_array_equal(a, b)
    kept, proposed, mask = result
    assert_array_equal(kept, proposed)
    assert mask.all() and np.all(np.diff(kept) >= 0)
    assert np.all((kept >= 0) & (kept <= 2))


def test_thinning_rejects_invalid_acceptance_probabilities(ns):
    simulate = function(ns, "simulate_by_thinning")
    for bad in [11.0, -1.0, np.nan]:
        with pytest.raises(ValueError):
            simulate(lambda s: np.full_like(s, bad), 10.0, 0, 2, np.random.default_rng(12))


def test_thinned_counts_have_poisson_mean_and_variance(ns):
    simulate = function(ns, "simulate_by_thinning")
    rng = np.random.default_rng(123)
    counts = [len(simulate(lambda s: 5.0 * s, 10, 0, 2, rng)[0]) for _ in range(1000)]
    assert abs(np.mean(counts) - 10) < 0.4
    assert abs(np.var(counts, ddof=1) - 10) < 1.5


def test_compensator_includes_first_gap_sorts_and_keeps_ties_without_rng(ns):
    gaps = function(ns, "rescaled_gaps")
    rate = lambda s: np.full_like(np.asarray(s, float), 2.0)
    assert_allclose(gaps([-3.0, -5.0, -5.0], rate), [2.0, 0.0, 4.0])
    assert gaps([], rate).size == 0
    assert np.all(gaps([-5.0, -5.0], rate, np.random.default_rng(4)) > 0)


def test_ks_uses_both_sides_of_steps_and_matches_scipy(ns):
    ks = function(ns, "ks_vs_exp1")
    for sample in [np.array([0, 0, 1, 7]), np.array([0.01, 0.02]),
                   np.array([2, 3]), np.random.default_rng(7).exponential(size=200)]:
        assert_allclose(ks(sample), kstest(sample, "expon").statistic, atol=1e-14)
    assert_allclose(ks([0, 0]), 1.0)


def test_gamma_fit_recovers_identifiable_shape_and_count_on_synthetic_times(ns):
    fit = function(ns, "fit_hemicycle")
    grid = np.linspace(-6, 11, 4001)
    # Deterministic quantiles of a known rate: independently specified peak at 0 and width 3.
    events = gamma.ppf((np.arange(800) + 0.5) / 800, a=4, loc=-4.5, scale=1.5)
    events = events[events < 11]
    q, first = fit(events[::-1])
    a, theta, k, onset = function(ns, "unpack")(q, first)
    assert first == events.min()
    assert_allclose(trapezoid(function(ns, "gamma_rate")(grid, q, first), grid),
                    len(events), atol=0.01)
    assert abs(onset + (k - 1) * theta) < 0.15
    assert abs(np.sqrt(k) * theta - 3) < 0.15


def test_profile_reoptimizes_other_parameters_at_fixed_onsets(ns):
    profile = function(ns, "profile_onset")
    events = gamma.ppf((np.arange(500) + 0.5) / 500, a=4, loc=-4.5, scale=1.5)
    events = events[events < 11]
    result = profile(events, [-4.5, -4.0])
    assert len(result) == 2
    for _, row in result.iterrows():
        unit = ns["gamma_rate_parts"](ns["S_MESH"], 1, row.theta, row.k, row.s_onset)
        scale = len(events) / trapezoid(unit, ns["S_MESH"])
        ll = ns["log_likelihood"](events, lambda s: ns["gamma_rate_parts"](
            s, scale, row.theta, row.k, row.s_onset))
        assert_allclose(row.nll, -ll, atol=1e-4)
        assert_allclose(row.s_peak, row.s_onset + (row.k - 1) * row.theta)
