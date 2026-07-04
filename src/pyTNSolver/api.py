"""Pythonic builder API for constructing TNSolver models directly in Python,
without writing an .inp file.

Mirrors the .inp grammar's own naming (conductor type strings, parameter
names like k/L/A, h/A, sF/A, etc.) so a model built here reads as a direct
transliteration of the equivalent .inp file -- see docs/command_summary.md
or docs/api.md for the parameter list of every conductor type. Values are
plain Python floats/ints in whatever unit system you declare (SI or US);
as in the original, `units=` is label-only (see CHANGES.md) so nothing is
converted for you.
"""

from __future__ import annotations

from typing import Callable, Optional

from .model import (
    BoundaryCondition,
    Conductor,
    Function,
    InitialCondition,
    Model as _Model,
    Node,
    RadiationEnclosure,
    Source,
    TYPE_ELST,
)
from .parser.conductors import parse_conductor_line
from .parser.inp_reader import parse_inp
from .solver import solve as _solve
from .tokenizer import tokenize


def _value_or_function_name(value: Optional[float | str]) -> tuple[Optional[float], Optional[str]]:
    """(value, None) for a plain number, or (None, value) for a function
    name -- mirrors the parser's repeated `[num,status]=str2num(tok); if
    status ... else strX=tok` pattern for a field that may be a literal or
    a Functions-block reference."""
    if value is None or isinstance(value, str):
        return None, value
    return float(value), None


class Results:
    """A solved model's outputs, indexed by label."""

    def __init__(self, model: _Model):
        self._model = model
        self.T = {n.label: n.T for n in model.nodes}
        self.Q = {c.label: c.Q for c in model.conductors}
        self.U = {c.label: c.U for c in model.conductors}
        self.time_history = list(model.time_history)
        self.T_history = [dict(zip(self.T.keys(), row)) for row in model.T_history]

    def __repr__(self) -> str:
        return f"Results(T={self.T!r})"


