"""External/internal natural convection correlations.

Ports ENChcyl.m/ENChplateup.m/ENChplatedown.m/ENCiplateup.m/ENCiplatedown.m/
ENCsphere.m/ENCvplate.m/INCvenc.m plus their elpre_*.m wrappers. elmat/elpost
are shared with plain `convection` (elements/convection.py).

CHANGES.md #1: gravity. The original correlations read a MATLAB `global g`
that the Solution Parameters `gravity = ...` keyword never actually reached
(it was written to the unused `spar.gravity` field instead of `spar.g`).
Here, ``el.g`` is bound explicitly from ``spar.g`` in Model.build(), and the
parser fix means a user-set `gravity` value now really is `spar.g` -- so
this is the one place that fix has an observable numeric effect.
"""

from __future__ import annotations

import math

from ..materials_lib import betaprop, fluidprop
from .convection import elmat_convection, elpost_convection
from .registry import register


def ENChcyl(mat, g, D, Ts, Tinf):
    """Churchill-Chu horizontal-cylinder correlation, valid Ra <= 1e12."""
    Tf = (Ts + Tinf) / 2.0
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    beta = betaprop(mat, Tinf)

    Ra = (g * rho**2 * cp * beta * D**3 * abs(Ts - Tinf)) / (k * mu)
    if Ra > 1.0e12:
        print(f"WARNING: ENChcyl - Ra = {Ra:g}, is out of range: 0 - 1.0e12")

    Nu = 0.60 + (0.387 * Ra ** (1.0 / 6.0)) / (1.0 + (0.559 / Pr) ** (9.0 / 16.0)) ** (8.0 / 27.0)
    h = (Nu * k) / D
    return h, Ra, Nu


def elpre_ENChcyl(el, mat, Tel):
    h, Ra, Nu = ENChcyl(mat[el.matID - 1], el.g, el.D, Tel[0], Tel[1])
    el.h, el.Ra, el.Nu = h, Ra, Nu


def _lloyd_moran_horizontal_plate(Ra):
    """The Lloyd-Moran horizontal-plate Nu(Ra) branching, shared by the
    'hot' side of both ENChplateup/ENChplatedown and the horizontal-plate
    term of ENCiplateup/ENCiplatedown."""
    if Ra < 1.0e7:
        return 0.54 * Ra ** (1 / 4)
    return 0.15 * Ra ** (1 / 3)


def ENChplateup(mat, g, L, Ts, Tinf):
    """Lloyd-Moran horizontal plate, upper surface."""
    Tf = (Ts + Tinf) / 2.0
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    if Pr < 0.7:
        print(f"WARNING: ENChplateup - Pr = {Pr:g}, is below 0.7")
    beta = betaprop(mat, Tinf)

    Ra = (g * rho**2 * cp * beta * L**3 * abs(Ts - Tinf)) / (k * mu)

    if Ts >= Tinf:  # hot plate facing up
        if Ra < 1.0e4 or Ra > 1.0e11:
            print(f"WARNING: ENChplateup - Ra = {Ra:g}, is out of range: 1.0E4 - 1.0e11")
        Nu = _lloyd_moran_horizontal_plate(Ra)
    else:  # cold plate facing up
        if Ra < 1.0e4 or Ra > 1.0e9:
            print(f"WARNING: ENChplateup - Ra = {Ra:g}, is out of range: 1.0E4 - 1.0e9")
        Nu = 0.52 * Ra ** (1 / 5)

    h = (Nu * k) / L
    return h, Ra, Nu


def elpre_ENChplateup(el, mat, Tel):
    h, Ra, Nu = ENChplateup(mat[el.matID - 1], el.g, el.L, Tel[0], Tel[1])
    el.h, el.Ra, el.Nu = h, Ra, Nu


