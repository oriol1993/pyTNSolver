"""GraphViz DOT file writer. Port of writegv.m, with one deliberate
simplification (pre-approved in the port plan): the original hand-rolls a
~300-line perceptually-uniform (CIELAB/Msh) diverging colormap. Here we
linearly interpolate directly in RGB between the same two endpoint colors
(cool blue / warm red) -- visually equivalent for this purpose, without
reimplementing Moreland's Lab<->Msh colorspace math for a cosmetic
visualization feature.
"""

from __future__ import annotations

from ..model import Model
from ..units import setunits

_RGB_COOL = (0.230, 0.299, 0.754)
_RGB_WARM = (0.706, 0.016, 0.150)


def _color_hex(value: float, vmin: float, vmax: float) -> str:
    s = 0.5 if vmax == vmin else (value - vmin) / (vmax - vmin)
    s = max(0.0, min(1.0, s))
    r = _RGB_COOL[0] + s * (_RGB_WARM[0] - _RGB_COOL[0])
    g = _RGB_COOL[1] + s * (_RGB_WARM[1] - _RGB_COOL[1])
    b = _RGB_COOL[2] + s * (_RGB_WARM[2] - _RGB_COOL[2])
    return "#{:02X}{:02X}{:02X}".format(round(r * 255), round(g * 255), round(b * 255))


def write_graphviz(path: str, model: Model) -> None:
    u = setunits(model.spar.units)
    T_values = [n.T for n in model.nodes]
    Q_values = [c.Q for c in model.conductors]
    Tmin, Tmax = min(T_values), max(T_values)
    Qmin, Qmax = (min(Q_values), max(Q_values)) if Q_values else (0.0, 0.0)

    dirichlet_nodes = {label for i in model.spar.Dirichlet for label in model.bcs[i - 1].nds}

    with open(path, "w") as fh:
        fh.write('digraph TNSolver {\nsize = "6, 3";\n')
        fh.write("orientation=portrait;\n")
        fh.write("rankdir=LR;\n")
        fh.write('graph [fontname="Helvetica", fontsize=20.0];\n')
        fh.write('node [fontname="Helvetica", fontsize=20.0, style="filled"];\n')
        fh.write('edge [fontname="Helvetica", fontsize=20.0, penwidth=5];\n')

        for c in model.conductors:
            color = _color_hex(c.Q, Qmin, Qmax)
            fh.write(f' {c.nd1} -> {c.nd2} [label = "{c.label}\\n{c.Q:g} {u.Q}", color="{color}"];\n')

        for node in model.nodes:
            color = _color_hex(node.T, Tmin, Tmax)
            fh.write(f' {node.label} [label = "{node.label}\\n{node.T:g} {u.T}", fillcolor = "{color}"]\n')

        for label in dirichlet_nodes:
            fh.write(f" {label} [shape=triangle];\n")

        fh.write("}\n")
