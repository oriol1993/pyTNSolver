"""Time-varying function evaluation.

Port of ``evalfunc.m``. Function types: 0=constant, 1=table (linear
interpolation), 2=spline (pchip), 3=polynomial, 4=composite.

Same out-of-range behavior as materials_lib.evaluate_property: MATLAB's
``interp1`` without ``'extrap'`` returns NaN outside the data range for both
linear and pchip, and that is what the original relies on here (no clamping
at all in evalfunc.m, unlike the material property lookups).

CHANGES.md #4: **both** Polynomial (type 3) and Composite (type 4)
functions are parsed (parser/functions.py) but ``evalfunc.m``'s switch
statement has no case for either -- both silently fall through to an empty
``otherwise`` and always evaluate to NaN in the original. This was only
caught empirically while building the verification suite: a Polynomial
function driving a `qdot` source produces `NaN` heat generation from the
very first time step, and (because that NaN propagates straight into the
nonlinear solve as a source term) the temperature diverges to NaN too --
confirmed against the real Octave solver, not just read from source.
Rather than invent semantics with no reference behavior for either type,
evaluating one here raises NotImplementedError for both.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import PchipInterpolator

from .model import Function


def evalfunc(func: Function, indv: float) -> float:
    if func.type == 0:
        return float(func.data)

    if func.type in (1, 2):
        data = np.asarray(func.data, dtype=float)
        x = data[:, 0]
        y = data[:, 1]
        if indv < x[0] or indv > x[-1]:
            return math.nan
        if func.type == 1:
            return float(np.interp(indv, x, y))
        return float(PchipInterpolator(x, y, extrapolate=False)(indv))

    if func.type in (3, 4):
        kind = "Polynomial" if func.type == 3 else "Composite"
        raise NotImplementedError(
            f"{kind} function '{func.name}' is parsed but not evaluated -- "
            "the original TNSolver never implemented this function type "
            "either (evalfunc.m has no case for it; it always silently "
            "evaluates to NaN there). See CHANGES.md #4."
        )

    return math.nan
