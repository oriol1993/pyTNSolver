"""Same model as model.inp, built with the Pythonic builder API instead."""

import pyTNSolver


def build_model() -> pyTNSolver.Model:
    m = pyTNSolver.Model(type="steady", units="SI", title="Verification: qdot, Qsrc, heat_flux BC, advection, outflow")

    m.add_node("nq", rhocv=1000.0, volume=0.002)  # for qdot: Q = qdot*vol

    m.add_conductor("c_qdot", "conduction", "nq", "amb1", k=45.0, L=0.05, A=0.01)
    m.add_conductor("c_qsrc", "conduction", "nqsrc", "amb2", k=45.0, L=0.05, A=0.01)
    m.add_conductor("c_hflux", "conduction", "nhf", "amb3", k=45.0, L=0.05, A=0.01)
    m.add_conductor("c_adv", "advection", "hot1", "cold1", material="air", vel=2.0, A=0.01)
    m.add_conductor("c_out", "outflow", "hot2", "cold2", material="air", vel=2.0, A=0.01)

    m.add_source("qdot", qdot=50000.0, nodes=["nq"])
    m.add_source("Qsrc", Q=75.0, nodes=["nqsrc"])

    # Every fixed_T line here targets exactly one node -- see model.inp's
    # comment (and CHANGES.md) on the original's Qtot post-processing quirk.
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb1"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb2"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["amb3"])
    m.add_boundary_condition("heat_flux", q=8000.0, A=0.01, nodes=["nhf"])
    m.add_boundary_condition("fixed_T", T=80.0, nodes=["hot1"])
    m.add_boundary_condition("fixed_T", T=80.0, nodes=["hot2"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["cold1"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["cold2"])

    return m
