"""A small steady-state electronics-cooling network: a chip dissipating
2 W, conducted through a thermal interface material to a PCB, which sheds
heat two ways in parallel -- conducted on to a heatsink that convects to
ambient air, and radiated directly to a surrounding enclosure.

The same model as Example_Steady_Chip.inp at the repository root, built
directly with the pyTNSolver Pythonic builder API instead of a text file.
Multi-node/multi-conductor "static" (steady) counterpart to
Example_Transient_5p2.py's single-node transient example, chosen to have
enough nodes and conductors to make a network diagram worth looking at.
Demonstrates rendering that diagram straight to SVG from Python, using
write_graphviz()'s existing .gv output (see
src/pyTNSolver/io/graphviz_writer.py) plus the `graphviz` PyPI package
(the `pyTNSolver[viz]` optional extra).

Run with: python Example_Steady_Chip.py
"""

import shutil

import pyTNSolver
from pyTNSolver.io.graphviz_writer import write_graphviz

m = pyTNSolver.Model(type="steady", units="SI", title="Electronics cooling network")

m.add_node("chip", volume=1.0e-6)  # for qdot: Q = qdot*vol
m.add_node("pcb", volume=1.0e-5)
m.add_node("heatsink", volume=1.0e-5)

m.add_conductor("c_chip_pcb", "conduction", "chip", "pcb", k=1.5, L=0.0005, A=0.0001)  # TIM layer
m.add_conductor("c_pcb_hs", "conduction", "pcb", "heatsink", k=200.0, L=0.003, A=0.0005)  # copper spreader
m.add_conductor("c_hs_air", "convection", "heatsink", "air", h=15.0, A=0.02)  # passive heatsink
m.add_conductor("c_pcb_case", "surfrad", "pcb", "case", emissivity=0.85, A=0.005)

m.add_source("qdot", qdot=2.0e6, nodes=["chip"])  # 2e6 W/m^3 * 1e-6 m^3 = 2 W

m.add_boundary_condition("fixed_T", T=25.0, nodes=["air"])
m.add_boundary_condition("fixed_T", T=25.0, nodes=["case"])

if __name__ == "__main__":
    results = m.solve(verbose=True)

    print("\nSteady-state temperatures:")
    for label, T in results.T.items():
        print(f"  {label}: {T:.2f} C")

    gv_path = "Example_Steady_Chip.gv"
    write_graphviz(gv_path, m.raw)
    print(f"\nWrote {gv_path}")

    # Optional: render the .gv straight to SVG from Python. This needs the
    # `graphviz` package (pyTNSolver[viz] extra) *and* the Graphviz system
    # binaries (the `dot` executable) -- the Python package is only a thin
    # wrapper around that external program, so `pip install` alone can't
    # supply it on any platform. Install `dot` with:
    #   - Windows: `winget install Graphviz.Graphviz` (or the installer at
    #     https://graphviz.org/download/, or `choco install graphviz`).
    #     conda users can instead run
    #     `conda install -c conda-forge python-graphviz`, which bundles a
    #     working `dot` binary with no separate PATH step.
    #   - macOS: `brew install graphviz`
    #   - Linux: `apt install graphviz` / `dnf install graphviz` / etc.
    if shutil.which("dot") is None:
        print(
            "\n(`dot` executable not found on PATH -- skipping SVG render; "
            "see this script's comments above for how to install Graphviz)"
        )
    else:
        try:
            import graphviz
        except ImportError:
            print(
                "\n(graphviz package not installed -- skipping SVG render; "
                "`pip install pyTNSolver[viz]` to enable it)"
            )
        else:
            out_path = graphviz.render("dot", "svg", gv_path)
            print(f"Wrote {out_path}")
            # graphviz.view() is the package's rough equivalent of
            # matplotlib's plt.show(): it just hands the rendered file off
            # to the OS's default viewer for that file type (a browser,
            # an image viewer, ...) rather than opening a Python-native
            # window, and has no way to report whether that viewer
            # actually opened -- best-effort, so failures here shouldn't
            # be fatal to the example.
            try:
                graphviz.view(out_path)
            except Exception as exc:
                print(f"(couldn't open a viewer for {out_path}: {exc})")
