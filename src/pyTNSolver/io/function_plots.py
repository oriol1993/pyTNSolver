"""Plot each Function to a PDF. Port of plotfunc.m.

Requires matplotlib (the `pyTNSolver[plots]` optional dependency) -- only
imported here, not by the rest of the package, so the core solver has no
hard dependency on a plotting library.
"""

from __future__ import annotations

import numpy as np

from ..model import Function


def plot_function(func: Function, out_dir: str = ".") -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()

    if func.type == 0:  # constant
        X = np.linspace(0, 1, 10)
        Y = np.full(10, func.data)
        ax.plot(X, Y)
        ax.set_title(f"Constant Function: {func.name}")
    elif func.type == 1:  # piecewise linear (table)
        data = np.asarray(func.data, dtype=float)
        X = np.linspace(data[0, 0], data[-1, 0], 1000)
        Y = np.interp(X, data[:, 0], data[:, 1])
        ax.plot(X, Y)
        ax.plot(data[:, 0], data[:, 1], "o")
        ax.set_title(f"Piecewise Linear (Table) Time Function: {func.name}")
    elif func.type == 2:  # spline
        from scipy.interpolate import PchipInterpolator

        data = np.asarray(func.data, dtype=float)
        X = np.linspace(data[0, 0], data[-1, 0], 1000)
        Y = PchipInterpolator(data[:, 0], data[:, 1])(X)
        ax.plot(X, Y)
        ax.plot(data[:, 0], data[:, 1], "o")
        ax.set_title(f"Spline Time Function: {func.name}")
    else:
        plt.close(fig)
        return

    ax.set_xlabel("time")
    ax.set_ylabel("f(t)")
    fig.savefig(f"{out_dir}/{func.name}.pdf")
    plt.close(fig)
