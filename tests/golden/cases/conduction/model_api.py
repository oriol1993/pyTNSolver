"""Same model as model.inp, built with the Pythonic builder API instead."""

import pyTNSolver


def build_model() -> pyTNSolver.Model:
    m = pyTNSolver.Model(type="steady", units="SI", title="Verification: conduction, cylindrical, spherical")

    m.add_conductor("c_k", "conduction", "hot1", "cold1", k=45.0, L=0.1, A=0.01)
    m.add_conductor("c_mat", "conduction", "hot2", "cold2", material="steel", L=0.1, A=0.01)
    m.add_conductor("c_cyl", "cylindrical", "hot3", "cold3", k=45.0, ri=0.01, ro=0.02, cylL=1.0)
    m.add_conductor("c_sph", "spherical", "hot4", "cold4", k=45.0, ri=0.01, ro=0.02)

    m.add_boundary_condition("fixed_T", T=100.0, nodes=["hot1", "hot2", "hot3", "hot4"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["cold1", "cold2", "cold3", "cold4"])

    return m
