"""Top-level .inp file parser. Port of ``readinp.m``.

The original checks a line against a big OR of "is this any recognized
`Begin X` line" (else: "Unable to parse line"), then dispatches with a
sequence of independent ``if`` statements (not ``elif``) that each re-check
the same line -- harmless because the patterns are mutually exclusive, but
reproduced structurally as-is here.
"""

from __future__ import annotations

import math
import re

from ..errors import ParseIssue
from ..materials_lib import matlib
from ..model import Model
from ..tokenizer import LineReader, parse_float, tokenize
from .conductors import parse_conductor_line
from .functions import parse_functions_block
from .materials import parse_material_block
from .nodes import parse_nodes_block
from .radiation_enclosure import parse_radiation_enclosure_block
from .sources import parse_boundary_conditions_block, parse_sources_block

_BEGIN_PATTERNS = [
    r"begin.*solution",
    r"begin.*nodes",
    r"begin.*conductors",
    r"begin.*boundary.*conditions",
    r"begin.*sources",
    r"begin.*initial.*conditions",
    r"begin.*radiation.*enclosure",
    r"begin.*material",
    r"begin.*functions",
]


def parse_inp(fh, inpfile: str) -> tuple[Model, list[ParseIssue]]:
    model = Model()
    model.spar.inpfile = inpfile
    model.materials = matlib()
    model.spar.nlibmat = len(model.materials)

    issues: list[ParseIssue] = []
    reader = LineReader(fh)

    while True:
        line = reader.next_line()
        if line is None:
            break

        if not any(re.search(p, line, re.I) for p in _BEGIN_PATTERNS):
            issues.append(ParseIssue(reader.lnum, f"Unable to parse line:\n{line}"))
            continue

        if re.search(r"begin.*solution", line, re.I):
            _parse_solution_parameters(reader, model, issues)

        if re.search(r"begin.*nodes", line, re.I):
            model.nodes.extend(parse_nodes_block(reader, issues))

        if re.search(r"begin.*conductors", line, re.I):
            while True:
                cline = reader.next_line()
                if cline is None or re.search(r"end.*conductors", cline, re.I):
                    break
                cond = parse_conductor_line(tokenize(cline), reader.lnum, issues)
                if cond is not None:
                    model.conductors.append(cond)

        if re.search(r"begin.*boundary.*conditions", line, re.I):
            model.bcs.extend(parse_boundary_conditions_block(reader, issues))

        if re.search(r"begin.*sources", line, re.I):
            model.sources.extend(parse_sources_block(reader, issues))

        if re.search(r"begin.*initial", line, re.I):
            model.ics.extend(_parse_initial_conditions(reader, issues))

        if re.search(r"begin.*radiation", line, re.I):
            model.enclosures.append(parse_radiation_enclosure_block(reader, issues))

        if re.search(r"begin.*functions", line, re.I):
            model.functions.extend(parse_functions_block(reader, issues))

        if re.search(r"begin.*material", line, re.I):
            tok = tokenize(line)
            model.materials.append(parse_material_block(reader, tok, issues, model.spar.Toff))

    return model, issues


