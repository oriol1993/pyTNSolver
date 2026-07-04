"""Unit system labels for report/CSV headers. Port of setunits.m.

As established in Model.build()/solver.py, `units = SI|US` is label-only in
the original -- no numeric conversion happens anywhere in the solve path
(the original's `conv.*` factors are computed but never consumed). Only the
label strings are reproduced here; see CHANGES.md.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class UnitLabels:
    time: str
    L: str
    A: str
    V: str
    k: str
    rho: str
    cp: str
    visc: str
    h: str
    sigma: str
    Tabs: str
    T: str
    Q: str
    q: str
    qdot: str
    vel: str
    a: str


_SI = UnitLabels(
    time="s", L="m", A="m^2", V="m^3", k="W/m-K", rho="kg/m^3", cp="J/kg-K",
    visc="Pa-s", h="W/m^2-K", sigma="W/m^2-K^4", Tabs="K", T="C", Q="W",
    q="W/m^2", qdot="W/m^3", vel="m/s", a="m/s^2",
)

_US = UnitLabels(
    time="hr", L="ft", A="ft^2", V="ft^3", k="Btu/hr-ft-R", rho="lbm/ft^3",
    cp="Btu/lbm-R", visc="lbm-ft/hr", h="Btu/hr-ft^2-R", sigma="Btu/hr-ft^2-R^4",
    Tabs="R", T="F", Q="Btu/hr", q="Btu/hr-ft^2", qdot="Btu/hr-ft^3",
    vel="ft/hr", a="ft/hr^2",
)


def setunits(name: str) -> UnitLabels:
    key = name.strip().upper()
    if key == "SI":
        return _SI
    if key == "US":
        return _US
    raise ValueError(f"setunits: Unknown units name: {name}")
