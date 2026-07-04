"""pyTNSolver: a Python port of TNSolver, a lumped-parameter thermal network solver.

Two ways to build a model:

- ``pyTNSolver.Model`` -- the Pythonic builder API (api.py): add_node(),
  add_conductor(), add_boundary_condition(), etc., then .solve().
- ``pyTNSolver.load_inp(path)`` -- parse a legacy .inp file directly into the
  lower-level data model (model.py: Node/Conductor/... dataclasses matching
  the original MATLAB structs field-for-field), for callers who want direct
  access to that representation (e.g. the golden-file verification tests).
  ``pyTNSolver.Model.from_inp(path)`` wraps the same parse in the builder API.
"""

from .api import Model, Results
from .errors import ModelError, ParseError, ParseIssue
from .model import Model as RawModel
from .model import (
    BoundaryCondition,
    Conductor,
    Function,
    InitialCondition,
    Node,
    RadiationEnclosure,
    SolutionParameters,
    Source,
)


def load_inp(path: str) -> RawModel:
    """Parse and build a RawModel from a legacy .inp file.

    Port of the readinp.m + init.m portion of tnsolver.m: raises
    ParseError immediately if the input file has any parse errors (same as
    tnsolver.m checking ``inperr`` before calling ``init``), otherwise
    returns a fully built RawModel ready to solve (see solver.solve()).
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
    "RawModel",
    "Results",
    "SolutionParameters",
    "Source",
    "load_inp",
]
