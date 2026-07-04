"""FCuser / NCuser: user-supplied correlation callbacks.

Port of elpre_FCuser.m / elpre_NCuser.m. The original resolves a MATLAB
m-file function name to a handle (via `exist`/`str2func`) at *parse* time.
Python has no equivalent implicit "is this on the path" lookup, so instead
the user registers a Python callable by name here, and it's resolved in
Model.build() (a deliberate, minor deviation in *when* an unknown-function
error surfaces -- build time instead of parse time -- not in any numeric
result). The callable signature matches the original exactly:

    fc_or_nc_user(mat, T1, T2, params) -> (h, Re_or_Ra, Nu)
"""

from __future__ import annotations

from typing import Callable

from .convection import elmat_convection, elpost_convection
from .registry import register

USER_CORRELATIONS: dict[str, Callable] = {}


def register_user_correlation(name: str, func: Callable) -> None:
    """Register a Python callable for use as an FCuser/NCuser correlation
    in .inp files, e.g. ``register_user_correlation('my_fc', my_fc)`` to
    match a conductor line ``... FCuser my_fc air ... A``."""
    USER_CORRELATIONS[name] = func


def elpre_FCuser(el, mat, Tel):
    h, Re, Nu = el.function(mat[el.matID - 1], Tel[0], Tel[1], el.params)
    el.h, el.Re, el.Nu = h, Re, Nu


def elpre_NCuser(el, mat, Tel):
    h, Ra, Nu = el.function(mat[el.matID - 1], Tel[0], Tel[1], el.params)
    el.h, el.Ra, el.Nu = h, Ra, Nu


register(22, elmat_convection, elpre_FCuser, elpost_convection)
register(23, elmat_convection, elpre_NCuser, elpost_convection)