class Model:
    """Pythonic builder on top of pyTNSolver.model.Model.

    Example::

        import pyTNSolver as tns

        m = tns.Model(type="steady", units="SI")
        m.add_node("1", material="steel", volume=0.001)
        m.add_conductor("c1", "conduction", "1", "Tin", k=45, L=0.01, A=1.0)
        m.add_boundary_condition("fixed_T", T=100, nodes=["Tin"])
        results = m.solve()
        print(results.T["1"], results.Q["c1"])
    """

    def __init__(self, type: str = "steady", units: str = "SI", title: str = "", **solution_parameters):
        from .materials_lib import matlib

        self._model = _Model()
        self._model.materials = matlib()  # same built-in library parse_inp() loads
        spar = self._model.spar
        spar.type = type
        spar.steady = type.lower() == "steady"
        spar.units = units
        spar.title = title
        spar.nlibmat = len(self._model.materials)
        for key, value in solution_parameters.items():
            # CHANGES.md #1: `gravity=` must set spar.g (the field every
            # correlation actually reads), not a same-named-as-the-original
            # dead `spar.gravity` attribute -- see parser/inp_reader.py's
            # identical special-case for the `.inp` "gravity = ..." keyword.
            setattr(spar, "g" if key == "gravity" else key, value)

    # -- direct access to the underlying parsed-model representation ------

    @property
    def raw(self) -> _Model:
        """The underlying pyTNSolver.model.Model (nodes/conductors/etc. as
        parsed-from-.inp-equivalent dataclasses), for anything this
        convenience layer doesn't wrap directly."""
        return self._model

    # -- builder methods, one per .inp block -------------------------------

    def add_node(
        self,
        label: str,
        material: Optional[str] = None,
        rhocv: Optional[float] = None,
        volume: Optional[float] = None,
        volume_function: Optional[str] = None,
    ) -> Node:
        """A Nodes-block entry. Give either `material` (by name, or a
        Functions-block function name for time-varying rho*cv) or `rhocv`
        directly, matching the .inp grammar's two node-line forms."""
        node = Node(label=label, mat=material, rhocv=rhocv, vol=volume, strvol=volume_function)
        self._model.nodes.append(node)
        return node

    def add_conductor(self, label: str, type: str, node_i: str, node_j: str, **params) -> Conductor:
        """A Conductors-block entry. `type` is the same conductor type
        string as the .inp grammar (conduction/convection/radiation/
        EFCcyl/ENCvplate/etc.); `params` are that type's parameters, using
        the same names as the command reference (k, L, A, h, sF, D, vel,
        function=<callable-or-name> for FCuser/NCuser, etc.)."""
        tokens = _tokenize_conductor_call(label, type, node_i, node_j, params)
        issues: list = []
        conductor = parse_conductor_line(tokens, 0, issues)
        if issues:
            raise ValueError("; ".join(str(i) for i in issues))
        self._model.conductors.append(conductor)
        return conductor

    def add_boundary_condition(
        self,
        type: str,
        nodes: list[str],
        T: Optional[float | str] = None,
        q: Optional[float | str] = None,
        A: Optional[float | str] = None,
    ) -> BoundaryCondition:
        """fixed_T (give T) or heat_flux (give q and A).

        Any of T/q/A may be a plain number, or a string naming a Function
        (added via add_function()) for a time-varying value -- same
        either-a-number-or-a-function-name duality as the .inp grammar's
        `fixed_T <Tinf> ...` / `heat_flux <q> <A> ...` lines.
        """
        bc = BoundaryCondition(type=type, nds=list(nodes))
        if type.lower() == "fixed_t":
            bc.Tinf, bc.strTinf = _value_or_function_name(T)
        elif type.lower() == "heat_flux":
            bc.q, bc.strq = _value_or_function_name(q)
            bc.A, bc.strA = _value_or_function_name(A)
        else:
            raise ValueError(f"Unknown boundary condition type: {type}")
        self._model.bcs.append(bc)
        return bc

    def add_source(
        self,
        type: str,
        nodes: list[str],
        qdot: Optional[float | str] = None,
        Q: Optional[float | str] = None,
        thermostat_node: Optional[str] = None,
        Ton: Optional[float] = None,
        Toff: Optional[float] = None,
    ) -> Source:
        """qdot, Qsrc, or tstatQ (give thermostat_node/Ton/Toff).

        `qdot`/`Q` may be a plain number or a string naming a Function
        (added via add_function()) for a time-varying source, same as the
        .inp grammar.
        """
        ntype = {"qdot": 1, "qsrc": 2, "tstatq": 3}.get(type.lower())
        if ntype is None:
            raise ValueError(f"Unknown source type: {type}")
        src = Source(type=type, ntype=ntype, nds=list(nodes))
        if ntype == 1:
            src.qdot, src.strqdot = _value_or_function_name(qdot)
        elif ntype == 2:
            src.Q, src.strQ = _value_or_function_name(Q)
        else:
            src.Q = Q
            src.tstat = thermostat_node
            src.Ton = Ton
            src.Toff = Toff
        self._model.sources.append(src)
        return src

    def add_initial_condition(self, T: float, nodes: list[str] | str = "all") -> InitialCondition:
        """Set the initial temperature `T` for `nodes` (a list of node
        labels), or every node in the model if `nodes="all"` (the
        default). Only meaningful for `type="transient"` models -- a
        steady model ignores initial conditions, same as the .inp grammar's
        `Begin Initial Conditions` block. Without at least one call to this,
        every node starts at T=0 (in whatever units the model uses),
        matching the original's default when no Initial Conditions block is
        given.
        """
        nds = ["all"] if nodes == "all" else list(nodes)
        ic = InitialCondition(Tinit=[T], nds=nds)
        self._model.ics.append(ic)
        return ic

    def add_radiation_enclosure(
        self, labels: list[str], emissivities: list[float], areas: list[float], view_factors: list[list[float]]
    ) -> RadiationEnclosure:
        """A Radiation Enclosure block: `labels`/`emissivities`/`areas` are
        parallel lists, one entry per surface; `view_factors` is the NxN
        geometric view-factor matrix (`view_factors[i][j]` = view factor
        from surface i to surface j; each row should sum to ~1.0, and
        reciprocity `A_i*F_ij == A_j*F_ji` should hold -- see scriptF.qcf()
        to check either yourself before solving).

        At solve time this expands into one `radiation`-type conductor per
        surface pair, named `"<label_i>-<label_j>"` and given `sF` from the
        Gebhart script-F reduction of `view_factors`/`emissivities` (same
        as an .inp `Begin Radiation Enclosure` block) -- those generated
        conductors show up in `model.raw.conductors` and in `Results.Q`
        under those auto-generated labels, not under any label passed here.
        """
        enc = RadiationEnclosure(
            nsurf=len(labels), label=list(labels), emiss=list(emissivities), A=list(areas), F=[list(r) for r in view_factors]
        )
        self._model.enclosures.append(enc)
        return enc

    def add_material(self, material) -> None:
        """Register a pyTNSolver.materials_lib.Material (build one directly,
        or parse one from an .inp-style Material block via
        pyTNSolver.parser.materials.parse_material_block)."""
        self._model.materials.append(material)

    def add_function(self, function: Function) -> None:
        """Register a `pyTNSolver.model.Function` so it can be referenced by
        name from `add_node(material=...)`/`volume_function=`,
        `add_source(qdot=...)`/`Q=`, or `add_boundary_condition(T=...)`/
        `q=`/`A=`. Build the Function directly, e.g.::

            import numpy as np
            from pyTNSolver.model import Function

            m.add_function(Function(name="ramp", indvar=1, type=1,
                                     data=np.array([[0.0, 0.0], [10.0, 100.0]])))
            m.add_source("qdot", qdot="ramp", nodes=["1"])

        `type`: 0=constant (`data` a single float), 1=time table (`data` an
        (N,2) array, linear interpolation), 2=time spline (same shape,
        monotonic/pchip interpolation), 3=polynomial and 4=composite are
        parsed by the original grammar but were never actually evaluated
        there either -- see CHANGES.md #4 -- so both raise
        `NotImplementedError` if solved here. `indvar=1` for every type
        except constant (`indvar=0`), matching readfunc.m.
        """
        self._model.functions.append(function)

    def register_user_correlation(self, name: str, func: Callable) -> None:
        """For FCuser/NCuser conductors: register the Python callable that
        `add_conductor(..., "FCuser", ..., function=name, ...)` refers to."""
        from .elements.user_correlation import register_user_correlation

        register_user_correlation(name, func)

    # -- solve --------------------------------------------------------------

    def solve(self, verbose: bool = False) -> Results:
        if self._model.T is None:  # not yet built (e.g. freshly API-constructed)
            self._model.build()
        _solve(self._model, verbose=verbose)
        return Results(self._model)

    def write_outputs(self, basefilename: str) -> None:
        """Write the same file set as the original tnsolver.m /
        `python -m pyTNSolver`: .out, _nd.csv, _cond.csv, .rst, and (for
        transient models) _timedata.csv."""
        from .io.csv_writer import write_conductor_csv, write_node_csv
        from .io.restart import write_restart
        from .io.writeout import write_out

        write_out(f"{basefilename}.out", self._model)
        write_node_csv(f"{basefilename}_nd.csv", self._model)
        write_conductor_csv(f"{basefilename}_cond.csv", self._model)
        write_restart(
            f"{basefilename}.rst",
            self._model.spar.time,
            [n.label for n in self._model.nodes],
            [n.T for n in self._model.nodes],
        )
        if not self._model.spar.steady:
            from .io.timedata import write_timedata_csv

            write_timedata_csv(f"{basefilename}_timedata.csv", self._model)

    @classmethod
    def from_inp(cls, path: str) -> "Model":
        """Load a legacy .inp file into the builder API (so it can be
        inspected/modified/solved the same way as an API-built model)."""
        from .errors import ParseError

        with open(path, "r") as fh:
            raw_model, issues = parse_inp(fh, path)
        if issues:
            raise ParseError(issues)

        wrapper = cls.__new__(cls)
        wrapper._model = raw_model
        return wrapper


