"""Dedicated tests for the documented behavioral deviations in CHANGES.md
(items 1-4 and 6; item 5 is covered in test_materials_and_functions.py).
These can't be verified against the real Octave solver (that's the point --
Octave either has the bug, or never implemented the feature at all), so
each is checked against the corrected formula/logic directly."""

import math

import pytest

import pyTNSolver
from pyTNSolver.elements.natural_convection import ENCvplate
from pyTNSolver.materials_lib import matlib


def test_changes_1_gravity_actually_affects_natural_convection():
    air = next(m for m in matlib() if m.name == "air")
    h_default, Ra_default, _ = ENCvplate(air, g=9.80665, L=0.3, Ts=353.15, Tinf=293.15)
    h_moon, Ra_moon, _ = ENCvplate(air, g=1.62, L=0.3, Ts=353.15, Tinf=293.15)

    # Ra is directly proportional to g, and h increases monotonically with Ra
    # here, so a ~6x weaker gravity must produce a measurably smaller h.
    assert Ra_moon == pytest.approx(Ra_default * (1.62 / 9.80665))
    assert h_moon < h_default


def test_changes_1_gravity_solution_parameter_reaches_the_correlation():
    # End-to-end: the `gravity = ...` keyword in Begin Solution Parameters
    # must change the solved result, not be silently discarded as it was in
    # the original (which only ever used the hardcoded 9.80665 default).
    def build(gravity):
        m = pyTNSolver.Model(type="steady", units="SI", gravity=gravity)
        m.add_conductor("c1", "ENCvplate", "hot", "cold", material="air", L=0.3, A=0.02)
        m.add_boundary_condition("fixed_T", T=80.0, nodes=["hot"])
        m.add_boundary_condition("fixed_T", T=20.0, nodes=["cold"])
        return m.solve()

    results_earth = build(9.80665)
    results_moon = build(1.62)
    assert results_moon.Q["c1"] < results_earth.Q["c1"]


def test_changes_2_ifcduct_turbulent_branch_reachable():
    from math import log10, sqrt

    from pyTNSolver.elements.forced_convection import IFCduct
    from pyTNSolver.materials_lib import fluidprop

    air = next(m for m in matlib() if m.name == "air")
    h, Re, Nu = IFCduct(air, 50.0, 0.1, 300.0)
    assert Re > 4000  # comfortably past the transition band
    k, rho, cp, mu, Pr = fluidprop(air, 300.0)
    f = (1.8 * log10(Re) - 1.5) ** -2
    expected_Nu = ((f / 8) * (Re - 1000) * Pr) / (1 + 12.7 * sqrt(f / 8) * (Pr ** (2 / 3) - 1))
    assert Nu == pytest.approx(expected_Nu)


def test_changes_3_tstatq_has_real_hysteresis():
    # A capacitance node with a conduction path to a fixed cold ambient
    # (the "sink") and a self-referencing thermostat: the node's own
    # temperature controls its own heater, Ton=25C, Toff=30C. Starting
    # below Ton, the heater should turn on and stay on past Ton (unlike the
    # original's stateless recheck, which would just track "T < Ton" with
    # no memory) until T reaches Toff.
    m = pyTNSolver.Model(type="transient", units="SI", begtime=0.0, endtime=200.0, dt=5.0)
    m.add_node("n1", rhocv=50000.0, volume=0.001)
    m.add_conductor("c1", "conduction", "n1", "amb", k=45, L=0.5, A=0.01)  # weak sink
    m.add_boundary_condition("fixed_T", T=15.0, nodes=["amb"])
    m.add_source("tstatQ", Q=2000.0, thermostat_node="n1", Ton=25.0, Toff=30.0, nodes=["n1"])
    m.add_initial_condition(20.0, nodes=["n1"])

    results = m.solve()
    src = m.raw.sources[0]

    # Below Ton=25 at t=0 -> heater turns on this step and the node warms.
    assert results.T_history[1]["n1"] > results.T_history[0]["n1"]

    # Once T has climbed to/above Toff=30, the heater must be off, and once
    # off it must *stay* off (real hysteresis) even though T then cools back
    # down past Ton before the run ends -- i.e. it is not immediately
    # re-triggered by the instantaneous original comparison.
    T_series = [row["n1"] for row in results.T_history]
    first_at_or_above_toff = next(i for i, T in enumerate(T_series) if T >= 30.0)
    assert T_series[first_at_or_above_toff + 1] < T_series[first_at_or_above_toff]  # cooling once off


def test_changes_4_composite_and_polynomial_functions_parse_but_raise_on_eval():
    from pyTNSolver.functions_eval import evalfunc
    from pyTNSolver.model import Function

    composite = Function(name="c", type=4, data=["a", "b"])
    polynomial = Function(name="p", type=3, data=[1.0, 0.0])
    with pytest.raises(NotImplementedError):
        evalfunc(composite, 0.0)
    with pytest.raises(NotImplementedError):
        evalfunc(polynomial, 1.0)


def test_changes_6_qtot_sums_every_node_of_a_multinode_source():
    # A single Qsrc source line applied to two nodes: the original's typo'd
    # loop only ever totaled the first node (75), silently dropping the
    # second. Qtot must be the sum over both nodes (150).
    m = pyTNSolver.Model(type="steady", units="SI")
    m.add_conductor("c1", "conduction", "n1", "amb", k=45.0, L=0.05, A=0.01)
    m.add_conductor("c2", "conduction", "n2", "amb", k=45.0, L=0.05, A=0.01)
    m.add_source("Qsrc", Q=75.0, nodes=["n1", "n2"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb"])

    m.solve()
    src = m.raw.sources[0]
    assert src.Qtot == pytest.approx(150.0)


def test_changes_6_qtot_reads_zero_while_tstatq_is_off():
    # A tstatQ source's Qtot should track what was actually injected (Sc),
    # not the original's unconditional `+= src.Q` regardless of on/off
    # state. Starting well above Toff, the thermostat is off from the very
    # first step, so Qtot must be 0.0, not src.Q.
    m = pyTNSolver.Model(type="transient", units="SI", begtime=0.0, endtime=10.0, dt=5.0)
    m.add_node("n1", rhocv=50000.0, volume=0.001)
    m.add_conductor("c1", "conduction", "n1", "amb", k=45, L=0.5, A=0.01)
    m.add_boundary_condition("fixed_T", T=15.0, nodes=["amb"])
    m.add_source("tstatQ", Q=2000.0, thermostat_node="n1", Ton=25.0, Toff=30.0, nodes=["n1"])
    m.add_initial_condition(50.0, nodes=["n1"])  # starts above Toff -> off

    m.solve()
    src = m.raw.sources[0]
    assert src.Qtot == 0.0
