"""Material property model and the built-in material library.

Ports ``matlib.m`` (the built-in library: air, water, steel, fir) and the
five property-evaluator functions ``fluidprop.m``, ``kprop.m``,
``rhoCpprop.m``, ``rhocvprop.m``, ``betaprop.m``. All five share one
constant/table/spline/polynomial evaluation pattern, so they are folded into
one :func:`evaluate_property` here instead of four copy-pasted switch
statements -- same numeric behavior, one implementation.

Verified against Octave directly (not just the .m source): ``interp1``
without ``'extrap'`` returns NaN outside the data range, for both linear and
pchip methods -- it does NOT extrapolate. That is reproduced exactly below.

Deviation from the original (see CHANGES.md item 5): the original silently
mixes two out-of-range behaviors -- ``fluidprop``/``betaprop`` clamp T to the
data range with no warning, while ``kprop``/``rhoCpprop``/``rhocvprop``
neither clamp nor warn and let NaN silently propagate through conduction/
capacitance calculations. The Python port keeps the clamp-vs-no-clamp split
(clamping to a fluid film temperature is a defensible modeling choice;
inventing capacitance data past the table edge is not), but now surfaces
both cases instead of failing silently: clamping prints a ``WARNING:``
message (matching the style already used by the convection correlations in
``forced_convection.py``/``natural_convection.py``), and the no-clamp,
out-of-range case raises :class:`~pyTNSolver.errors.ModelError` instead of
returning NaN.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from scipy.interpolate import PchipInterpolator

from .errors import ModelError

CONST = 1
TABLE = 2
SPLINE = 3
POLY = 4
USER = 5

SOLID = 1
LIQUID = 2
GAS = 3


@dataclass
class PropertyData:
    """One material property (k, rho, cp, cv, mu, beta, or Pr).

    ``data`` holds ``[Toff, value]`` for CONST, an (N,2) table for TABLE/
    SPLINE, or a 1D polynomial coefficient array (highest degree first,
    same convention as MATLAB's ``polyval``) for POLY.
    """

    type: Optional[int] = None
    data: Optional[np.ndarray] = None
    range: Optional[tuple[float, float]] = None


@dataclass
class Material:
    """Port of one entry in the ``mat`` struct array."""

    name: str
    state: Optional[int] = None
    ref: str = ""
    k: PropertyData = field(default_factory=PropertyData)
    rho: PropertyData = field(default_factory=PropertyData)
    cp: PropertyData = field(default_factory=PropertyData)
    cv: PropertyData = field(default_factory=PropertyData)
    mu: PropertyData = field(default_factory=PropertyData)
    beta: PropertyData = field(default_factory=PropertyData)
    Pr: PropertyData = field(default_factory=PropertyData)
    R: Optional[float] = None


def evaluate_property(prop: PropertyData, T: float, clamp: bool, label: str = "") -> float:
    """Evaluate one material property at temperature T (absolute units).

    Mirrors the ``switch mat.<x>type`` block repeated in fluidprop.m/
    kprop.m/rhoCpprop.m/rhocvprop.m/betaprop.m. ``label`` (e.g. "air k")
    identifies the material/property in the warning or error raised when T
    falls outside the table/spline data range -- see CHANGES.md item 5.
    """
    if prop.type is None:
        return math.nan

    if prop.type == CONST:
        return float(prop.data[1])

    if prop.type in (TABLE, SPLINE):
        x = prop.data[:, 0]
        y = prop.data[:, 1]
        if T < x[0] or T > x[-1]:
            if clamp:
                print(
                    f"WARNING: {label} - T = {T:g} is out of range: "
                    f"{x[0]:g}-{x[-1]:g}, clamped to the boundary value."
                )
            else:
                raise ModelError(
                    f"{label} - T = {T:g} is out of range: {x[0]:g}-{x[-1]:g} "
                    "and cannot be extrapolated."
                )
        t = max(x[0], min(x[-1], T)) if clamp else T
        if prop.type == TABLE:
            return float(np.interp(t, x, y))
        return float(PchipInterpolator(x, y, extrapolate=False)(t))

    if prop.type == POLY:
        return float(np.polyval(prop.data, T))

    return math.nan


def fluidprop(mat: Material, T: float) -> tuple[float, float, float, float, float]:
    """Port of fluidprop.m: (k, rho, cp, mu, Pr), all clamped to data range."""
    return (
        evaluate_property(mat.k, T, clamp=True, label=f"material '{mat.name}' k"),
        evaluate_property(mat.rho, T, clamp=True, label=f"material '{mat.name}' rho"),
        evaluate_property(mat.cp, T, clamp=True, label=f"material '{mat.name}' cp"),
        evaluate_property(mat.mu, T, clamp=True, label=f"material '{mat.name}' mu"),
        evaluate_property(mat.Pr, T, clamp=True, label=f"material '{mat.name}' Pr"),
    )


def kprop(mat: Material, T: float) -> float:
    """Port of kprop.m: k. Raises ModelError if T is out of the table/spline
    range -- see CHANGES.md item 5."""
    return evaluate_property(mat.k, T, clamp=False, label=f"material '{mat.name}' k")


def rhoCpprop(mat: Material, T: float) -> tuple[float, float]:
    """Port of rhoCpprop.m: (rho, cp). Raises ModelError if T is out of the
    table/spline range -- see CHANGES.md item 5."""
    return (
        evaluate_property(mat.rho, T, clamp=False, label=f"material '{mat.name}' rho"),
        evaluate_property(mat.cp, T, clamp=False, label=f"material '{mat.name}' cp"),
    )


def rhocvprop(mat: Material, T: float) -> tuple[float, float]:
    """Port of rhocvprop.m: (rho, cv). Raises ModelError if T is out of the
    table/spline range -- see CHANGES.md item 5."""
    return (
        evaluate_property(mat.rho, T, clamp=False, label=f"material '{mat.name}' rho"),
        evaluate_property(mat.cv, T, clamp=False, label=f"material '{mat.name}' cv"),
    )


def betaprop(mat: Material, T: float) -> float:
    """Port of betaprop.m: thermal expansion coefficient, clamped."""
    return evaluate_property(mat.beta, T, clamp=True, label=f"material '{mat.name}' beta")


def _spline(*pairs: tuple[float, float]) -> PropertyData:
    return PropertyData(type=SPLINE, data=np.array(pairs, dtype=float))


def _const(T_ref: float, value: float) -> PropertyData:
    return PropertyData(type=CONST, data=np.array([T_ref, value], dtype=float))


def matlib() -> list[Material]:
    """Port of matlib.m: the built-in material property library.

    Index 0 is the 'N/A' placeholder used for auto-created zero-capacitance
    nodes -- it carries no properties and must never actually be evaluated
    (those nodes have vol=0, so rhocv is never looked up for them).
    """
    materials = [Material(name="N/A")]

    ref_ahtt = (
        "Lienhard & Lienhard, A Heat Transfer Textbook, 4th ed., "
        "Phlogiston Press, Cambridge, MA, 2012. http://ahtt.mit.edu"
    )

    # -- air, Table A.6, page 718 -----------------------------------------
    air = Material(name="air", state=GAS, ref=f"Table A.6, page 718, in: {ref_ahtt}")
    air.k = _spline(
        (100.0, 0.00941), (150.0, 0.01406), (200.0, 0.01836), (250.0, 0.02241),
        (260.0, 0.02329), (280.0, 0.02473), (300.0, 0.02623), (320.0, 0.02753),
        (340.0, 0.02888), (350.0, 0.02984), (400.0, 0.03328), (450.0, 0.03656),
    )
    air.rho = _spline(
        (100.0, 3.605), (150.0, 2.368), (200.0, 1.769), (250.0, 1.412),
        (260.0, 1.358), (280.0, 1.261), (300.0, 1.177), (320.0, 1.103),
        (340.0, 1.038), (350.0, 1.008), (400.0, 0.8821), (450.0, 0.7840),
    )
    air.cp = _spline(
        (100.0, 1039.0), (150.0, 1012.0), (200.0, 1007.0), (250.0, 1006.0),
        (260.0, 1006.0), (280.0, 1006.0), (300.0, 1007.0), (320.0, 1008.0),
        (340.0, 1009.0), (350.0, 1009.0), (400.0, 1014.0), (450.0, 1021.0),
    )
    air.cv = _spline(
        (100.0, 728.1930), (150.0, 717.5362), (200.0, 716.1623), (250.0, 716.4042),
        (260.0, 716.6014), (280.0, 717.1636), (300.0, 717.9716), (320.0, 719.0505),
        (340.0, 720.4217), (350.0, 721.2220), (400.0, 726.4106), (450.0, 733.5475),
    )
    air.mu = _spline(
        (100.0, 0.711e-5), (150.0, 1.035e-5), (200.0, 1.333e-5), (250.0, 1.606e-5),
        (260.0, 1.649e-5), (280.0, 1.747e-5), (300.0, 1.857e-5), (320.0, 1.935e-5),
        (340.0, 2.025e-5), (350.0, 2.090e-5), (400.0, 2.310e-5), (450.0, 2.517e-5),
    )
    air.beta = _spline(
        (100.0, 10.000e-3), (150.0, 6.667e-3), (200.0, 5.000e-3), (250.0, 4.000e-3),
        (260.0, 3.846e-3), (280.0, 3.571e-3), (300.0, 3.333e-3), (320.0, 3.125e-3),
        (340.0, 2.941e-3), (350.0, 2.857e-3), (400.0, 2.500e-3), (450.0, 2.222e-3),
    )
    air.Pr = _spline(
        (100.0, 0.784), (150.0, 0.745), (200.0, 0.731), (250.0, 0.721),
        (260.0, 0.712), (280.0, 0.711), (300.0, 0.713), (320.0, 0.708),
        (340.0, 0.707), (350.0, 0.707), (400.0, 0.704), (450.0, 0.703),
    )
    materials.append(air)

    # -- water, Table A.3, page 713 ---------------------------------------
    water = Material(name="water", state=LIQUID, ref=f"Table A.3, page 713, in: {ref_ahtt}")
    water.k = _spline(
        (273.15, 0.5610), (275.0, 0.5645), (285.0, 0.5835), (295.0, 0.6017),
        (305.0, 0.6184), (320.0, 0.6396), (340.0, 0.6605), (360.0, 0.6737), (373.15, 0.6791),
    )
    water.rho = _spline(
        (273.15, 999.8), (275.0, 999.9), (285.0, 999.5), (295.0, 997.8),
        (305.0, 995.0), (320.0, 989.3), (340.0, 979.5), (360.0, 967.4), (373.15, 958.3),
    )
    water.cp = _spline(
        (273.15, 4220.0), (275.0, 4214.0), (285.0, 4193.0), (295.0, 4183.0),
        (305.0, 4180.0), (320.0, 4181.0), (340.0, 4189.0), (360.0, 4202.0), (373.15, 4216.0),
    )
    water.mu = _spline(
        (273.15, 1.787e-3), (275.0, 1.682e-3), (285.0, 1.239e-3), (295.0, 9.579e-4),
        (305.0, 7.669e-4), (320.0, 5.770e-4), (340.0, 4.220e-4), (360.0, 3.261e-4), (373.15, 2.817e-4),
    )
    # water's density-max anomaly near 4C is excluded, same as the original
    # (the 273.15/275.0 points are commented out in matlib.m).
    water.beta = _spline(
        (280.0, 4.36e-5), (285.0, 0.000112), (295.0, 0.000226), (305.0, 0.000319),
        (320.0, 0.000436), (340.0, 0.000565), (360.0, 0.000679), (373.15, 0.000751),
    )
    water.Pr = _spline(
        (273.15, 13.47), (275.0, 12.55), (285.0, 8.91), (295.0, 6.66),
        (305.0, 5.18), (320.0, 3.77), (340.0, 2.68), (360.0, 2.03), (373.15, 1.75),
    )
    materials.append(water)

    # -- steel AISI 1010, Table A.1, page 702 ------------------------------
    steel = Material(name="steel", state=SOLID, ref=f"Table A.1, page 702, in: {ref_ahtt}")
    steel.k = _spline((173.15, 70.0), (273.15, 65.0), (373.15, 61.0), (473.15, 55.0), (573.15, 50.0))
    steel.rho = _const(293.15, 7830.0)
    steel.cv = _const(293.15, 434.0)
    materials.append(steel)

    # -- fir, perpendicular to grain, Table A.2, page 707 ------------------
    fir = Material(
        name="fir", state=SOLID,
        ref=f"Perpendicular to the grain, Table A.2, page 707, in: {ref_ahtt}",
    )
    fir.k = _const(288.15, 0.12)
    fir.rho = _const(288.15, 600.0)
    fir.cv = _const(288.15, 2720.0)
    materials.append(fir)

    return materials
