"""Radiation enclosure script-F (Gebhart absorption factor) calculation.

Port of ``scriptF.m`` and ``QCF.m``.

Reference: B. Gebhart, "Heat Transfer," McGraw-Hill, New York, 2nd ed., 1971.
"""

from __future__ import annotations

import numpy as np


def script_f(emiss: np.ndarray, F: np.ndarray) -> np.ndarray:
    """[sF] = scriptF(emiss, F): script-F from view factors and emissivities.

    ``(I - F@rho) @ B = F @ eps``, then ``sF = eps @ B``, where
    ``rho = I - eps`` is the reflectivity diagonal.
    """
    emiss = np.asarray(emiss, dtype=float)
    F = np.asarray(F, dtype=float)
    nsurf = len(emiss)

    I = np.eye(nsurf)
    eps = np.diag(emiss)
    rho = I - eps

    B = np.linalg.solve(I - F @ rho, F @ eps)
    return eps @ B


def qcf(A: np.ndarray, F: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """[rowsum, symcheck] = QCF(A, F): quality check for a view factor matrix.

    ``rowsum`` should be 1.0 for every surface; ``symcheck`` (the row sum of
    ``A_i F_ij - A_j F_ji``) should be 0.0 for every surface (reciprocity).
    """
    A = np.asarray(A, dtype=float)
    F = np.asarray(F, dtype=float)

    rowsum = F.sum(axis=1)
    AF = np.diag(A) @ F
    symcheck = (AF - AF.T).sum(axis=1)
    return rowsum, symcheck
