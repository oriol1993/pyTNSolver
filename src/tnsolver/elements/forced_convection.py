"""External/internal forced convection correlations.

Ports EFCcyl.m/EFCdiamond.m/EFCimpjet.m/EFCplate.m/EFCsphere.m/IFCduct.m
(the correlation itself: returns h, Re, Nu) plus their elpre_*.m wrappers
(pull the conductor's geometry/velocity, compute film temperature, call the
correlation, store results back on the conductor). elmat/elpost are shared
with plain `convection` (elements/convection.py).
"""

from __future__ import annotations

import math

from ..materials_lib import fluidprop
from .convection import elmat_convection, elpost_convection
from .registry import register


def EFCcyl(mat, V, D, Tf):
    """Hilpert cross-flow-cylinder correlation, valid Re 0.4-400,000."""
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    Re = (rho * V * D) / mu

    if Re <= 4.0:
        C, m = 0.989, 0.330
        if Re < 0.4:
            print(f"WARNING: EFCcyl - Re = {Re:g}, is out of range: 0.4 - 400,000")
    elif Re <= 40.0:
        C, m = 0.911, 0.385
    elif Re <= 4000.0:
        C, m = 0.683, 0.466
    elif Re <= 40000.0:
        C, m = 0.193, 0.618
    elif Re <= 400000.0:
        C, m = 0.027, 0.805
    else:
        C, m = 0.027, 0.805
        print(f"WARNING: EFCcyl - Re = {Re:g}, is out of range: 0.4 - 400,000")

    Nu = C * Re**m * Pr ** (1.0 / 3.0)
    h = (Nu * k) / D
    return h, Re, Nu


def elpre_EFCcyl(el, mat, Tel):
    elT = (Tel[0] + Tel[1]) / 2.0
    h, Re, Nu = EFCcyl(mat[el.matID - 1], el.vel, el.D, elT)
    el.h, el.Re, el.Nu = h, Re, Nu


def EFCdiamond(mat, V, D, Tf):
    """Sparrow-Abraham-Tong rotated-square-cylinder correlation, valid
    Re 6,000-60,000."""
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    Re = (rho * V * D) / mu

    C, m = 0.304, 0.59
    if Re < 6000.0 or Re > 60000.0:
        print(f"WARNING: EFCdiamond - Re = {Re:g}, is out of range: 6,000 - 60,000")

    Nu = C * Re**m * Pr ** (1.0 / 3.0)
    h = (Nu * k) / D
    return h, Re, Nu


def elpre_EFCdiamond(el, mat, Tel):
    elT = (Tel[0] + Tel[1]) / 2.0
    h, Re, Nu = EFCdiamond(mat[el.matID - 1], el.vel, el.D, elT)
    el.h, el.Re, el.Nu = h, Re, Nu


def EFCimpjet(mat, V, D, H, r, Tf):
    """Martin impinging round-jet correlation."""
    if H / D < 2.0 or H / D > 12.0:
        print(f"WARNING: EFCimpjet - H/D = {H / D:g}, is out of range: 2 - 12")

    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    Re = (rho * V * D) / mu
    if Re < 2000.0 or Re > 400000.0:
        print(f"WARNING: EFCimpjet - Re = {Re:g}, is out of range: 2,000 - 400,000")

    Ar = D**2 / (4.0 * r**2)
    if Ar < 0.004 or Ar > 0.04:
        print(f"WARNING: EFCimpjet - Ar = {Ar:g}, is out of range: 0.004 - 0.04")

    G = 2.0 * math.sqrt(Ar) * (1.0 - 2.2 * math.sqrt(Ar)) / (1.0 + 0.2 * (H / D - 6.0) * math.sqrt(Ar))
    Nu = G * (2.0 * math.sqrt(Re) * math.sqrt(1.0 + 0.005 * Re**0.55))
    h = (Nu * k) / D
    return h, Re, Nu


def elpre_EFCimpjet(el, mat, Tel):
    elT = (Tel[0] + Tel[1]) / 2.0
    h, Re, Nu = EFCimpjet(mat[el.matID - 1], el.vel, el.D, el.H, el.r, elT)
    el.h, el.Re, el.Nu = h, Re, Nu


