"""Conduction conductors: conduction, cylindrical, spherical.

Port of elmat_conduction.m / elpre_conduction.m / elpost_conduction.m.
cylindrical/spherical (elst 14/15) precompute an equivalent (A, L) at parse
time (see parser/conductors.py) and then reuse these same three functions,
exactly as the original's ``el(nel).elmat = @elmat_conduction`` binding for
all three types.
"""

from __future__ import annotations

import numpy as np

from ..materials_lib import kprop
from .registry import register


def elpre_conduction(el, mat, Tel):
    if el.matID:
        elT = (Tel[0] + Tel[1]) / 2.0
        el.k = kprop(mat[el.matID - 1], elT)


def elmat_conduction(el, Tel):
    coef = el.k * el.A / el.L
    lhs = coef * np.array([[1.0, -1.0], [-1.0, 1.0]])
    rhs = -lhs @ np.array(Tel)
    return lhs, rhs


def elpost_conduction(el, Tel):
    coef = el.k * el.A / el.L
    Q = coef * (Tel[0] - Tel[1])
    el.Q = Q
    el.U = el.k / el.L
    return Q


for _elst in (1, 14, 15):  # conduction, cylindrical, spherical
    register(_elst, elmat_conduction, elpre_conduction, elpost_conduction)