def _parse_solution_parameters(reader: LineReader, model: Model, issues: list[ParseIssue]) -> None:
    spar = model.spar
    while True:
        line = reader.next_line()
        if line is None or re.search(r"end.*solution", line, re.I):
            break
        tok = tokenize(line)
        lnum = reader.lnum
        t0 = tok[0].lower()

        try:
            if t0 == "type":
                spar.type = tok[1]
                if tok[1].lower() == "steady":
                    spar.steady = True
                elif tok[1].lower() == "transient":
                    spar.steady = False
                else:
                    issues.append(ParseIssue(lnum, "Invalid analysis type."))

            elif t0 == "title":
                beg = line.find("=") + 1
                spar.title = line[beg:].strip()

            elif t0 == "units":
                spar.units = tok[1]
                if tok[1].lower() not in ("si", "us"):
                    issues.append(ParseIssue(lnum, "Invalid units."))

            elif t0 == "t" and tok[1].lower() == "units":
                spar.Tunits = tok[2]

            elif t0 == "gravity":
                # CHANGES.md #1: the original set spar.gravity, a field the
                # solver never read (it always used the hardcoded spar.g
                # default). Here we set spar.g directly so the value
                # actually takes effect.
                value = parse_float(tok[1])
                if math.isnan(value):
                    issues.append(ParseIssue(lnum, "Invalid gravity value."))
                else:
                    spar.g = value

            elif t0 == "nonlinear" and tok[1].lower() == "convergence":
                value = parse_float(tok[2])
                if math.isnan(value) or value < 0.0:
                    issues.append(ParseIssue(lnum, "Invalid nonlinear convergence value."))
                else:
                    spar.nonlinconv = value

            elif t0 == "maximum" and tok[1].lower() == "nonlinear" and tok[2].lower() == "iterations":
                value = parse_float(tok[3])
                if math.isnan(value) or value < 0.0:
                    issues.append(ParseIssue(lnum, "Invalid maximum nonlinear iterations value."))
                else:
                    spar.maxit = int(value)

            elif t0 == "begin" and tok[1].lower() == "time":
                value = parse_float(tok[2])
                if math.isnan(value):
                    issues.append(ParseIssue(lnum, "Invalid begin time."))
                else:
                    spar.begtime = value

            elif t0 == "end" and tok[1].lower() == "time":
                value = parse_float(tok[2])
                if math.isnan(value):
                    issues.append(ParseIssue(lnum, "Invalid end time."))
                else:
                    spar.endtime = value

            elif t0 == "time" and tok[1].lower() == "step":
                value = parse_float(tok[2])
                if math.isnan(value):
                    issues.append(ParseIssue(lnum, "Invalid time step."))
                else:
                    spar.dt = value

            elif t0 == "print" and tok[1].lower() == "interval":
                value = parse_float(tok[2])
                if math.isnan(value):
                    issues.append(ParseIssue(lnum, "Invalid print interval."))
                else:
                    spar.printint = int(value)

            elif t0 == "screen" and tok[1].lower() == "print" and tok[2].lower() == "interval":
                value = parse_float(tok[3])
                if math.isnan(value):
                    issues.append(ParseIssue(lnum, "Invalid screen print interval."))
                else:
                    spar.scrprint = int(value)

            elif t0 == "number" and tok[1].lower() == "of" and tok[2].lower() == "time" and tok[3].lower() == "steps":
                value = parse_float(tok[4])
                if math.isnan(value) or value < 0:
                    issues.append(ParseIssue(lnum, "Invalid number of time steps."))
                else:
                    spar.ntimesteps = int(value)

            elif t0 == "stefan-boltzmann":
                value = parse_float(tok[1])
                if math.isnan(value) or value < 0:
                    issues.append(ParseIssue(lnum, "Invalid Stefan-Boltzmann constant."))
                else:
                    spar.sigma = value

            elif t0 == "graphviz" and tok[1].lower() == "output":
                spar.graphviz = tok[2].lower() == "yes"

            elif t0 == "plot" and tok[1].lower() == "functions":
                spar.plotfnc = tok[2].lower() == "yes"

            else:
                issues.append(ParseIssue(lnum, f"Unknown command: {line}"))

        except IndexError:
            issues.append(ParseIssue(lnum, f"Invalid solution parameter command: {line}"))


def _parse_initial_conditions(reader: LineReader, issues: list[ParseIssue]):
    from ..io.restart import read_restart
    from ..model import InitialCondition

    ics: list[InitialCondition] = []
    while True:
        line = reader.next_line()
        if line is None or re.search(r"end.*initial", line, re.I):
            break
        tok = tokenize(line)
        if re.search("read", tok[0], re.I):
            ics.append(read_restart(tok[2]))
        else:
            ic = InitialCondition(Tinit=[parse_float(tok[0])], nds=tok[1:])
            ics.append(ic)
    return ics
