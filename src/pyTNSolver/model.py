"""In-memory model data structures and assembly.

Ports the ``nd``/``el``/``bc``/``src``/``ic``/``enc``/``func``/``spar``
struct arrays declared at the top of ``readinp.m``, plus the model assembly
logic in ``init.m`` (auto-creating zero-capacitance nodes for labels that
only ever appear on a conductor/BC/source line, resolving material and
function name references, assigning equation numbers, applying initial
conditions and Dirichlet BC values).

Each MATLAB struct array becomes one dataclass here, field-for-field, so the
original and the port can be read side by side.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional

from .errors import ModelError

# ---------------------------------------------------------------------------
# elst: internal element-type ID, matching the constants readinp.m assigns
# (used to group .out reporting and dispatch elpre/elmat/elpost).
# ---------------------------------------------------------------------------

TYPE_ELST: dict[str, int] = {
    "conduction": 1,
    "convection": 2,
    "radiation": 3,
    "surfrad": 4,
    "advection": 5,
    "efccyl": 6,
    "enchcyl": 7,
    "efcdiamond": 8,
    "enchplateup": 9,
    "enchplatedown": 10,
    "encvplate": 11,
    "enciplateup": 12,
    "enciplatedown": 13,
    "cylindrical": 14,
    "spherical": 15,
    "ifcduct": 16,
    "efcplate": 17,
    "encsphere": 18,
    "efcsphere": 19,
    "efcimpjet": 20,
    "incvenc": 21,
    "fcuser": 22,
    "ncuser": 23,
    "outflow": 30,
}


@dataclass
class SolutionParameters:
    """Port of the ``spar`` struct (readinp.m defaults)."""

    inpfile: str = ""
    title: str = ""
    type: str = "steady"
    steady: bool = True
    units: str = "SI"
    Tunits: str = "C"
    Toff: float = 273.15
    sigma: float = 5.670373e-8
    g: float = 9.80665
    nonlinconv: float = 1.0e-9
    maxit: int = 100
    maxchange: float = 1.0
    begtime: float = 0.0
    endtime: Optional[float] = None
    dt: Optional[float] = None
    ntimesteps: Optional[int] = None
    printint: int = 1
    scrprint: int = 1
    graphviz: bool = False
    plotfnc: bool = False
    nlibmat: int = 0
    nDBC: int = 0
    Dirichlet: list[int] = field(default_factory=list)
    nNBC: int = 0
    Neumann: list[int] = field(default_factory=list)


@dataclass
class Node:
    """Port of the ``nd`` struct."""

    label: str
    mat: Optional[str] = None
    vol: Optional[float] = None
    strvol: Optional[str] = None
    rhocv: Optional[float] = None
    T: float = 0.0
    Told: float = 0.0
    matID: int = 0
    mfncID: int = 0
    vfncID: int = 0
    eqn: int = 0


@dataclass
class Conductor:
    """Port of the ``el`` struct.

    Carries every field any conductor type might use (mirroring the original
    struct-of-optional-fields design) rather than one subclass per type --
    only ``elst`` plus whichever fields that type's ``elpre``/``elmat``
    actually reads are ever populated.
    """

    label: str
    type: str
    nd1: str
    nd2: str
    elst: int = 0

    # bound at Model.build() time from the elements/ registry
    elmat: Optional[Callable] = None
    elpre: Optional[Callable] = None
    elpost: Optional[Callable] = None

    mat: Optional[str] = None
    matID: int = 0

    A: Optional[float] = None
    k: Optional[float] = None
    L: Optional[float] = None
    theta: Optional[float] = None
    ri: Optional[float] = None
    ro: Optional[float] = None
    cylL: Optional[float] = None
    h: Optional[float] = None
    xbeg: Optional[float] = None
    xend: Optional[float] = None
    sF: Optional[float] = None
    emiss: Optional[float] = None
    vel: Optional[float] = None
    mdot: Optional[float] = None
    cp: Optional[float] = None
    D: Optional[float] = None
    W: Optional[float] = None
    H: Optional[float] = None
    r: Optional[float] = None

    function: Optional[Callable] = None
    function_name: Optional[str] = None
    params: list[float] = field(default_factory=list)

    elnd: tuple[int, int] = (0, 0)

    # Physical constants that are MATLAB `global`s in the original (spar.sigma,
    # spar.g), resolved once per unit system. Bound explicitly onto each
    # conductor in Model.build() instead, rather than a Python module-level
    # global, so elements/* stay free of hidden shared mutable state.
    sigma: Optional[float] = None
    g: Optional[float] = None

    # post-processing outputs
    Q: float = 0.0
    U: float = 0.0
    Nu: float = 0.0
    Re: float = 0.0
    Ra: float = 0.0
    hr: float = 0.0


@dataclass
class BoundaryCondition:
    """Port of the ``bc`` struct."""

    type: str
    Tinf: Optional[float] = None
    q: Optional[float] = None
    A: Optional[float] = None
    strTinf: Optional[str] = None
    strq: Optional[str] = None
    strA: Optional[str] = None
    fncTinf: int = 0
    fncq: int = 0
    fncA: int = 0
    nds: list[str] = field(default_factory=list)
    nd: list[int] = field(default_factory=list)


@dataclass
class Source:
    """Port of the ``src`` struct.

    ``ntype``: 1=QDOT, 2=QSRC, 3=TSTATQ.
    ``on`` is new state for the thermostat-hysteresis fix (CHANGES.md #3) --
    the original had no such memory.
    """

    type: str
    ntype: int
    qdot: Optional[float] = None
    strqdot: Optional[str] = None
    fncqdot: int = 0
    Q: Optional[float] = None
    strQ: Optional[str] = None
    fncQ: int = 0
    tstat: Optional[str] = None
    Ton: Optional[float] = None
    Toff: Optional[float] = None
    nds: list[str] = field(default_factory=list)
    nd: list[int] = field(default_factory=list)
    tnd: int = 0
    Sc: list[float] = field(default_factory=list)
    Qtot: float = 0.0
    on: bool = False


@dataclass
class InitialCondition:
    """Port of the ``ic`` struct."""

    Tinit: list[float] = field(default_factory=list)
    nds: list[str] = field(default_factory=list)
    nd: list[int] = field(default_factory=list)


@dataclass
class RadiationEnclosure:
    """Port of the ``enc`` struct."""

    nsurf: int = 0
    label: list[str] = field(default_factory=list)
    emiss: list[float] = field(default_factory=list)
    A: list[float] = field(default_factory=list)
    F: list[list[float]] = field(default_factory=list)
    eln: list[int] = field(default_factory=list)


@dataclass
class Function:
    """Port of the ``func`` struct.

    ``type``: 0=constant, 1=time table (linear), 2=time spline (pchip),
    3=polynomial, 4=composite (parsed, but see CHANGES.md #4: not evaluated).
    """

    name: str
    indvar: int = 0
    type: int = 0
    data: object = None
    range: Optional[tuple[float, float]] = None


def match_by_label(items, label: str, key: str = "label") -> int:
    """Port of init.m's matchnd/matchmat/matchfunc: case-insensitive label
    lookup, 1-based index (0 means "not found"), matching MATLAB's convention.
    """
    label_lower = label.lower()
    for i, item in enumerate(items, start=1):
        if getattr(item, key).lower() == label_lower:
            return i
    return 0


def sort_node_labels(labels: list[str]) -> list[str]:
    """Port of init.m's sortndlabels: numeric labels first (sorted
    numerically), then alphabetic labels (sorted case-insensitively)."""
    numeric: list[tuple[float, str]] = []
    alpha: list[str] = []
    for label in labels:
        try:
            numeric.append((float(label), label))
        except ValueError:
            alpha.append(label)
    numeric.sort(key=lambda pair: pair[0])
    alpha.sort(key=str.lower)
    return [label for _, label in numeric] + alpha


class Model:
    """The assembled thermal network: parsed blocks plus derived structure.

    Construction happens in two steps, matching the original's two
    functions:
      1. Parsing (``parser/inp_reader.py`` or the Pythonic API) populates
         the raw lists below, exactly like ``readinp.m``.
      2. :meth:`build` resolves everything, exactly like ``init.m``: adds
         implicit zero-capacitance nodes, assigns equation numbers, resolves
         material/function references, expands radiation enclosures into
         pairwise radiation conductors, and applies initial conditions.
    """

    def __init__(self):
        self.spar = SolutionParameters()
        self.nodes: list[Node] = []
        self.conductors: list[Conductor] = []
        self.bcs: list[BoundaryCondition] = []
        self.sources: list[Source] = []
        self.ics: list[InitialCondition] = []
        self.enclosures: list[RadiationEnclosure] = []
        self.functions: list[Function] = []
        self.materials: list = []  # pyTNSolver.materials_lib.Material, filled in Phase 2

        # populated by build()
        self.T = None
        self.Q = None

        # populated by solver.solve() for transient models
        self.time_history: list[float] = []
        self.T_history: list[list[float]] = []
        self.Q_history: list[list[float]] = []
        self.U_history: list[list[float]] = []

    # -- lookups matching init.m's matchnd/matchmat/matchfunc -------------

    def find_node_index(self, label: str) -> int:
        return match_by_label(self.nodes, label)

    def find_material_index(self, name: str) -> int:
        return match_by_label(self.materials, name, key="name")

    def find_function_index(self, name: str) -> int:
        return match_by_label(self.functions, name, key="name")

    def get_node(self, label: str) -> Optional[Node]:
        idx = self.find_node_index(label)
        return self.nodes[idx - 1] if idx else None

    def _require_node_index(self, label: str, context: str) -> int:
        idx = self.find_node_index(label)
        if not idx:
            raise ModelError(f"Node {label} not found for {context}.")
        return idx

    def _require_function_index(self, name: str, context: str) -> int:
        idx = self.find_function_index(name)
        if not idx:
            raise ModelError(f"Cannot find matching function {name} for {context}.")
        return idx

    # -- assembly, port of init.m ------------------------------------------

    def build(self) -> None:
        """Resolve the raw parsed blocks into a fully connected model.

        Port of ``init.m``: expands radiation enclosures into pairwise
        radiation conductors, auto-creates zero-capacitance nodes for any
        label that's only ever referenced by a conductor/BC/source, assigns
        equation numbers, resolves material/function references, and
        applies initial conditions plus Dirichlet BC values to the initial
        temperature state.

        Binding each conductor's elmat/elpre/elpost (and evaluating its
        initial Q) is deferred to whatever is registered in
        ``elements/registry.py`` -- once the elements/* modules are
        imported, this step completes automatically; conductor types not
        yet implemented are simply left unbound rather than failing here
        (they'll only fail when actually solved).
        """
        import numpy as np

        from .elements import registry as element_registry
        from .functions_eval import evalfunc
        from .scriptF import qcf, script_f

        time = self.spar.begtime
        eps = np.finfo(float).eps

        # 1. Expand radiation enclosures into pairwise radiation conductors.
        for enc in self.enclosures:
            A = np.array(enc.A, dtype=float)
            F = np.array(enc.F, dtype=float)
            rowsum, symcheck = qcf(A, F)
            for n in range(len(rowsum)):
                if abs(1.0 - rowsum[n]) > 100.0 * eps:
                    print(
                        f"WARNING: Row sum = {rowsum[n]:g}, for surface {enc.label[n]} "
                        "in enclosure, is not equal to 1.0."
                    )
            for n in range(len(symcheck)):
                if abs(symcheck[n]) > 100.0 * eps:
                    print(
                        f"WARNING: Symmetry check = {symcheck[n]:g}, for surface {enc.label[n]} "
                        "in enclosure, is not equal to 0.0."
                    )

            sF = script_f(np.array(enc.emiss, dtype=float), F)

            for j in range(enc.nsurf - 1):
                for k in range(j + 1, enc.nsurf):
                    cond = Conductor(
                        label=f"{enc.label[j]}-{enc.label[k]}",
                        type="radiation",
                        nd1=enc.label[j],
                        nd2=enc.label[k],
                        sF=float(sF[j, k]),
                        A=float(enc.A[j]),
                        elst=TYPE_ELST["radiation"],
                    )
                    self.conductors.append(cond)
                    enc.eln.append(len(self.conductors))

        # 2. Collect every referenced node label and auto-create the ones
        # not already declared in a Nodes block (zero-capacitance/
        # "arithmetic" nodes). Note: the original has a bug here (a
        # `for j=length(x)` missing its `1:` prefix) that only feeds the
        # *last* node of each multi-node BC/Source line into this
        # collection step; replicated exactly since a node referenced
        # elsewhere (e.g. by a conductor) is unaffected, and this only
        # matters for a BC/Source-only node that isn't last on its line.
        labels: list[str] = [n.label for n in self.nodes]
        for c in self.conductors:
            labels.append(c.nd1)
            labels.append(c.nd2)
        for bc in self.bcs:
            if bc.nds:
                labels.append(bc.nds[-1])
        for src in self.sources:
            if src.nds:
                labels.append(src.nds[-1])

        for label in sort_node_labels(list(set(labels))):
            if not self.find_node_index(label):
                self.nodes.append(Node(label=label, mat="N/A", vol=0.0))

        # 3. Locate the internal node index for each conductor's endpoints.
        for c in self.conductors:
            i1 = self._require_node_index(c.nd1, f"element {c.label}")
            i2 = self._require_node_index(c.nd2, f"element {c.label}")
            c.elnd = (i1, i2)

        nnd = len(self.nodes)
        self.T = [0.0] * nnd
        self.Q = [0.0] * len(self.conductors)

        # 4. Equation numbers + initial absolute temperature.
        for n, node in enumerate(self.nodes, start=1):
            node.eqn = n
            node.T = self.spar.Toff
            self.T[n - 1] = node.T
            if node.mat is None:
                node.mat = "N/A"
            if node.vol is None:
                node.vol = 0.0

        # 5. Sources: node indices, thermostat node, function resolution.
        for src in self.sources:
            src.nd = [self._require_node_index(label, f"source {src.type}") for label in src.nds]

            if src.ntype == 3:
                src.tnd = self._require_node_index(src.tstat, f"source {src.type}")
                src.Toff = src.Toff + self.spar.Toff
                src.Ton = src.Ton + self.spar.Toff

            if src.strqdot is not None:
                src.fncqdot = self._require_function_index(src.strqdot, f"source {src.type}")
            if src.strQ is not None:
                src.fncQ = self._require_function_index(src.strQ, f"source {src.type}")
            if src.fncqdot:
                src.qdot = evalfunc(self.functions[src.fncqdot - 1], time)
            if src.fncQ:
                src.Q = evalfunc(self.functions[src.fncQ - 1], time)

        # 6. Material index for nodes (fatal if missing) and elements
        # (silently left unset if missing -- matches the original, which
        # only validates material references for nodes, not conductors).
        for node in self.nodes:
            if node.mat is not None:
                idx = self.find_material_index(node.mat)
                if idx:
                    node.matID = idx
                else:
                    fidx = self.find_function_index(node.mat)
                    if fidx:
                        node.mfncID = fidx
                    else:
                        raise ModelError(f"Cannot find matching material or function for node {node.label} material.")
            if node.strvol is not None:
                node.vfncID = self._require_function_index(node.strvol, f"node {node.label} volume")

        for c in self.conductors:
            if c.mat is not None:
                idx = self.find_material_index(c.mat)
                if idx:
                    c.matID = idx

        # 7. Dirichlet / Neumann bookkeeping.
        dirichlet: list[int] = []
        neumann: list[int] = []
        for i, bc in enumerate(self.bcs, start=1):
            bc.nd = [self._require_node_index(label, "boundary condition") for label in bc.nds]
            if bc.type.lower() == "fixed_t":
                dirichlet.append(i)
                if bc.strTinf is not None:
                    bc.fncTinf = self._require_function_index(bc.strTinf, "BC temperature")
                    bc.Tinf = evalfunc(self.functions[bc.fncTinf - 1], time)
            else:
                neumann.append(i)
                if bc.strq is not None:
                    bc.fncq = self._require_function_index(bc.strq, "BC q")
                    bc.q = evalfunc(self.functions[bc.fncq - 1], time)
                if bc.strA is not None:
                    bc.fncA = self._require_function_index(bc.strA, "BC area")
                    bc.A = evalfunc(self.functions[bc.fncA - 1], time)

        self.spar.nDBC = len(dirichlet)
        self.spar.Dirichlet = dirichlet
        self.spar.nNBC = len(neumann)
        self.spar.Neumann = neumann

        # 8. Initial conditions: default to T=0 (I/O units) everywhere if no
        # Initial Conditions block was given.
        if not self.ics:
            self.ics = [InitialCondition(nd=list(range(1, nnd + 1)), Tinit=[0.0] * nnd)]
        else:
            for ic in self.ics:
                if ic.nds and ic.nds[0].lower() == "all":
                    Tinit = ic.Tinit[0]
                    ic.nd = list(range(1, nnd + 1))
                    ic.Tinit = [Tinit] * nnd
                elif len(ic.Tinit) == 1:
                    Tinit = ic.Tinit[0]
                    ic.nd = [self._require_node_index(label, "initial condition") for label in ic.nds]
                    ic.Tinit = [Tinit] * len(ic.nd)
                else:
                    ic.nd = [self._require_node_index(label, "initial condition") for label in ic.nds]

        for ic in self.ics:
            for j, n in enumerate(ic.nd):
                node = self.nodes[n - 1]
                node.T = ic.Tinit[j] + self.spar.Toff
                self.T[n - 1] = node.T

        # 9. Apply Dirichlet BC values over the initial condition state.
        for i in self.spar.Dirichlet:
            bc = self.bcs[i - 1]
            for n in bc.nd:
                node = self.nodes[n - 1]
                node.T = bc.Tinf + self.spar.Toff
                self.T[n - 1] = node.T

        # 10. Bind element functions and compute each conductor's initial Q,
        # for whichever elst values elements/* has registered so far.
        for c in self.conductors:
            funcs = element_registry.get(c.elst)
            if funcs is None:
                continue
            c.elmat, c.elpre, c.elpost = funcs
            c.sigma = self.spar.sigma
            c.g = self.spar.g
            if c.function_name is not None and c.function is None:
                from .elements.user_correlation import USER_CORRELATIONS

                c.function = USER_CORRELATIONS.get(c.function_name)
                if c.function is None:
                    raise ModelError(f"Cannot locate {c.type} function: {c.function_name}")
            Tel = (self.nodes[c.elnd[0] - 1].T, self.nodes[c.elnd[1] - 1].T)
            c.elpre(c, self.materials, Tel)
            c.Q = c.elpost(c, Tel)