def EFCplate(mat, V, Xbeg, Xend, Tf):
    """Flat plate, optional unheated starting length, transition Re=5e5."""
    Recr = 5.0e5

    if V <= 0.0:
        return 0.0, 0.0, 0.0

    k, rho, cp, mu, Pr = fluidprop(mat, Tf)

    if Xbeg > 0.0:
        Reb = (rho * V * Xbeg) / mu
        Re = (rho * V * Xend) / mu
        Xcr = Recr * (mu / (rho * V))

        if Xend <= Xcr:  # laminar flow
            Nu = 0.664 * (Re ** (1 / 2) - Reb ** (1 / 2)) * Pr ** (1 / 3)
        elif Xbeg <= Xcr:  # mixed laminar and turbulent
            Nu = (0.664 * (Recr ** (1 / 2) - Reb ** (1 / 2)) + 0.037 * (Re ** (4 / 5) - Recr ** (4 / 5))) * Pr ** (
                1 / 3
            )
        else:  # all turbulent
            Nu = 0.037 * (Re ** (4 / 5) - Reb ** (4 / 5)) * Pr ** (1 / 3)
        h = (k * Nu) / (Xend - Xbeg)

    else:  # Xbeg == 0.0
        Re = (rho * V * Xend) / mu
        if Re <= Recr:  # laminar flow
            Nu = 0.664 * Re ** (1 / 2) * Pr ** (1 / 3)
        else:  # turbulent flow
            Nu = (0.037 * Re ** (4 / 5) - 871.3) * Pr ** (1 / 3)
        h = (k * Nu) / Xend

    return h, Re, Nu


def elpre_EFCplate(el, mat, Tel):
    elT = (Tel[0] + Tel[1]) / 2.0
    h, Re, Nu = EFCplate(mat[el.matID - 1], el.vel, el.xbeg, el.xend, elT)
    el.h, el.Re, el.Nu = h, Re, Nu


def EFCsphere(mat, V, D, Ts, Tf):
    """Whitaker sphere correlation, valid Re 3.5-7.6e4."""
    k, rho, cp, mu_s, Pr = fluidprop(mat, Ts)
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)

    Re = (rho * V * D) / mu
    if Re < 3.5 or Re > 7.6e4:
        print(f"WARNING: EFCsphere - Re = {Re:g}, is out of range: 3.5 - 7.6E4")

    Nu = 2.0 + (0.4 * Re ** (1 / 2) + 0.06 * Re ** (2 / 3)) * Pr**0.4 * (mu / mu_s) ** (1 / 4)
    h = (Nu * k) / D
    return h, Re, Nu


def elpre_EFCsphere(el, mat, Tel):
    h, Re, Nu = EFCsphere(mat[el.matID - 1], el.vel, el.D, Tel[0], Tel[1])
    el.h, el.Re, el.Nu = h, Re, Nu


def IFCduct(mat, V, D, Tf):
    """Gnielinski internal fully-developed duct flow correlation.

    CHANGES.md #2: the original's transition-flow condition was written as
    the chained comparison ``2300 < Re < 4000``, which MATLAB/Octave
    evaluates as ``(2300 < Re) < 4000`` -- a boolean compared against 4000,
    always true -- so the "fully turbulent" branch below was unreachable in
    the original for any Re > 2300. Python evaluates `2300 < Re < 4000` as a
    genuine chained comparison, so all three regimes are reachable here.
    """
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    if Pr < 0.5 or Pr > 2000:
        print(f"WARNING: IFCduct: Pr = {Pr:g}, is out of the range 0.5 < Pr < 2000.")

    Re = (rho * V * D) / mu

    if Re <= 2300:  # laminar flow
        Nu = 3.66
    elif 2300 < Re < 4000:  # transition flow
        Nu_lam = 3.66
        f = (1.8 * math.log10(Re) - 1.5) ** -2
        Nu_turb = ((f / 8) * (Re - 1000) * Pr) / (1 + 12.7 * math.sqrt(f / 8) * (Pr ** (2 / 3) - 1))
        gamma = (Re - 2300) / (4000 - 2300)
        Nu = (1 - gamma) * Nu_lam + gamma * Nu_turb
    else:  # turbulent flow
        f = (1.8 * math.log10(Re) - 1.5) ** -2
        Nu = ((f / 8) * (Re - 1000) * Pr) / (1 + 12.7 * math.sqrt(f / 8) * (Pr ** (2 / 3) - 1))

    if Re > 5.0e6:
        print(f"WARNING: IFCduct: Re = {Re:g}, is greater than 5.0E6.")

    h = Nu * k / D
    return h, Re, Nu


def elpre_IFCduct(el, mat, Tel):
    elT = (Tel[0] + Tel[1]) / 2.0
    h, Re, Nu = IFCduct(mat[el.matID - 1], el.vel, el.D, elT)
    el.h, el.Re, el.Nu = h, Re, Nu


register(6, elmat_convection, elpre_EFCcyl, elpost_convection)
register(8, elmat_convection, elpre_EFCdiamond, elpost_convection)
register(20, elmat_convection, elpre_EFCimpjet, elpost_convection)
register(17, elmat_convection, elpre_EFCplate, elpost_convection)
register(19, elmat_convection, elpre_EFCsphere, elpost_convection)
register(16, elmat_convection, elpre_IFCduct, elpost_convection)
