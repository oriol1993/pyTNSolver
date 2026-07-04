"""Advection conductors: advection and outflow.

Port of elmat_advection.m / elmat_outflow.m / elpre_advection.m /
elpost_advection.m. Both types share elpre/elpost (mass flow rate and
specific heat evaluated the same way); only the element matrix differs --
``outflow`` adds an extra `+mdot` sink term at node 2, modeling flow that
leaves the network to an implicit ambient/sink rather than returning
anywhere. Both are an upwind ("donor cell") advection scheme: the full
enthalpy flux leaves whichever node is upstream and enters the downstream
one, with no artificial diffusion.
"""

from __future__ import annotations

import numpy as np

from ..materials_lib import rhoCpprop
from .registry import register


def elpre_advection(el, mat, Tel):
    U = el.vel
    elT = Tel[0] if U >= 0.0 else Tel[1]  # upwind node temperature for properties
    rho, cp = rhoCpprop(mat[el.matID - 1], elT)
    el.mdot = rho * U * el.A
    el.cp = cp


def elmat_advection(el, Tel):
    cp = el.cp
    mdot = el.mdot
    lhs = cp * np.array(
        [
            [max(mdot, 0.0), min(mdot, 0.0)],
            [-max(mdot, 0.0), -min(mdot, 0.0)],
        ]
    )
    rhs = -lhs @ np.array(Tel)
    return lhs, rhs


def elmat_outflow(el, Tel):
    cp = el.cp
    mdot = el.mdot
    lhs = cp * np.array(
        [
            [max(mdot, 0.0), min(mdot, 0.0)],
            [-max(mdot, 0.0), -min(mdot, 0.0) + mdot],
        ]
    )
    rhs = -lhs @ np.array(Tel)
    return lhs, rhs


def elpost_advection(el, Tel):
    mdot = el.mdot
    cp = el.cp
    Q = (cp * mdot) * (Tel[0] - Tel[1])
    el.Q = Q
    el.U = cp * mdot / el.A
    return Q


register(5, elmat_advection, elpre_advection, elpost_advection)
register(30, elmat_outflow, elpre_advection, elpost_advection)
