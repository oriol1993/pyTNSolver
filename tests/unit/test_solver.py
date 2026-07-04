"""Solver correctness checks, cross-verified against the real Octave
TNSolver (see the numbers recorded below, captured by running
octave-cli against TNSolver_v0p9p3 directly)."""

import os

import pytest

import pyTNSolver
from pyTNSolver.solver import solve

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
GOLDEN_CASES = os.path.join(REPO_ROOT, "tests", "golden", "cases")


def test_steady_series_parallel_conduction_matches_octave():
    # tests/golden/cases/composite_wall_series_parallel/model.inp,
    # cross-checked against Octave:
    # T1=79.994, T2=20.006, Q100=Q103=40.012, Q101=0.019996, Q102=39.992
    m = pyTNSolver.load_inp(os.path.join(GOLDEN_CASES, "composite_wall_series_parallel", "model.inp"))
    solve(m, verbose=False)

    T = {n.label: n.T for n in m.nodes}
    assert T["1"] == pytest.approx(79.994, abs=1e-3)
    assert T["2"] == pytest.approx(20.006, abs=1e-3)

    Q = {c.label: c.Q for c in m.conductors}
    assert Q["100"] == pytest.approx(40.012, abs=1e-3)
    assert Q["101"] == pytest.approx(0.019996, abs=1e-5)
    assert Q["102"] == pytest.approx(39.992, abs=1e-3)
    assert Q["103"] == pytest.approx(40.012, abs=1e-3)

    # energy balance: series path must match the sum of the parallel legs
    assert Q["100"] == pytest.approx(Q["101"] + Q["102"], abs=1e-6)
    assert Q["100"] == pytest.approx(Q["103"], abs=1e-6)


def test_transient_lumped_mass_radiation_and_convection_matches_octave():
    # tests/unit/fixtures/lumped_transient.inp, cross-checked against Octave
    # (plain `convection` h*A conductor + `surfrad` radiation to a fixed
    # ambient node, transient cooldown from 96C over 100s in 5s steps):
    # t=10 -> 95.5631 C, t=100 -> 91.7648 C
    m = pyTNSolver.load_inp(os.path.join(FIXTURES, "lumped_transient.inp"))
    solve(m, verbose=False)

    by_time = dict(zip(m.time_history, m.T_history))
    node_index = m.find_node_index("1") - 1

    assert by_time[10.0][node_index] == pytest.approx(95.5631, abs=1e-3)
    assert by_time[100.0][node_index] == pytest.approx(91.7648, abs=1e-3)
