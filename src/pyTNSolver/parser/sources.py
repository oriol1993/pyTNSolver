"""Boundary condition and source block parsers.

Boundary conditions are parsed inline in the original ``readinp.m``
(fixed_T / heat_flux); sources are ``readsrc.m`` (qdot / Qsrc / tstatQ).
Grouped together here since both apply loads/constraints to nodes.
"""

from __future__ import annotations

import re

from ..errors import ParseIssue
from ..model import BoundaryCondition, Source
from ..tokenizer import LineReader, parse_float, tokenize, try_parse_number


def parse_boundary_conditions_block(reader: LineReader, issues: list[ParseIssue]) -> list[BoundaryCondition]:
    bcs: list[BoundaryCondition] = []

    while True:
        line = reader.next_line()
        if line is None or re.search(r"end.*boundary.*conditions", line, re.I):
            break
        tok = tokenize(line)
        btype = tok[0]

        if btype.lower() == "fixed_t":
            bc = BoundaryCondition(type=btype)
            num, status = try_parse_number(tok[1])
            if status:
                bc.Tinf = num
            else:
                bc.strTinf = tok[1]
            bc.nds = tok[2:]
            bcs.append(bc)
        elif btype.lower() == "heat_flux":
            bc = BoundaryCondition(type=btype)
            num, status = try_parse_number(tok[1])
            if status:
                bc.q = num
            else:
                bc.strq = tok[1]
            num, status = try_parse_number(tok[2])
            if status:
                bc.A = num
            else:
                bc.strA = tok[2]
            bc.nds = tok[3:]
            bcs.append(bc)
        else:
            issues.append(ParseIssue(reader.lnum, f"Unknown type of boundary condition: {btype}"))

    return bcs


def parse_sources_block(reader: LineReader, issues: list[ParseIssue]) -> list[Source]:
    sources: list[Source] = []

    while True:
        line = reader.next_line()
        if line is None or re.search(r"end.*sources", line, re.I):
            break
        tok = tokenize(line)
        ntok = len(tok)
        if ntok < 3:
            issues.append(ParseIssue(reader.lnum, "Invalid source command."))
            continue

        stype = tok[0].upper()
        if stype == "QDOT":
            src = Source(type=tok[0], ntype=1)
            num, status = try_parse_number(tok[1])
            if status:
                src.qdot = num
            else:
                src.strqdot = tok[1]
            src.nds = tok[2:]
            sources.append(src)
        elif stype == "QSRC":
            src = Source(type=tok[0], ntype=2)
            num, status = try_parse_number(tok[1])
            if status:
                src.Q = num
            else:
                src.strQ = tok[1]
            src.nds = tok[2:]
            sources.append(src)
        elif stype == "TSTATQ":
            if ntok < 5:
                issues.append(ParseIssue(reader.lnum, "Not enough tstatQ parameters."))
                continue
            src = Source(type=tok[0], ntype=3)
            src.Q = parse_float(tok[1])
            src.tstat = tok[2]
            src.Ton = parse_float(tok[3])
            src.Toff = parse_float(tok[4])
            src.nds = tok[5:]
            sources.append(src)
        else:
            issues.append(ParseIssue(reader.lnum, f"Unknown type of source: {tok[0]}"))

    return sources
