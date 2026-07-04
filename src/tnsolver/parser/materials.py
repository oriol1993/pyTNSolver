"""Material block parser.

Port of ``readmat.m``. Every property (density, conductivity, specific
heat as c_v or c_p, viscosity, beta, Pr) shares one const/table/spline/
polynomial sub-block grammar, so :func:`_read_property` implements that
grammar once instead of the seven near-identical copies in the original.

Preserved quirk (see CHANGES.md, "every other quirk" note): the original's
``Density = ideal gas`` sub-command matches an explicitly empty ``case
'IDEAL'`` in the DENSITY switch, i.e. it is silently a no-op -- rhotype is
simply never set, and it is *not* wired to the ``rho = P/(RT)`` formula the
user manual documents. ``Beta = ideal gas`` has no such case at all in the
BETA switch, so it falls through to the CONST branch and fails to parse
``"ideal"`` as a number, producing a genuine (and, in the original,
correctly reported) parse error. Both behaviors are reproduced exactly.
"""

from __future__ import annotations

import math
import re

import numpy as np

from ..errors import ParseIssue
from ..materials_lib import CONST, GAS, LIQUID, POLY, SOLID, SPLINE, TABLE, Material, PropertyData
from ..tokenizer import LineReader, parse_float, tokenize


def _read_table_or_spline(reader: LineReader, end_re: str, issues: list[ParseIssue], toff: float) -> np.ndarray:
    rows: list[tuple[float, float]] = []
    while True:
        line = reader.next_line()
        if line is None or re.search(end_re, line, re.I):
            break
        tok = tokenize(line)
        t = parse_float(tok[0])
        v = parse_float(tok[1])
        if math.isnan(t) or math.isnan(v):
            issues.append(ParseIssue(reader.lnum, "Invalid material property data."))
        rows.append((t + toff, v))
    return np.array(rows, dtype=float) if rows else np.zeros((0, 2))


def _read_polynomial(reader: LineReader, end_re: str, issues: list[ParseIssue], toff: float):
    coeffs: list[float] = []
    rng = None
    while True:
        line = reader.next_line()
        if line is None or re.search(end_re, line, re.I):
            break
        tok = tokenize(line)
        if tok[0].upper() == "RANGE":
            rng = (parse_float(tok[1]) + toff, parse_float(tok[2]) + toff)
        else:
            for t in tok:
                v = parse_float(t)
                if math.isnan(v):
                    issues.append(ParseIssue(reader.lnum, "Invalid polynomial coefficient."))
                coeffs.append(v)
    return coeffs, rng


def _read_property(
    reader: LineReader,
    tok: list[str],
    sub_index: int,
    block_name: str,
    issues: list[ParseIssue],
    toff: float,
    allow_ideal: bool = False,
) -> PropertyData:
    sub = tok[sub_index].upper()
    prop = PropertyData()

    if sub == "TABLE":
        prop.type = TABLE
        prop.data = _read_table_or_spline(reader, rf"end.*{block_name}.*table", issues, toff)
    elif sub == "SPLINE":
        prop.type = SPLINE
        prop.data = _read_table_or_spline(reader, rf"end.*{block_name}.*spline", issues, toff)
    elif sub == "POLYNOMIAL":
        prop.type = POLY
        coeffs, rng = _read_polynomial(reader, rf"end.*{block_name}.*polynomial", issues, toff)
        prop.data = np.array(coeffs, dtype=float)
        prop.range = rng
    elif allow_ideal and sub == "IDEAL":
        pass  # no-op: matches the original's empty 'IDEAL' case exactly
    else:
        prop.type = CONST
        value = parse_float(tok[sub_index])
        if math.isnan(value):
            issues.append(ParseIssue(reader.lnum, "Invalid material property data."))
        prop.data = np.array([toff, value], dtype=float)

    return prop


def parse_material_block(reader: LineReader, tok: list[str], issues: list[ParseIssue], toff: float) -> Material:
    if len(tok) != 3:
        issues.append(ParseIssue(reader.lnum, "Invalid material name."))
        name = tok[-1] if tok else "?"
    else:
        name = tok[2]

    mat = Material(name=name)

    while True:
        line = reader.next_line()
        if line is None or re.search(r"end.*material", line, re.I):
            break
        tok2 = tokenize(line)
        cmd = tok2[0].upper()

        if cmd == "STATE":
            state = tok2[1].upper()
            if state == "SOLID":
                mat.state = SOLID
            elif state == "LIQUID":
                mat.state = LIQUID
            elif state == "GAS":
                mat.state = GAS
            else:
                issues.append(ParseIssue(reader.lnum, "Invalid state."))
        elif cmd == "DENSITY":
            mat.rho = _read_property(reader, tok2, 1, "density", issues, toff, allow_ideal=True)
        elif cmd == "CONDUCTIVITY":
            mat.k = _read_property(reader, tok2, 1, "conductivity", issues, toff)
        elif cmd == "SPECIFIC":
            mat.cv = _read_property(reader, tok2, 2, "specific.*heat", issues, toff)
        elif cmd == "C_V":
            mat.cv = _read_property(reader, tok2, 1, "c_v", issues, toff)
        elif cmd == "C_P":
            mat.cp = _read_property(reader, tok2, 1, "c_p", issues, toff)
        elif cmd == "VISCOSITY":
            mat.mu = _read_property(reader, tok2, 1, "viscosity", issues, toff)
        elif cmd == "BETA":
            mat.beta = _read_property(reader, tok2, 1, "beta", issues, toff)
        elif cmd == "PR":
            mat.Pr = _read_property(reader, tok2, 1, "pr", issues, toff)
        elif cmd == "GAS":
            mat.R = parse_float(tok2[2])
            if math.isnan(mat.R):
                issues.append(ParseIssue(reader.lnum, "Invalid gas constant."))
        elif cmd == "REFERENCE":
            beg = line.find("=") + 1
            mat.ref = line[beg:].strip()
        else:
            issues.append(ParseIssue(reader.lnum, f"Unknown material command: {cmd}"))

    return mat