def ENChplatedown(mat, g, L, Ts, Tinf):
    """Lloyd-Moran horizontal plate, lower surface (branches mirrored vs.
    ENChplateup: here the *cold*-facing-down case gets the 0.54/0.15 form)."""
    Tf = (Ts + Tinf) / 2.0
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    if Pr < 0.7:
        print(f"WARNING: ENChplatedown - Pr = {Pr:g}, is below 0.7")
    beta = betaprop(mat, Tinf)

    Ra = (g * rho**2 * cp * beta * L**3 * abs(Ts - Tinf)) / (k * mu)

    if Ts <= Tinf:  # cold plate facing down
        if Ra < 1.0e4 or Ra > 1.0e11:
            print(f"WARNING: ENChplatedown - Ra = {Ra:g}, is out of range: 1.0E4 - 1.0e11")
        Nu = _lloyd_moran_horizontal_plate(Ra)
    else:  # hot plate facing down
        if Ra < 1.0e4 or Ra > 1.0e9:
            print(f"WARNING: ENChplatedown - Ra = {Ra:g}, is out of range: 1.0E4 - 1.0e9")
        Nu = 0.52 * Ra ** (1 / 5)

    h = (Nu * k) / L
    return h, Ra, Nu


def elpre_ENChplatedown(el, mat, Tel):
    h, Ra, Nu = ENChplatedown(mat[el.matID - 1], el.g, el.L, Tel[0], Tel[1])
    el.h, el.Ra, el.Nu = h, Ra, Nu


def _churchill_chu_vertical_plate(Ra, Pr):
    if Ra < 1.0e9:
        return 0.68 + (0.670 * Ra ** (1 / 4)) / (1 + (0.492 / Pr) ** (9 / 16)) ** (4 / 9)
    return (0.825 + (0.387 * Ra ** (1 / 6)) / (1 + (0.492 / Pr) ** (9 / 16)) ** (8 / 27)) ** 2


def ENCvplate(mat, g, L, Ts, Tinf):
    """Churchill-Chu vertical plate."""
    Tf = (Ts + Tinf) / 2.0
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    beta = betaprop(mat, Tinf)

    Ra = (g * rho**2 * cp * beta * L**3 * abs(Ts - Tinf)) / (k * mu)
    Nu = _churchill_chu_vertical_plate(Ra, Pr)
    h = (Nu * k) / L
    return h, Ra, Nu


def elpre_ENCvplate(el, mat, Tel):
    h, Ra, Nu = ENCvplate(mat[el.matID - 1], el.g, el.L, Tel[0], Tel[1])
    el.h, el.Ra, el.Nu = h, Ra, Nu


def _inclined_plate(mat, g, H, L, theta, Ts, Tinf, stable, warn_label):
    """Shared Raithby-Hollands machinery for ENCiplateup/ENCiplatedown:
    `stable` selects the vertical-plate-only branch; the unstable branch
    combines vertical- and horizontal-plate correlations and takes the max
    h (whichever geometry actually drives more heat transfer)."""
    Tf = (Ts + Tinf) / 2.0
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    beta = betaprop(mat, Tinf)

    if stable:
        Ra = (g * math.cos(math.radians(theta)) * rho**2 * cp * beta * H**3 * abs(Ts - Tinf)) / (k * mu)
        Nu = _churchill_chu_vertical_plate(Ra, Pr)
        h = (Nu * k) / H
        return h, Ra, Nu

    Rav = (g * math.cos(math.radians(theta)) * rho**2 * cp * beta * H**3 * abs(Ts - Tinf)) / (k * mu)
    Nuv = _churchill_chu_vertical_plate(Rav, Pr)
    hv = (Nuv * k) / H

    Rah = (g * math.cos(math.radians(90 - theta)) * rho**2 * cp * beta * L**3 * abs(Ts - Tinf)) / (k * mu)
    if Rah < 1.0e4 or Rah > 1.0e11:
        print(f"WARNING: {warn_label} - Ra_h = {Rah:g}, is out of range: 1.0E4-1.0e11")
    Nuh = _lloyd_moran_horizontal_plate(Rah)
    hh = (Nuh * k) / L

    if hv > hh:
        return hv, Rav, Nuv
    return hh, Rah, Nuh


def ENCiplateup(mat, g, H, L, theta, Ts, Tinf):
    """Inclined plate, upper surface: stable when cold-facing-up (Ts<Tinf)."""
    stable = Ts < Tinf
    return _inclined_plate(mat, g, H, L, theta, Ts, Tinf, stable, "ENCiplateup")


def elpre_ENCiplateup(el, mat, Tel):
    h, Ra, Nu = ENCiplateup(mat[el.matID - 1], el.g, el.H, el.L, el.theta, Tel[0], Tel[1])
    el.h, el.Ra, el.Nu = h, Ra, Nu


