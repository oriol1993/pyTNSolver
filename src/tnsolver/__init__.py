"""tnsolver: a Python port of TNSolver, a lumped-parameter thermal network solver."""

from .errors import ModelError, ParseError, ParseIssue
from .model import (
    BoundaryCondition,
    Conductor,
    Function,
    InitialCondition,
    Model,
    Node,
    RadiationEnclosure,
    SolutionParameters,
    Source,
)


def load_inp(path: str) -> Model:
    """Parse and build a Model from a legacy .inp file.

    Port of the readinp.m + init.m portion of tnsolver.m: raises
    ParseError immediately if the input file has any parse errors (same as
    tnsolver.m checking ``inperr`` before calling ``init``), otherwise
    returns a fully built Model ready to solve.
    """
    from .parser.inp_reader import parse_inp

    with open(path, "r") as fh:
        model, issues = parse_inp(fh, path)

    if issues:
        raise ParseError(issues)

    model.build()
    return model


__all__ = [
    "BoundaryCondition",
    "Conductor",
    "Function",
    "InitialCondition",
    "Model",
    "ModelError",
    "Node",
    "ParseError",
    "ParseIssue",
    "RadiationEnclosure",
    "SolutionParameters",
    "Source",
    "load_inp",
]
