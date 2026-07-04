"""Same model as model.inp, built with the Pythonic builder API instead."""

import pyTNSolver


def build_model() -> pyTNSolver.Model:
    m = pyTNSolver.Model(type="steady", units="SI", title="Verification: natural convection correlations")

    m.add_conductor("c_enchcyl", "ENChcyl", "Ts0", "Tinf0", material="air", D=0.05, A=0.01)
    m.add_conductor("c_enchpu_hot", "ENChplateup", "Ts1h", "Tinf1h", material="air", L=0.1, A=0.01)
    m.add_conductor("c_enchpu_cld", "ENChplateup", "Ts1c", "Tinf1c", material="air", L=0.1, A=0.01)
    m.add_conductor("c_enchpd_hot", "ENChplatedown", "Ts2h", "Tinf2h", material="air", L=0.1, A=0.01)
    m.add_conductor("c_enchpd_cld", "ENChplatedown", "Ts2c", "Tinf2c", material="air", L=0.1, A=0.01)
    m.add_conductor("c_encvplate", "ENCvplate", "Ts3", "Tinf3", material="air", L=0.3, A=0.01)
    m.add_conductor("c_enciu_stb", "ENCiplateup", "Ts4s", "Tinf4s", material="air", H=0.2, L=0.1, theta=30.0, A=0.01)
    m.add_conductor("c_enciu_uns", "ENCiplateup", "Ts4u", "Tinf4u", material="air", H=0.2, L=0.1, theta=30.0, A=0.01)
    m.add_conductor("c_encid_stb", "ENCiplatedown", "Ts5s", "Tinf5s", material="air", H=0.2, L=0.1, theta=30.0, A=0.01)
    m.add_conductor("c_encid_uns", "ENCiplatedown", "Ts5u", "Tinf5u", material="air", H=0.2, L=0.1, theta=30.0, A=0.01)
    m.add_conductor("c_encsphere", "ENCsphere", "Ts6", "Tinf6", material="air", D=0.05)
    m.add_conductor("c_incv_ar1", "INCvenc", "T7a", "T7b", material="air", W=0.05, H=0.075, A=0.01)
    m.add_conductor("c_incv_ar5", "INCvenc", "T8a", "T8b", material="air", W=0.02, H=0.15, A=0.01)
    m.add_conductor("c_incv_ar20", "INCvenc", "T9a", "T9b", material="air", W=0.015, H=0.3, A=0.01)

    m.add_boundary_condition(
        "fixed_T",
        T=80.0,
        nodes=["Ts0", "Ts1h", "Ts2h", "Ts3", "Ts4u", "Ts5s", "Ts6", "T7a", "T8a", "T9a", "Tinf1c", "Tinf2c", "Tinf4s", "Tinf5u"],
    )
    m.add_boundary_condition(
        "fixed_T",
        T=20.0,
        nodes=["Tinf0", "Tinf1h", "Tinf2h", "Tinf3", "Tinf4u", "Tinf5s", "Tinf6", "T7b", "T8b", "T9b", "Ts1c", "Ts2c", "Ts4s", "Ts5u"],
    )

    return m
