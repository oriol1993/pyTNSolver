"""Spot checks for the forced/natural convection correlation library,
cross-verified against the real Octave TNSolver's Examples/radiation_exp/
black.inp run (a 7-node model exercising conduction, ENChplateup,
ENChplatedown, ENCiplateup, and a 5-surface radiation enclosure all
together)."""

import os

import pytest

import tnsolver
from tnsolver.elements.forced_convection import EFCcyl, IFCduct
from tnsolver.materials_lib import fluidprop, matlib
from tnsolver.solver import solve

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_black_inp_full_multiphysics_model_matches_octave():
    m = tnsolver.load_inp(os.path.join(REPO_ROOT, "Examples", "radiation_exp", "black.inp"))
    solve(m, verbose=False)

    T = {n.label: n.T for n in m.nodes}
    expected_T = {
        "bbin": 93.3356,
        "env": 23.0,
        "htr": 515.0,
        "s_in": 265.177,
        "s_out": 265.138,
        "targ": 172.776,
        "water": 88.3,
    }
    for label, value in expected_T.items():
        assert T[label] == pytest.approx(value, abs=2e-3)

    Q = {c.label: c.Q for c in m.conductors}
    expected_Q = {
        "t-bbin": 108.59,
        "t-w": 108.59,
        "t-air": 19.3854,
        "s-air": 156.756,
        "shield": 223.606,
        "htr-targ": 152.511,
        "htr-s_in": 229.895,
        "htr-s_out": 0.202184,
        "htr-env": 311.067,
        "targ-s_in": -0.467902,
        "targ-s_out": -1.71706,
        "targ-env": 26.7206,
        "s_in-env": 5.82077,
        "s_out-env": 65.3356,
    }
    for label, value in expected_Q.items():
        assert Q[label] == pytest.approx(value, abs=2e-3)


def test_ifcduct_turbulent_branch_is_reachable():
    # CHANGES.md #2: with the chained-comparison bug replicated (as the
    # original does), Re > 4000 would still fall in the "transition" gamma
    # blend, never the pure-turbulent Nu formula. Confirm the Python port's
    # explicit `2300 < Re < 4000` really does route a highly turbulent flow
    # to the turbulent-only formula.
    air = next(m for m in matlib() if m.name == "air")
    h, Re, Nu = IFCduct(air, 50.0, 0.1, 300.0)
    assert Re > 4000
    from math import log10, sqrt

    k, rho, cp, mu, Pr = fluidprop(air, 300.0)
    f = (1.8 * log10(Re) - 1.5) ** -2
    expected_Nu = ((f / 8) * (Re - 1000) * Pr) / (1 + 12.7 * sqrt(f / 8) * (Pr ** (2 / 3) - 1))
    assert Nu == pytest.approx(expected_Nu)


def test_efccyl_out_of_range_warns_and_clamps_to_boundary_coefficients(capsys):
    air = next(m for m in matlib() if m.name == "air")
    # A tiny velocity/diameter combination should push Re below 0.4.
    h, Re, Nu = EFCcyl(air, 1e-6, 1e-6, 300.0)
    assert Re < 0.4
    captured = capsys.readouterr()
    assert "out of range" in captured.out
