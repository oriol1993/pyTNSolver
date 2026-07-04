"""Transient time-history CSV writer. Port of wrttime.m.

Wide format: one row per printed time step, columns time, T_<node> for
every node, Q_<conductor> and U_<conductor> for every conductor. Unlike the
original (which writes incrementally as tnsdriver.m's time loop runs),
solver.solve() buffers the full history in model.time_history/T_history/
Q_history first, so this writer just dumps it in one pass -- same file
contents, decoupled from solve() so a Model can be solved without needing
an on-disk destination at all.
"""

from __future__ import annotations

from ..model import Model


def write_timedata_csv(path: str, model: Model) -> None:
    with open(path, "w") as fh:
        fh.write(' "time",')
        for node in model.nodes:
            fh.write(f' "T_{node.label}",')
        for c in model.conductors:
            fh.write(f' "Q_{c.label}",')
        for c in model.conductors:
            fh.write(f' "U_{c.label}",')
        fh.write("\n")

        for time, T_row, Q_row, U_row in zip(
            model.time_history, model.T_history, model.Q_history, model.U_history
        ):
            fh.write(f" {time:g},")
            for T in T_row:
                fh.write(f" {T:g},")
            for Q in Q_row:
                fh.write(f" {Q:g},")
            for U in U_row:
                fh.write(f" {U:g},")
            fh.write("\n")
