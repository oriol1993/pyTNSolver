"""Convection conductors.

Port of elmat_convection.m / elpre_convection.m / elpost_convection.m.
``elmat_convection``/``elpost_convection`` are shared by every convection
variant in the original (plain ``convection`` with a user-given h, and every
forced/natural convection correlation in elements/forced_convection.py and
elements/natural_convection.py) -- only ``elpre`` differs per type, since
that's where each correlation computes h. Exported here so those modules can
reuse them, exactly like the original's repeated
``el(nel).elmat = @elmat_convection; el(nel).elpost = @elpost_convection;``
bindings.
"""

from __future__ import annotations

import numpy as np

from .registry import register


def elpre_convection(el, mat, Tel):
    pass  # h is user-specified directly; nothing to precompute


def elmat_convection(el, Tel):
    coef = el.h * el.A
    lhs = coef * np.array([[1.0, -1.0], [-1.0, 1.0]])
    rhs = -lhs @ np.array(Tel)
    return lhs, rhs


def elpost_convection(el, Tel):
    coef = el.h * el.A
    Q = coef * (Tel[0] - Tel[1])
    el.Q = Q
    el.U = el.h
    return Q


register(2, elmat_convection, elpre_convection, elpost_convection)  # plain convection
