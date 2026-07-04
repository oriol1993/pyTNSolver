"""Restart file read/write. Port of ``writerst.m`` / ``readrst.m``.

Plain text, human-readable, unchanged from the original format so files
produced by either implementation can be read by the other:

    time = <t>
    <node label>  <T value>
    ...
"""

from __future__ import annotations

import re

from ..errors import ModelError
from ..model import InitialCondition
from ..tokenizer import LineReader, parse_float, tokenize


def read_restart(path: str) -> InitialCondition:
    """Port of readrst.m: returns one InitialCondition covering every node
    listed in the restart file."""
    try:
        fh = open(path, "r")
    except OSError as exc:
        raise ModelError(f"TNSolver: Cannot open the restart file: {path}") from exc

    ic = InitialCondition()
    with fh:
        reader = LineReader(fh)
        while True:
            line = reader.next_line()
            if line is None:
                print(f"\nRestart file: {path}, has been read.")
                break
            if not re.search(r"time.*=", line, re.I):
                tok = tokenize(line)
                ic.nds.append(tok[0])
                ic.Tinit.append(parse_float(tok[1]))
    return ic


def write_restart(path: str, time: float, node_labels: list[str], temperatures: list[float]) -> None:
    """Port of writerst.m."""
    with open(path, "w") as fh:
        fh.write(f" time = {time:g}\n")
        for label, T in zip(node_labels, temperatures):
            fh.write(f"  {label}  {T:g}\n")
