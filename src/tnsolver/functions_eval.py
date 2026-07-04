"""Time-varying function evaluation.

Port of ``evalfunc.m``. Function types: 0=constant, 1=table (linear
interpolation), 2=spline (pchip), 3=polynomial, 4=composite.

Same out-of-range behavior as materials_lib.evaluate_property: MATLAB's
``interp1`` without ``'extrap'`` returns NaN outside the data range for both
linear and pchip, and that is what the original relies on here (no clamping
at all in evalfunc.m, unlike the material property lookups).

CHANGES.md #4: Composite functions (type 4) are parsed
(parser/functions.py) but ``evalfunc.m`` has no case for them -- dead code
in the original. Rather than invent semantics with no reference behavior,
evaluating one here raises NotImplementedError.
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

    if func.type == 3:
        return float(np.polyval(np.asarray(func.data, dtype=float), indv))

    if func.type == 4:
        raise NotImplementedError(
            f"Composite function '{func.name}' is parsed but not evaluated "
            "-- the original TNSolver never implemented this function type "
            "either (evalfunc.m has no case for it). See CHANGES.md #4."
        )

    return math.nan
