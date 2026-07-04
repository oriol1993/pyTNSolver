"""Edge cases in solver mechanics: FCuser resolved from an .inp file (not
just the builder API), and the non-convergence warning path."""

import os

import pytest

import pyTNSolver
from pyTNSolver.elements.user_correlation import register_user_correlation
from pyTNSolver.errors import ModelError
from pyTNSolver.solver import solve

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def _my_fc(mat, T1, T2, params):
    return params[0], 0.0, 0.0  # constant h, ignoring Re/Nu for this test


def test_fcuser_resolved_from_inp_file():
    register_user_correlation("my_fc", _my_fc)
    m = pyTNSolver.load_inp(os.path.join(FIXTURES, "user_correlation.inp"))
    solve(m, verbose=False)

    c = next(c for c in m.conductors if c.label == "c_fc")
    assert c.h == pytest.approx(25.0)
    assert c.Q == pytest.approx(25.0 * 0.01 * (100.0 - 20.0))


def test_unregistered_user_correlation_raises_clear_error():
    m = pyTNSolver.load_inp(os.path.join(FIXTURES, "user_correlation.inp"))
    # Reset registration to simulate a model referencing a function that
    # was never registered in this process.
    from pyTNSolver.elements.user_correlation import USER_CORRELATIONS

    saved = USER_CORRELATIONS.pop("my_fc", None)
    try:
        m2 = pyTNSolver.RawModel()
        m2.spar = m.spar
        m2.conductors = m.conductors
        m2.nodes = m.nodes
        m2.materials = m.materials
        for c in m2.conductors:
            c.elmat = c.elpre = c.elpost = None
            c.function = None
        with pytest.raises(ModelError, match="Cannot locate"):
            m2.build()
    finally:
        if saved is not None:
            USER_CORRELATIONS["my_fc"] = saved


def test_nonconvergence_warning_does_not_crash(capsys):
    # "mid" is a free (non-Dirichlet) node driven by radiation on one side
    # and a qdot source on the other, so the nonlinear solve has real work
    # to do -- with maxit=1 it must warn and stop, not raise or hang.
    m = pyTNSolver.Model(type="steady", units="SI")
    m.add_node("mid", material="steel", volume=0.001)
    m.add_conductor("c1", "surfrad", "mid", "cold", emissivity=0.8, A=0.02)
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["cold"])
    m.add_source("qdot", qdot=500000.0, nodes=["mid"])
    m.raw.spar.maxit = 1  # force the iteration cap on a genuinely nonlinear model

    results = m.solve(verbose=True)  # must warn, not raise
    captured = capsys.readouterr()
    assert "exceeded their limit" in captured.out
    assert "mid" in results.T  # still produced *a* result, just unconverged