def ENCiplatedown(mat, g, H, L, theta, Ts, Tinf):
    """Inclined plate, lower surface: stable when hot-facing-down (Ts>Tinf)."""
    stable = Ts > Tinf
    return _inclined_plate(mat, g, H, L, theta, Ts, Tinf, stable, "ENCiplatedown")


def elpre_ENCiplatedown(el, mat, Tel):
    h, Ra, Nu = ENCiplatedown(mat[el.matID - 1], el.g, el.H, el.L, el.theta, Tel[0], Tel[1])
    el.h, el.Ra, el.Nu = h, Ra, Nu


def ENCsphere(mat, g, D, Ts, Tinf):
    """Churchill sphere correlation, valid Ra <= 1e11."""
    Tf = (Ts + Tinf) / 2.0
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    beta = betaprop(mat, Tinf)

    Ra = (g * rho**2 * cp * beta * D**3 * abs(Ts - Tinf)) / (k * mu)
    Nu = 2.0 + (0.589 * Ra ** (1 / 4)) / ((1.0 + (0.469 / Pr) ** (9 / 16)) ** (4 / 9))
    if Ra > 1.0e11:
        print(f"WARNING: ENCsphere - Ra = {Ra:g}, is out of range: 0 - 1.0e11")

    h = (Nu * k) / D
    return h, Ra, Nu


def elpre_ENCsphere(el, mat, Tel):
    h, Ra, Nu = ENCsphere(mat[el.matID - 1], el.g, el.D, Tel[0], Tel[1])
    el.h, el.Ra, el.Nu = h, Ra, Nu


def INCvenc(mat, g, W, H, T1, T2):
    """Internal natural convection in a vertical rectangular enclosure:
    Catton (aspect ratio 1-10) or MacGregor-Emery (aspect ratio > 10)."""
    Tf = (T1 + T2) / 2.0
    k, rho, cp, mu, Pr = fluidprop(mat, Tf)
    beta = betaprop(mat, Tf)  # note: at Tf here, unlike the external correlations (at Tinf)

    Ra = (g * rho**2 * cp * beta * W**3 * abs(T1 - T2)) / (k * mu)

    AR = H / W
    if 1 <= AR <= 2:  # Catton
        RaPr = (Ra * Pr) / (0.2 + Pr)
        Nu = 0.18 * RaPr**0.29
        if Ra * Pr <= 1.0e3:
            print(f"WARNING: INCvenc - Ra*Pr/(0.2 + Pr) = {RaPr:g}, is less than 10^3.")
    elif 2 < AR <= 10:  # Catton
        RaPr = (Ra * Pr) / (0.2 + Pr)
        Nu = 0.22 * (RaPr**0.28) / AR**0.25
        if Ra <= 1.0e3 or Ra >= 1.0e10:
            print(f"WARNING: INCvenc - Ra number = {Ra:g}, out of range for aspect ratio, H/W = {AR:g}")
    else:  # MacGregor-Emery
        Nu = 0.42 * Ra**0.25 * Pr**0.012 * AR**-0.3
        if AR > 40:
            print(f"WARNING: INCvenc - Aspect ratio, H/W = {AR:g}\n, is greater than 40.")
        if Ra < 1.0e4 or Ra > 1.0e7:
            print(f"WARNING: INCvenc - Ra number = {Ra:g}, out of range for aspect ratio, H/W = {AR:g}")

    h = (Nu * k) / W
    return h, Ra, Nu


def elpre_INCvenc(el, mat, Tel):
    h, Ra, Nu = INCvenc(mat[el.matID - 1], el.g, el.W, el.H, Tel[0], Tel[1])
    el.h, el.Ra, el.Nu = h, Ra, Nu


register(7, elmat_convection, elpre_ENChcyl, elpost_convection)
register(9, elmat_convection, elpre_ENChplateup, elpost_convection)
register(10, elmat_convection, elpre_ENChplatedown, elpost_convection)
register(11, elmat_convection, elpre_ENCvplate, elpost_convection)
register(12, elmat_convection, elpre_ENCiplateup, elpost_convection)
register(13, elmat_convection, elpre_ENCiplatedown, elpost_convection)
register(18, elmat_convection, elpre_ENCsphere, elpost_convection)
register(21, elmat_convection, elpre_INCvenc, elpost_convection)
