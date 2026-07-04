"""Conductors block parser.

Ports the ``Begin Conductors`` / ``End Conductors`` handling inlined in
``readinp.m`` (the large ``if/elseif`` chain keyed on conductor type). Each
type gets its own small parse function below, in the same order as the
original, so the two can be read side by side.
"""

from __future__ import annotations

import math

from ..errors import ParseIssue
from ..model import TYPE_ELST, Conductor
from ..tokenizer import try_parse_number


def _need(tok: list[str], n: int, lnum: int, what: str, issues: list[ParseIssue]) -> bool:
    """Port of the `if length(tok) < N ... inperr=1` guards. Returns True if
    there are enough tokens to safely index into. Unlike the original (which
    keeps indexing into `tok` even after reporting the error, and would
    crash with an index error on a truly short line), we skip further field
    extraction for the line -- same diagnostic, no crash on malformed input.
    """
    if len(tok) < n:
        issues.append(ParseIssue(lnum, f"Invalid {what} conductor: expected at least {n} fields, found {len(tok)}."))
        return False
    return True


def _mat_or_value(tok: str) -> tuple[float | None, str | None]:
    """Port of the repeated ``[num,status]=str2num(tok5); if status ... else mat=tok5`` pattern."""
    num, status = try_parse_number(tok)
    return (num, None) if status else (None, tok)


