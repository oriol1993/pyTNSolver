"""Same model as model.inp, built with the Pythonic builder API instead."""

import pyTNSolver


def build_model() -> pyTNSolver.Model:
    m = pyTNSolver.Model(type="steady", units="SI", title="Verification: radiation (surfrad, direct script-F, enclosures)")

    m.add_conductor("c_surfrad", "surfrad", "hot1", "cold1", emissivity=0.8, A=0.02)
    m.add_conductor("c_direct", "radiation", "hot2", "cold2", sF=0.15, A=0.02)
    m.add_boundary_condition("fixed_T", T=400.0, nodes=["hot1", "hot2"])
    m.add_boundary_condition("fixed_T", T=27.0, nodes=["cold1", "cold2"])

    # Two-surface enclosure: infinite parallel plates (F12=F21=1, F11=F22=0).
    m.add_radiation_enclosure(
        labels=["s1", "s2"],
        emissivities=[0.3, 0.7],
        areas=[0.05, 0.05],
        view_factors=[[0.0, 1.0], [1.0, 0.0]],
    )
    m.add_boundary_condition("fixed_T", T=300.0, nodes=["s1"])
    m.add_boundary_condition("fixed_T", T=100.0, nodes=["s2"])

    # Three-surface enclosure: equilateral V-groove-like closed geometry.
    m.add_radiation_enclosure(
        labels=["t1", "t2", "t3"],
        emissivities=[0.2, 0.5, 0.9],
        areas=[0.04, 0.04, 0.04],
        view_factors=[[0.0, 0.5, 0.5], [0.5, 0.0, 0.5], [0.5, 0.5, 0.0]],
    )
    m.add_boundary_condition("fixed_T", T=500.0, nodes=["t1"])
    m.add_boundary_condition("fixed_T", T=300.0, nodes=["t2"])
    m.add_boundary_condition("fixed_T", T=100.0, nodes=["t3"])

    return m
