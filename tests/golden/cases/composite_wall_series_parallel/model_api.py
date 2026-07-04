"""Same model as model.inp, built with the Pythonic builder API instead."""

import pyTNSolver


def build_model() -> pyTNSolver.Model:
    m = pyTNSolver.Model(
        type="steady", units="SI",
        title="Composite wall: two parallel conduction paths between two series walls",
    )
    m.add_conductor("100", "conduction", "Tin", "1", k=1.0, L=1.0, A=2.0)
    m.add_conductor("101", "conduction", "1", "2", k=0.001, L=3.0, A=1.0)
    m.add_conductor("102", "conduction", "1", "2", k=2.0, L=3.0, A=1.0)
    m.add_conductor("103", "conduction", "2", "Tout", k=1.0, L=1.0, A=2.0)
    m.add_boundary_condition("fixed_T", T=100.0, nodes=["Tin"])
    m.add_boundary_condition("fixed_T", T=0.0, nodes=["Tout"])
    return m
