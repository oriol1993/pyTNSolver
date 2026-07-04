"""Per-node and per-conductor CSV writers. Port of wrtcsvnd.m/wrtcsvel.m."""

from __future__ import annotations

from ..model import Model
from ..units import setunits


def write_node_csv(path: str, model: Model) -> None:
    u = setunits(model.spar.units)
    with open(path, "w") as fh:
        fh.write(f'"label","material","volume ({u.V})","temperature ({u.T})"\n')
        for node in model.nodes:
            fh.write(f'"{node.label}","{node.mat}",{node.vol:g},{node.T:g}\n')


def write_conductor_csv(path: str, model: Model) -> None:
    u = setunits(model.spar.units)
    with open(path, "w") as fh:
        fh.write(
            f'"label","type","nd_i","nd_j","T_i ({u.T})","T_j ({u.T})",'
            f'"Q ({u.Q})","U ({u.h})","A ({u.A})"\n'
        )
        for c in model.conductors:
            Ti = model.nodes[c.elnd[0] - 1].T
            Tj = model.nodes[c.elnd[1] - 1].T
            fh.write(f'"{c.label}","{c.type}","{c.nd1}","{c.nd2}",{Ti:g},{Tj:g},{c.Q:g},{c.U:g},{c.A:g}\n')
