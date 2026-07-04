"""Radiation Enclosure block parser. Port of the inline handling in readinp.m."""

from __future__ import annotations

import math
import re

from ..errors import ParseIssue
from ..model import RadiationEnclosure
from ..tokenizer import LineReader, parse_float, tokenize


def parse_radiation_enclosure_block(reader: LineReader, issues: list[ParseIssue]) -> RadiationEnclosure:
    enc = RadiationEnclosure()
    surf_count = 0

    while True:
        line = reader.next_line()
        if line is None or re.search(r"end.*radiation", line, re.I):
            if surf_count != enc.nsurf:
                print("WARNING: Radiation enclosure surface number mismatch.")
            break
        tok = tokenize(line)
        ntok = len(tok)
        if ntok < 5:
            issues.append(ParseIssue(reader.lnum, "Invalid radiation enclosure."))
            continue

        if surf_count == 0:
            enc.nsurf = ntok - 3
        elif (ntok - 3) != enc.nsurf:
            print("WARNING: Radiation enclosure surface number mismatch.")
        surf_count += 1

        enc.label.append(tok[0])

        emiss = parse_float(tok[1])
        if math.isnan(emiss) or emiss < 0 or emiss > 1:
            issues.append(ParseIssue(reader.lnum, "Invalid emissivity."))
        enc.emiss.append(emiss)

        area = parse_float(tok[2])
        if math.isnan(area) or area < 0:
            issues.append(ParseIssue(reader.lnum, "Invalid area."))
        enc.A.append(area)

        row = []
        for t in tok[3:]:
            f = parse_float(t)
            if math.isnan(f) or f < 0 or f > 1:
                issues.append(ParseIssue(reader.lnum, "Invalid view factor."))
            row.append(f)
        enc.F.append(row)

    return enc