_K_OR_MATERIAL_TYPES = {"conduction", "cylindrical", "spherical"}


def _tokenize_conductor_call(label, ctype, node_i, node_j, params: dict) -> list[str]:
    """Re-tokenize an add_conductor() call into the same token list
    parse_conductor_line() expects from an .inp file, so both entry points
    share one parsing implementation instead of two.
    """
    ctype_lower = ctype.lower()

    if ctype_lower in ("fcuser", "ncuser"):
        function = params["function"]
        function_name = function if isinstance(function, str) else function.__name__
        material = params["material"]
        user_params = params.get("params", [])
        area = params["A"]
        tokens = [label, ctype, node_i, node_j, function_name, material]
        tokens += [repr(float(p)) for p in user_params]
        tokens.append(repr(float(area)))
        return tokens

    ordered = _CONDUCTOR_PARAM_ORDER.get(ctype_lower)
    if ordered is None:
        raise ValueError(f"Unknown conductor type: {ctype}")

    tokens = [label, ctype, node_i, node_j]

    if ctype_lower in _K_OR_MATERIAL_TYPES:
        # conduction/cylindrical/spherical accept either k= (a constant
        # conductivity) or material= (temperature-dependent, looked up from
        # the material library at solve time) -- the .inp grammar's two
        # overloaded forms for these three conductor types.
        if "k" in params:
            tokens.append(repr(float(params["k"])))
        elif "material" in params:
            tokens.append(params["material"])
        else:
            raise TypeError(f"add_conductor({ctype!r}, ...) needs either k= or material=")
        ordered = ordered[1:]  # remaining params after the k/material slot

    for name in ordered:
        if name not in params:
            raise TypeError(f"add_conductor({ctype!r}, ...) missing required parameter: {name}")
        value = params[name]
        tokens.append(value if isinstance(value, str) else repr(float(value)))

    return tokens


_CONDUCTOR_PARAM_ORDER: dict[str, list[str]] = {
    "conduction": ["k_or_material", "L", "A"],
    "cylindrical": ["k_or_material", "ri", "ro", "cylL"],
    "spherical": ["k_or_material", "ri", "ro"],
    "convection": ["h", "A"],
    "ifcduct": ["material", "vel", "D", "A"],
    "efccyl": ["material", "vel", "D", "A"],
    "efcdiamond": ["material", "vel", "D", "A"],
    "efcimpjet": ["material", "vel", "D", "H", "r"],
    "efcplate": ["material", "vel", "xbeg", "xend", "A"],
    "efcsphere": ["material", "vel", "D"],
    "incvenc": ["material", "W", "H", "A"],
    "enchcyl": ["material", "D", "A"],
    "enchplateup": ["material", "L", "A"],
    "enchplatedown": ["material", "L", "A"],
    "encvplate": ["material", "L", "A"],
    "enciplateup": ["material", "H", "L", "theta", "A"],
    "enciplatedown": ["material", "H", "L", "theta", "A"],
    "encsphere": ["material", "D"],
    "radiation": ["sF", "A"],
    "surfrad": ["emissivity", "A"],
    "advection": ["material", "vel", "A"],
    "outflow": ["material", "vel", "A"],
    "fcuser": [],
    "ncuser": [],
}
