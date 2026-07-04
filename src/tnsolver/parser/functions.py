"""Functions block parser.

Port of ``readfunc.m``. Function kinds: Constant, Time Table, Time Spline,
Time Polynomial, Composite (see CHANGES.md #4 -- parsed here, but
functions_eval.evalfunc() refuses to evaluate it, exactly as the original
silently never did).
"""

from __future__ import annotations

import math
import re

import numpy as np

from ..errors import ParseIssue
from ..model import Function
from ..tokenizer import LineReader, parse_float, tokenize


def _funcblock_key(tok: list[str]) -> str:
    """Port of ``upper(strcat(tok{1},tok{2}))`` (3 tokens) /
    ``upper(strcat(tok{1},tok{2},tok{3}))`` (otherwise)."""
    if len(tok) == 3:
        return (tok[0] + tok[1]).upper()
    return "".join(tok[:3]).upper()


def _read_time_table_or_spline(reader: LineReader, end_re: str, issues: list[ParseIssue]) -> np.ndarray:
    rows: list[tuple[float, float]] = []
    while True:
        line = reader.next_line()
        if line is None or re.search(end_re, line, re.I):
            break
        tok = tokenize(line)
        t = parse_float(tok[0])
        v = parse_float(tok[1])
        if math.isnan(t) or math.isnan(v):
            issues.append(ParseIssue(reader.lnum, "Invalid function data."))
        rows.append((t, v))
    return np.array(rows, dtype=float) if rows else np.zeros((0, 2))


def parse_functions_block(reader: LineReader, issues: list[ParseIssue]) -> list[Function]:
    funcs: list[Function] = []

    while True:
        line = reader.next_line()
        if line is None or re.search(r"end.*functions", line, re.I):
            break
        tok = tokenize(line)
        key = _funcblock_key(tok)

        if key == "BEGINCONSTANT":
            func = Function(name=tok[2], indvar=0, type=0)
            while True:
                dline = reader.next_line()
                if dline is None or re.search(r"end.*constant", dline, re.I):
                    break
                value = parse_float(tokenize(dline)[0])
                if math.isnan(value):
                    issues.append(ParseIssue(reader.lnum, "Invalid function data."))
                func.data = value
            funcs.append(func)

        elif key == "BEGINTIMETABLE":
            func = Function(name=tok[3], indvar=1, type=1)
            func.data = _read_time_table_or_spline(reader, r"end.*time.*table", issues)
            funcs.append(func)

        elif key == "BEGINTIMESPLINE":
            func = Function(name=tok[3], indvar=1, type=2)
            func.data = _read_time_table_or_spline(reader, r"end.*time.*spline", issues)
            funcs.append(func)

        elif key == "BEGINTIMEPOLYNOMIAL":
            func = Function(name=tok[3], indvar=1, type=3)
            coeffs: list[float] = []
            rng = None
            while True:
                dline = reader.next_line()
                if dline is None or re.search(r"end.*time.*polynomial", dline, re.I):
                    break
                dtok = tokenize(dline)
                if dtok[0].upper() == "RANGE":
                    rng = (parse_float(dtok[1]), parse_float(dtok[2]))
                else:
                    for t in dtok:
                        v = parse_float(t)
                        if math.isnan(v):
                            issues.append(ParseIssue(reader.lnum, "Invalid polynomial data."))
                        coeffs.append(v)
            func.data = np.array(coeffs, dtype=float)
            func.range = rng
            funcs.append(func)

        elif key == "BEGINCOMPOSITE":
            func = Function(name=tok[2], type=4)
            while True:
                dline = reader.next_line()
                if dline is None or re.search(r"end.*composite", dline, re.I):
                    break
                # Matches the original's cell-array overwrite: only the last
                # line's tokens survive (func(nfunc).data{i}=tok{i} restarts
                # at i=1 every line, so an earlier longer line's leftover
                # cells stick around in MATLAB, but nothing ever reads this
                # for a function type that's never evaluated -- see
                # functions_eval.evalfunc).
                func.data = tokenize(dline)
            funcs.append(func)

        else:
            issues.append(ParseIssue(reader.lnum, f"Unknown functions block command: {key}"))

    return funcs
