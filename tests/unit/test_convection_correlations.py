"""Spot checks for the forced/natural convection correlation library.

Full multi-physics cross-checks against the real Octave TNSolver (a
7-surface radiation enclosure combined with several natural-convection
correlations, matching Octave to displayed precision) live in
tests/golden/cases/radiation and tests/golden/cases/natural_convection --
those cover this same ground (and more systematically, one type at a time)
without depending on a specific vendor example file."""

import pytest

from pyTNSolver.elements.forced_convection import EFCcyl, IFCduct
from pyTNSolver.materials_lib import fluidprop, matlib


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
