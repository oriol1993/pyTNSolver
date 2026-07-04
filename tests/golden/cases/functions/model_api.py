"""Same model as model.inp, built with the Pythonic builder API instead."""

import numpy as np

import pyTNSolver
from pyTNSolver.model import Function


def build_model() -> pyTNSolver.Model:
    m = pyTNSolver.Model(
        type="transient",
        units="SI",
        title="Verification: function types (constant, time table, time spline) driving sources and BCs",
        begtime=0.0,
        endtime=50.0,
        dt=10.0,
    )

    for label in ("n_const", "n_table", "n_spline", "n_bcflux", "n_follow"):
        m.add_node(label, rhocv=50000.0, volume=0.001)

    m.add_conductor("c_const", "conduction", "n_const", "amb1", k=45.0, L=0.05, A=0.01)
    m.add_conductor("c_table", "conduction", "n_table", "amb2", k=45.0, L=0.05, A=0.01)
    m.add_conductor("c_spline", "conduction", "n_spline", "amb3", k=45.0, L=0.05, A=0.01)
    m.add_conductor("c_bcflux", "conduction", "n_bcflux", "amb5", k=45.0, L=0.05, A=0.01)
    m.add_conductor("c_follow", "conduction", "n_follow", "envA", k=45.0, L=0.05, A=0.01)

    m.add_function(Function(name="qconst", indvar=0, type=0, data=50000.0))
    m.add_function(
        Function(name="qtable", indvar=1, type=1, data=np.array([[0.0, 0.0], [25.0, 60000.0], [50.0, 20000.0]]))
    )
    m.add_function(
        Function(name="qspline", indvar=1, type=2, data=np.array([[0.0, 0.0], [25.0, 60000.0], [50.0, 20000.0]]))
    )
    m.add_function(Function(name="qflux", indvar=1, type=1, data=np.array([[0.0, 500.0], [50.0, 1500.0]])))
    m.add_function(Function(name="Tenv", indvar=1, type=1, data=np.array([[0.0, 20.0], [50.0, 80.0]])))

    m.add_source("qdot", qdot="qconst", nodes=["n_const"])
    m.add_source("qdot", qdot="qtable", nodes=["n_table"])
    m.add_source("qdot", qdot="qspline", nodes=["n_spline"])

    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb1"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb2"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb3"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb5"])
    m.add_boundary_condition("heat_flux", q="qflux", A=0.01, nodes=["n_bcflux"])
    m.add_boundary_condition("fixed_T", T="Tenv", nodes=["envA"])

    return m
