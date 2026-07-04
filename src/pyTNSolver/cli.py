"""Command-line entry point mirroring tnsolver.m's overall flow: parse,
build, solve, and write the full set of output files."""

from __future__ import annotations

import sys

from .errors import ParseError
from .io.csv_writer import write_conductor_csv, write_node_csv
from .io.restart import write_restart
from .io.writeout import write_out
from .model import Model
from .parser.inp_reader import parse_inp
from .solver import solve

_VERDATE = "Version 0.9.3-py, August 19, 2018"


def run(basefilename: str, quiet: bool = False) -> Model:
    """Port of tnsolver.m: parse `<basefilename>.inp`, solve, and write
    `<basefilename>.out`, `_nd.csv`, `_cond.csv`, `.rst`, and (if requested
    in Solution Parameters) `.gv` / function PDFs."""
    verbose = not quiet

    if verbose:
        print("\n**********************************************************")
        print("*                                                        *")
        print("*          TNSolver - A Thermal Network Solver           *")
        print("*                                                        *")
        print(f"*           {_VERDATE:>33s}            *")
        print("*                                                        *")
        print("**********************************************************")

    infile = f"{basefilename}.inp"
    if verbose:
        print(f"\nReading the input file: {infile}")

    with open(infile, "r") as fh:
        model, issues = parse_inp(fh, basefilename)

    if issues:
        print("\nTNSolver: Errors reading the input file.\nPlease correct them and try again.\n")
        raise ParseError(issues)

    if verbose:
        print("\nInitializing the thermal network model ...")
    model.build()

    if model.spar.plotfnc and model.functions:
        from .io.function_plots import plot_function

        for func in model.functions:
            plot_function(func)

    if verbose:
        kind = "steady" if model.spar.steady else "transient"
        print(f"\nStarting solution of a {kind} thermal network model ...")
    solve(model, verbose=verbose)

    if not model.spar.steady:
        from .io.timedata import write_timedata_csv

        timedatafile = f"{basefilename}_timedata.csv"
        write_timedata_csv(timedatafile, model)
        if verbose:
            print(f"\nTime data has been written to: {timedatafile}")

    outfile = f"{basefilename}.out"
    write_out(outfile, model)
    if verbose:
        print(f"\nResults have been written to: {outfile}")

    ndfile = f"{basefilename}_nd.csv"
    write_node_csv(ndfile, model)
    if verbose:
        print(f"\nNode results have been written to: {ndfile}")

    condfile = f"{basefilename}_cond.csv"
    write_conductor_csv(condfile, model)
    if verbose:
        print(f"\nConductor results have been written to: {condfile}")

    rstfile = f"{basefilename}.rst"
    write_restart(rstfile, model.spar.time, [n.label for n in model.nodes], [n.T for n in model.nodes])
    if verbose:
        print(f"\nRestart has been written to: {rstfile}")

    if model.spar.graphviz:
        from .io.graphviz_writer import write_graphviz

        gvfile = f"{basefilename}.gv"
        write_graphviz(gvfile, model)
        if verbose:
            print(f"\nGraphviz dot file has been written to: {gvfile}")

    if verbose:
        print("\nAll done ...\n")

    return model


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("Usage: python -m pyTNSolver <basefilename> [quiet]", file=sys.stderr)
        return 1
    basefilename = argv[0]
    quiet = len(argv) > 1 and argv[1].lower() == "quiet"
    run(basefilename, quiet=quiet)
    return 0


if __name__ == "__main__":
    sys.exit(main())