def parse_conductor_line(tok: list[str], lnum: int, issues: list[ParseIssue]) -> Conductor | None:
    if len(tok) < 4:
        issues.append(ParseIssue(lnum, f"Invalid conductor command: expected at least 4 fields, found {len(tok)}."))
        return None

    label, ctype, nd1, nd2 = tok[0], tok[1], tok[2], tok[3]
    el = Conductor(label=label, type=ctype, nd1=nd1, nd2=nd2)
    t = ctype.lower()

    # -- conduction ---------------------------------------------------
    if t == "conduction":
        if not _need(tok, 7, lnum, "conduction", issues):
            return el
        el.k, el.mat = _mat_or_value(tok[4])
        el.L = _parse_checked(tok[5], lnum, "conductor length", issues, lambda v: v >= 0.0)
        el.A = _parse_checked(tok[6], lnum, "conductor area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["conduction"]

    # -- cylindrical ----------------------------------------------------
    elif t == "cylindrical":
        if not _need(tok, 8, lnum, "cylindrical", issues):
            return el
        el.k, el.mat = _mat_or_value(tok[4])
        el.ri = _parse_checked(tok[5], lnum, "cylinder inner radius", issues, lambda v: v > 0.0)
        el.ro = _parse_checked(tok[6], lnum, "cylinder outer radius", issues, lambda v: v > (el.ri or 0.0))
        el.cylL = _parse_checked(tok[7], lnum, "cylinder length", issues, lambda v: v >= 0.0)
        if el.ri and el.ro and el.cylL is not None:
            rm = (el.ro - el.ri) / math.log(el.ro / el.ri)
            el.A = 2 * math.pi * el.cylL * rm
            el.L = el.ro - el.ri
        el.elst = TYPE_ELST["cylindrical"]

    # -- spherical --------------------------------------------------------
    elif t == "spherical":
        if not _need(tok, 7, lnum, "spherical", issues):
            return el
        el.k, el.mat = _mat_or_value(tok[4])
        el.ri = _parse_checked(tok[5], lnum, "sphere inner radius", issues, lambda v: v > 0.0)
        el.ro = _parse_checked(tok[6], lnum, "sphere outer radius", issues, lambda v: v > (el.ri or 0.0))
        if el.ri and el.ro:
            el.A = 4 * math.pi * el.ri * el.ro
            el.L = el.ro - el.ri
        el.elst = TYPE_ELST["spherical"]

    # -- convection ---------------------------------------------------
    elif t == "convection":
        if not _need(tok, 6, lnum, "convection", issues):
            return el
        el.h = _parse_checked(tok[4], lnum, "convection coefficient", issues, lambda v: v >= 0.0)
        el.A = _parse_checked(tok[5], lnum, "convection area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["convection"]

    elif t == "ifcduct":
        if not _need(tok, 8, lnum, "IFCduct", issues):
            return el
        el.mat = tok[4]
        el.vel = _parse_checked(tok[5], lnum, "IFCduct velocity", issues, lambda v: v >= 0.0)
        el.D = _parse_checked(tok[6], lnum, "IFCduct diameter", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[7], lnum, "IFCduct area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["ifcduct"]

    elif t == "efcimpjet":
        if not _need(tok, 9, lnum, "EFCimpjet", issues):
            return el
        el.mat = tok[4]
        el.vel = _parse_checked(tok[5], lnum, "EFCimpjet jet velocity", issues, lambda v: v >= 0.0)
        el.D = _parse_checked(tok[6], lnum, "EFCimpjet jet diameter", issues, lambda v: v > 0.0)
        el.H = _parse_checked(tok[7], lnum, "EFCimpjet height", issues, lambda v: v > 0.0)
        el.r = _parse_checked(tok[8], lnum, "EFCimpjet radius", issues, lambda v: v > 0.0)
        if el.r is not None:
            el.A = math.pi * el.r**2
        el.elst = TYPE_ELST["efcimpjet"]

    elif t == "efcplate":
        if not _need(tok, 9, lnum, "EFCplate", issues):
            return el
        el.mat = tok[4]
        el.vel = _parse_checked(tok[5], lnum, "EFCplate velocity", issues, lambda v: v >= 0.0)
        el.xbeg = _parse_checked(tok[6], lnum, "EFCplate X begin location", issues, lambda v: v >= 0.0)
        el.xend = _parse_checked(tok[7], lnum, "EFCplate X end location", issues, lambda v: v > (el.xbeg or 0.0))
        el.A = _parse_checked(tok[8], lnum, "EFCplate area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["efcplate"]

    elif t == "efccyl":
        if not _need(tok, 8, lnum, "EFCcyl", issues):
            return el
        el.mat = tok[4]
        el.vel = _parse_checked(tok[5], lnum, "EFCcyl velocity", issues, lambda v: v >= 0.0)
        el.D = _parse_checked(tok[6], lnum, "EFCcyl diameter", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[7], lnum, "EFCcyl area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["efccyl"]

    elif t == "efcsphere":
        if not _need(tok, 7, lnum, "EFCsphere", issues):
            return el
        el.mat = tok[4]
        el.vel = _parse_checked(tok[5], lnum, "EFCsphere velocity", issues, lambda v: v >= 0.0)
        el.D = _parse_checked(tok[6], lnum, "EFCsphere diameter", issues, lambda v: v > 0.0)
        if el.D is not None:
            el.A = math.pi * el.D**2
        el.elst = TYPE_ELST["efcsphere"]

    elif t == "incvenc":
        if not _need(tok, 8, lnum, "INCvenc", issues):
            return el
        el.mat = tok[4]
        el.W = _parse_checked(tok[5], lnum, "INCvenc width", issues, lambda v: v > 0.0)
        el.H = _parse_checked(tok[6], lnum, "INCvenc height", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[7], lnum, "INCvenc area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["incvenc"]

    elif t == "enchcyl":
        if not _need(tok, 7, lnum, "ENChcyl", issues):
            return el
        el.mat = tok[4]
        el.D = _parse_checked(tok[5], lnum, "ENChcyl diameter", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[6], lnum, "ENChcyl area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["enchcyl"]

    elif t == "efcdiamond":
        if not _need(tok, 8, lnum, "EFCdiamond", issues):
            return el
        el.mat = tok[4]
        el.vel = _parse_checked(tok[5], lnum, "EFCdiamond velocity", issues, lambda v: v >= 0.0)
        el.D = _parse_checked(tok[6], lnum, "EFCdiamond diameter", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[7], lnum, "EFCdiamond area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["efcdiamond"]

    elif t == "enchplateup":
        if not _need(tok, 7, lnum, "ENChplateup", issues):
            return el
        el.mat = tok[4]
        el.L = _parse_checked(tok[5], lnum, "ENChplateup length", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[6], lnum, "ENChplateup area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["enchplateup"]

    elif t == "enchplatedown":
        if not _need(tok, 7, lnum, "ENChplatedown", issues):
            return el
        el.mat = tok[4]
        el.L = _parse_checked(tok[5], lnum, "ENChplatedown length", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[6], lnum, "ENChplatedown area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["enchplatedown"]

    elif t == "encvplate":
        if not _need(tok, 7, lnum, "ENCvplate", issues):
            return el
        el.mat = tok[4]
        el.L = _parse_checked(tok[5], lnum, "ENCvplate length", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[6], lnum, "ENCvplate area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["encvplate"]

    elif t == "enciplateup":
        if not _need(tok, 9, lnum, "ENCiplateup", issues):
            return el
        el.mat = tok[4]
        el.H = _parse_checked(tok[5], lnum, "ENCiplateup height", issues, lambda v: v > 0.0)
        el.L = _parse_checked(tok[6], lnum, "ENCiplateup length", issues, lambda v: v > 0.0)
        el.theta = _parse_checked(tok[7], lnum, "ENCiplateup angle", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[8], lnum, "ENCiplateup area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["enciplateup"]

    elif t == "enciplatedown":
        if not _need(tok, 9, lnum, "ENCiplatedown", issues):
            return el
        el.mat = tok[4]
        el.H = _parse_checked(tok[5], lnum, "ENCiplatedown height", issues, lambda v: v > 0.0)
        el.L = _parse_checked(tok[6], lnum, "ENCiplatedown length", issues, lambda v: v > 0.0)
        el.theta = _parse_checked(tok[7], lnum, "ENCiplatedown angle", issues, lambda v: v > 0.0)
        el.A = _parse_checked(tok[8], lnum, "ENCiplatedown area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["enciplatedown"]

    elif t == "encsphere":
        if not _need(tok, 6, lnum, "ENCsphere", issues):
            return el
        el.mat = tok[4]
        el.D = _parse_checked(tok[5], lnum, "ENCsphere diameter", issues, lambda v: v > 0.0)
        if el.D is not None:
            el.A = math.pi * el.D**2
        el.elst = TYPE_ELST["encsphere"]

    elif t == "fcuser":
        el = _parse_user_correlation(tok, lnum, issues, el, "FCuser")
        el.elst = TYPE_ELST["fcuser"]

    elif t == "ncuser":
        el = _parse_user_correlation(tok, lnum, issues, el, "NCuser")
        el.elst = TYPE_ELST["ncuser"]

    # -- radiation ----------------------------------------------------
    elif t == "radiation":
        if not _need(tok, 6, lnum, "radiation", issues):
            return el
        el.sF = _parse_checked(tok[4], lnum, "radiation script-F", issues, lambda v: v >= 0.0)
        el.A = _parse_checked(tok[5], lnum, "radiation area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["radiation"]

    elif t == "surfrad":
        if not _need(tok, 6, lnum, "surfrad", issues):
            return el
        el.emiss = _parse_checked(tok[4], lnum, "surfrad emissivity", issues, lambda v: 0.0 <= v <= 1.0)
        el.sF = el.emiss
        el.A = _parse_checked(tok[5], lnum, "surfrad area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["surfrad"]

    # -- advection ------------------------------------------------------
    elif t == "advection":
        if not _need(tok, 7, lnum, "advection", issues):
            return el
        el.mat = tok[4]
        el.vel = _parse_checked(tok[5], lnum, "advection velocity", issues, None)
        el.A = _parse_checked(tok[6], lnum, "advection area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["advection"]

    elif t == "outflow":
        if not _need(tok, 7, lnum, "outflow", issues):
            return el
        el.mat = tok[4]
        el.vel = _parse_checked(tok[5], lnum, "advection velocity", issues, None)
        el.A = _parse_checked(tok[6], lnum, "advection area", issues, lambda v: v >= 0.0)
        el.elst = TYPE_ELST["outflow"]

    else:
        issues.append(ParseIssue(lnum, f"Unknown type of conductor: {ctype}"))
        return None

    return el


def _is_number(tok: str) -> bool:
    _, ok = try_parse_number(tok)
    return ok


def _parse_checked(tok: str, lnum: int, what: str, issues: list[ParseIssue], predicate) -> float | None:
    value, ok = try_parse_number(tok)
    value = value if ok else math.nan
    if math.isnan(value) or (predicate is not None and not predicate(value)):
        issues.append(ParseIssue(lnum, f"Invalid {what}."))
        return None if math.isnan(value) else value
    return value


def _parse_user_correlation(tok: list[str], lnum: int, issues: list[ParseIssue], el: Conductor, label: str) -> Conductor:
    """Port of the FCuser/NCuser branch.

    The original does ``exist(tok{5})==2`` + ``str2func`` to resolve a
    MATLAB m-file on the path at *parse* time. Python has no such implicit
    module path lookup, so user correlations are looked up in
    ``pyTNSolver.elements.user_correlation.USER_CORRELATIONS`` at
    :meth:`Model.build` time instead (a deliberate, minor deviation in
    *when* an unknown-function error surfaces, not in any numeric result --
    see elements/user_correlation.py).
    """
    ntok = len(tok)
    if ntok < 7:
        issues.append(ParseIssue(lnum, f"Invalid {label} conductor: too few fields."))
        return el
    el.function_name = tok[4]
    el.mat = tok[5]
    for i in range(6, ntok - 1):
        val, ok = try_parse_number(tok[i])
        if not ok:
            issues.append(ParseIssue(lnum, f"Invalid {label} parameter."))
        el.params.append(val if ok else math.nan)
    el.A = _parse_checked(tok[ntok - 1], lnum, f"{label} area", issues, lambda v: v >= 0.0)
    return el
