"""Radiation conductors: radiation (script-F given directly) and surfrad
(small surface in a large enclosure, sF == emissivity).

Port of elmat_radiation.m / elpre_radiation.m (a no-op: sF is fixed
geometry+emissivity, not recomputed per iteration) / elpost_radiation.m.

The T^4 term is linearized about the current iterate (a Newton
linearization baked directly into the element matrix, so the generic
solver loop in solver.py never needs to know this conductor is nonlinear):

    Ti^4 - Tj^4 ~= (4*Ti_old^3)*Ti - (4*Tj_old^3)*Tj - 3*(Ti_old^4 - Tj_old^4)

which is exactly what elmat_radiation.m below implements, using the
current-iterate Tel as "old".
"""

from __future__ import annotations

import numpy as np

from .registry import register

# sigma is a MATLAB `global` in the original, resolved per unit system.
# Model.build()'s registry-binding step sets el.sigma on every conductor
# once, before elpre/elpost/elmat are ever called, so it's always available
# here as a plain attribute instead of hidden global state.


def elpre_radiation(el, mat, Tel):
    pass  # sF/A are fixed at parse/enclosure-generation time


def elmat_radiation(el, Tel):
    sigma = el.sigma
    sF = el.sF
    A = el.A
    Ti, Tj = Tel

    lhs = (4.0 * sigma * sF * A) * np.array([[Ti**3, -(Tj**3)], [-(Ti**3), Tj**3]])
    rhs = (3.0 * sigma * sF * A) * np.array([Ti**4 - Tj**4, -(Ti**4) + Tj**4]) - lhs @ np.array(Tel)
    return lhs, rhs


def elpost_radiation(el, Tel):
    sigma = el.sigma
    sF = el.sF
    A = el.A
    Ti, Tj = Tel

    Q = sigma * sF * A * (Ti**4 - Tj**4)
    el.Q = Q
    el.hr = sigma * sF * (Ti + Tj) * (Ti**2 + Tj**2)
    el.U = el.hr
    return Q


for _elst in (3, 4):  # radiation, surfrad
    register(_elst, elmat_radiation, elpre_radiation, elpost_radiation)
