"""Same model as model.inp, built with the Pythonic builder API instead."""

import pyTNSolver


def build_model() -> pyTNSolver.Model:
    m = pyTNSolver.Model(type="steady", units="SI", title="Verification: forced convection correlations")

    m.add_conductor("c_conv", "convection", "Ts0", "Tinf0", h=12.0, A=0.01)
    m.add_conductor("c_efccyl", "EFCcyl", "Ts1", "Tinf1", material="air", vel=5.0, D=0.02, A=0.01)
    m.add_conductor("c_efcdiam", "EFCdiamond", "Ts2", "Tinf2", material="air", vel=15.0, D=0.03, A=0.01)
    m.add_conductor("c_efcjet", "EFCimpjet", "Ts3", "Tinf3", material="air", vel=10.0, D=0.01, H=0.05, r=0.03)
    m.add_conductor("c_efcpl_lam", "EFCplate", "Ts4", "Tinf4", material="air", vel=2.0, xbeg=0.0, xend=0.1, A=0.01)
    m.add_conductor("c_efcpl_tur", "EFCplate", "Ts5", "Tinf5", material="air", vel=50.0, xbeg=0.0, xend=2.0, A=0.01)
    m.add_conductor("c_efcpl_mix", "EFCplate", "Ts6", "Tinf6", material="air", vel=50.0, xbeg=0.1, xend=2.0, A=0.01)
    m.add_conductor("c_efcpl_alt", "EFCplate", "Ts7", "Tinf7", material="air", vel=50.0, xbeg=0.3, xend=2.0, A=0.01)
    m.add_conductor("c_efcsph", "EFCsphere", "Ts8", "Tinf8", material="air", vel=5.0, D=0.02)
    m.add_conductor("c_ifc_lam", "IFCduct", "Ts9", "Tinf9", material="air", vel=0.5, D=0.05, A=0.01)
    m.add_conductor("c_ifc_trn", "IFCduct", "Ts10", "Tinf10", material="air", vel=1.3, D=0.05, A=0.01)

    hot_nodes = [f"Ts{i}" for i in range(11)]
    cold_nodes = [f"Tinf{i}" for i in range(11)]
    m.add_boundary_condition("fixed_T", T=80.0, nodes=hot_nodes)
    m.add_boundary_condition("fixed_T", T=20.0, nodes=cold_nodes)

    return m
