"""Biot cooling problem - Example 5.2, p. 290, in [BLID11] (Bergman, Lavine,
Incropera & DeWitt, "Fundamentals of Heat and Mass Transfer").

The same model as Example_Transient_5p2.inp at the repository root, built
directly with the pyTNSolver Pythonic builder API instead of a text file.
See README.md for background on both.

Run with: python Example_Transient_5p2.py
"""

import pyTNSolver

m = pyTNSolver.Model(
    type="transient",
    units="SI",
    title="Biot cooling example problem 5.2",
    begtime=0.0,
    endtime=10.0,
    ntimesteps=100,
    printint=1,
    nonlinconv=1.0e-9,
    maxit=15,
)

# Node 1: a small sphere. rho*c_v = 8500 kg/m^3 * 400 J/kg-K = 3.4e6 J/m^3-K,
# V = 4/3*pi*(0.0007/2)^3
m.add_node("1", rhocv=3.4e6, volume=1.7959e-10)

# Convection to ambient air (node T_a): h = 400 W/m^2-K, A = 4*pi*(0.0007/2)^2
m.add_conductor("10", "convection", "1", "T_a", h=400.0, A=1.5394e-06)
# Radiation to the surroundings (node T_r): emissivity = 0.9
m.add_conductor("20", "surfrad", "1", "T_r", emissivity=0.9, A=1.5394e-06)

m.add_boundary_condition("fixed_T", T=200.0, nodes=["T_a"])
m.add_boundary_condition("fixed_T", T=400.0, nodes=["T_r"])

m.add_initial_condition(25.0, nodes=["1"])

if __name__ == "__main__":
    results = m.solve(verbose=True)

    print("\nFinal state at t=10.0 s:")
    for label, T in results.T.items():
        print(f"  {label}: {T:.4f} C")

    m.write_outputs("Example_Transient_5p2")
    print("\nWrote Example_Transient_5p2.out / _nd.csv / _cond.csv / _timedata.csv / .rst")

    # Optional: plot node "1"'s cooling curve. Requires matplotlib (the
    # `pyTNSolver[plots]` extra); this example runs fine without it. Left
    # open (no plt.close()) and drawn with whatever backend is already
    # active, so it shows up in Spyder's plot pane / any interactive
    # console instead of only being saved to disk.
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("\n(matplotlib not installed -- skipping plot; `pip install pyTNSolver[plots]` to enable it)")
    else:
        t = results.time_history
        T = [row["1"] for row in results.T_history]

        fig, ax = plt.subplots()
        ax.plot(t, T)
        ax.set_xlabel("time (s)")
        ax.set_ylabel("T (C)")
        ax.set_title("Example 5.2: Biot cooling of a small sphere")
        ax.grid(True)
        fig.savefig("Example_Transient_5p2_T.png")
        print("Wrote Example_Transient_5p2_T.png")
        plt.show()
