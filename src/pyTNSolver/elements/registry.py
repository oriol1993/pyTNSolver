"""Registry mapping elst (element-type ID) -> (elmat, elpre, elpost).

In the original, ``readinp.m``/``init.m`` bind MATLAB function handles
(``@elmat_conduction`` etc.) onto each conductor as it's parsed or as
radiation-enclosure conductors are generated. Here that binding is deferred
to :meth:`pyTNSolver.model.Model.build`, which looks up each conductor's
``elst`` here. Each ``elements/*`` module calls :func:`register` for the
types it implements when imported.
"""

from __future__ import annotations

from typing import Callable, NamedTuple, Optional


class ElementFuncs(NamedTuple):
    elmat: Callable
    elpre: Callable
    elpost: Callable


_REGISTRY: dict[int, ElementFuncs] = {}


def register(elst: int, elmat: Callable, elpre: Callable, elpost: Callable) -> None:
    _REGISTRY[elst] = ElementFuncs(elmat, elpre, elpost)


def get(elst: int) -> Optional[ElementFuncs]:
    return _REGISTRY.get(elst)
