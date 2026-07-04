"""Confirm models built via the Pythonic builder API (pyTNSolver.Model)
match the same model parsed from an equivalent .inp file."""

import os

import pytest

import pyTNSolver

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_api_built_model_matches_inp_equivalent():
    inp_model = pyTNSolver.load_inp(os.path.join(REPO_ROOT, "tests", "golden", "cases", "composite_wall_series_parallel", "model.inp"))
    from pyTNSolver.solver import solve

    solve(inp_model, verbose=False)
    inp_T = {n.label: n.T for n in inp_model.nodes}
    inp_Q = {c.label: c.Q for c in inp_model.conductors}

    m = pyTNSolver.Model(type="steady", units="SI")
    m.add_conductor("100", "conduction", "Tin", "1", k=1.0, L=1.0, A=2.0)
    m.add_conductor("101", "conduction", "1", "2", k=0.001, L=3.0, A=1.0)
    m.add_conductor("102", "conduction", "1", "2", k=2.0, L=3.0, A=1.0)
    m.add_conductor("103", "conduction", "2", "Tout", k=1.0, L=1.0, A=2.0)
    m.add_boundary_condition("fixed_T", T=100.0, nodes=["Tin"])
    m.add_boundary_condition("fixed_T", T=0.0, nodes=["Tout"])
    results = m.solve()

    for label, value in inp_T.items():
        assert results.T[label] == pytest.approx(value, abs=1e-9)
    for label, value in inp_Q.items():
        assert results.Q[label] == pytest.approx(value, abs=1e-9)


def test_model_from_inp_matches_load_inp():
    direct = pyTNSolver.load_inp(os.path.join(REPO_ROOT, "tests", "golden", "cases", "composite_wall_series_parallel", "model.inp"))
    from pyTNSolver.solver import solve

    solve(direct, verbose=False)

    wrapped = pyTNSolver.Model.from_inp(os.path.join(REPO_ROOT, "tests", "golden", "cases", "composite_wall_series_parallel", "model.inp"))
    results = wrapped.solve()

    for node in direct.nodes:
        assert results.T[node.label] == pytest.approx(node.T, abs=1e-9)


def test_material_and_material_based_conduction():
    m = pyTNSolver.Model(type="steady", units="SI")
    m.add_conductor("c1", "conduction", "hot", "cold", material="steel", L=0.01, A=1.0)
    m.add_boundary_condition("fixed_T", T=100.0, nodes=["hot"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["cold"])
    results = m.solve()

    assert results.T["hot"] == pytest.approx(100.0)
    assert results.T["cold"] == pytest.approx(20.0)
    assert results.Q["c1"] > 0  # heat flows from hot to cold


def test_transient_lumped_mass_via_api_matches_octave_verified_inp_case():
    # Same physical case as tests/unit/fixtures/lumped_transient.inp
    # (cross-checked against Octave there): t=100 -> 91.7648 C.
    m = pyTNSolver.Model(type="transient", units="SI", begtime=0.0, endtime=100.0, dt=5.0)
    m.add_node("1", rhocv=3925000.0, volume=6.2892e-05)
    m.add_conductor("conv", "convection", "1", "Tinf", h=12.0, A=0.0076)
    m.add_conductor("rad", "surfrad", "1", "Tinf", emissivity=0.95, A=0.0076)
    m.add_boundary_condition("fixed_T", T=25.0, nodes=["Tinf"])
    m.add_initial_condition(96.0, nodes=["1"])

    results = m.solve()
    assert results.T_history[-1]["1"] == pytest.approx(91.7648, abs=1e-3)


def test_qdot_source_via_api():
    m = pyTNSolver.Model(type="steady", units="SI")
    m.add_node("1", material="steel", volume=0.001)
    m.add_conductor("c1", "conduction", "1", "amb", k=45, L=0.1, A=0.01)
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb"])
    m.add_source("qdot", qdot=1000.0, nodes=["1"])
    results = m.solve()

    # steady energy balance: conductor Q must equal the volumetric source total
    assert results.Q["c1"] == pytest.approx(1000.0 * 0.001, abs=1e-6)
