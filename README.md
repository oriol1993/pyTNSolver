<p align="center">
  <img src="docs/assets/logo.png" alt="pyTNSolver logo" width="260">
</p>

# pyTNSolver

A Python port of [TNSolver](TNSolver_v0p9p3/), a lumped-parameter thermal
network solver (nodes + conductors + sources + boundary conditions, steady
and transient, with a large convection-correlation library and radiation
enclosures), originally written in Octave/MATLAB by Bob Cochran (Applied
CHT). This is a faithful, line-for-line port -- see [CHANGES.md](CHANGES.md)
for the small number of intentional behavioral deviations from the original.

> **Disclaimer:** This port was produced automatically by Claude (Anthropic),
> an AI coding assistant, with human oversight but without independent
> engineering review beyond the automated test suite in `tests/`. It has
> not been reviewed by a thermal engineer or the original TNSolver author.
> The test suite cross-checks numerous cases against the real Octave/MATLAB
> solver (see `tests/golden/`), but this does not guarantee correctness for
> every input or edge case. Verify results independently before relying on
> this for engineering work.

Licensed under the GPL-3.0-or-later, same as the original -- see
[License](#license) below.

## Install

```
pip install -e .
```

## Example

[`Example_Transient_5p2.inp`](Example_Transient_5p2.inp) at the repository
root is a single worked example kept for a quick sanity check: a transient
lumped-capacitance (Biot number) cooling problem from Bergman, Lavine,
Incropera & DeWitt, *Fundamentals of Heat and Mass Transfer* -- the same
problem the original manual used for its transient output-file figures.
Run it with:

```
python -m pyTNSolver Example_Transient_5p2 quiet
```

or load it directly: `pyTNSolver.load_inp("Example_Transient_5p2.inp")`.

[`Example_Transient_5p2.py`](Example_Transient_5p2.py) is the exact same
model, built directly with the Pythonic builder API instead of a text file
(verified to solve to the same result, `T=218.72 C` at `t=10 s`). Run it
with:

```
python Example_Transient_5p2.py
```

It also plots node "1"'s cooling curve to `Example_Transient_5p2_T.png` if
`matplotlib` is installed (`pip install pyTNSolver[plots]`); without it,
the script still runs and just skips the plot. It writes its `.out`/
`_nd.csv`/`_cond.csv`/`.rst` files under the same `Example_Transient_5p2`
basename as the `.inp`-driven CLI run above, so running both in the same
directory leaves whichever ran last.

[`Example_Steady_Chip.inp`](Example_Steady_Chip.inp) is a small
steady-state, multi-node network (a chip cooled through a PCB to a
heatsink/ambient air and by radiation to an enclosure) chosen to make a
network diagram worth looking at. Run it with:

```
python -m pyTNSolver Example_Steady_Chip quiet
```

[`Example_Steady_Chip.py`](Example_Steady_Chip.py) is the same model
built with the Pythonic builder API (verified to solve to the same
result). It additionally writes a GraphViz `.gv` file via
`write_graphviz()` and, if the `graphviz` package is installed
(`pip install pyTNSolver[viz]`) *and* the Graphviz `dot` executable is
available on `PATH`, renders it straight to SVG from Python. `graphviz`
is only a wrapper around that external `dot` program, so pip can't
install the renderer itself -- see the script's comments for how to get
`dot` on Windows/macOS/Linux (including a conda-forge option that bundles
the binary with no separate PATH step). Run it with:

```
python Example_Steady_Chip.py
```

The broader set of original vendor example files that used to live under
`Examples/` has been removed -- this port's own verification suite in
`tests/golden/` now covers that ground with self-authored, Octave-
cross-checked fixtures instead.

## Two ways to build a model

### From a legacy `.inp` file

```python
import pyTNSolver

model = pyTNSolver.load_inp("tests/golden/cases/composite_wall_series_parallel/model.inp")
from pyTNSolver.solver import solve
solve(model, verbose=False)

for node in model.nodes:
    print(node.label, node.T)
```

### With the Pythonic builder API

The same composite-wall model
(`tests/golden/cases/composite_wall_series_parallel/model.inp`), built
directly in Python instead of a text file:

```python
import pyTNSolver

m = pyTNSolver.Model(type="steady", units="SI", title="Composite wall")
m.add_conductor("100", "conduction", "Tin", "1", k=1.0, L=1.0, A=2.0)
m.add_conductor("101", "conduction", "1",   "2", k=0.001, L=3.0, A=1.0)
m.add_conductor("102", "conduction", "1",   "2", k=2.0, L=3.0, A=1.0)
m.add_conductor("103", "conduction", "2", "Tout", k=1.0, L=1.0, A=2.0)
m.add_boundary_condition("fixed_T", T=100.0, nodes=["Tin"])
m.add_boundary_condition("fixed_T", T=0.0, nodes=["Tout"])

results = m.solve()
print(results.T)   # {'100': ..., '1': 79.994, '2': 20.006, 'Tin': 100.0, 'Tout': 0.0}
print(results.Q)   # per-conductor heat flow, keyed by label
```

`add_conductor`'s keyword arguments use the same names as the `.inp` command
reference (`docs/command_summary.md`) for that conductor type -- e.g.
`k`/`L`/`A` for `conduction`, `h`/`A` for `convection`, `sF`/`A` for
`radiation`, `material`/`vel`/`D`/`A` for `EFCcyl`, etc. `Model.from_inp(path)`
loads a `.inp` file into the same builder API (so it can be inspected or
modified further); `Model.write_outputs(basefilename)` writes the same
`.out`/`_nd.csv`/`_cond.csv`/`.rst`/`_timedata.csv` file set the original
`tnsolver.m` (and `python -m pyTNSolver`) produces.

See **[docs/api.md](docs/api.md)** for the full API reference: every method,
every conductor type's required keyword arguments, materials, functions,
and the `Results` object.

## User manual

**[docs/user_manual.md](docs/user_manual.md)** (also built as a PDF,
[docs/pyTNSolver_user_manual.pdf](docs/pyTNSolver_user_manual.pdf))
is a from-scratch rewrite of the original `Docs/TNSolver_user_manual.pdf`
for this port: the same physics, the same equations and correlation
tables, the same `.inp` grammar per block, updated throughout with the
Python builder API alongside every example and clearly-flagged "Port
change" notes wherever behavior differs from the original (cross-referenced
to `CHANGES.md`). It was written independently rather than copied from the
original, which is a copyrighted document.

Regenerate the PDF after editing the Markdown source with:

```
pandoc docs/user_manual.md -o docs/pyTNSolver_user_manual.pdf \
  --pdf-engine=xelatex -V geometry:margin=1in \
  -V mainfont="Liberation Serif" -V monofont="Liberation Mono" --no-highlight
```

(`--no-highlight` and the explicit fonts work around this machine's
minimal TeX Live install -- drop them if you have `framed.sty` and
variable-font support available.)

**[docs/command_summary.md](docs/command_summary.md)** (PDF:
[docs/pyTNSolver_command_summary.pdf](docs/pyTNSolver_command_summary.pdf))
is the same treatment for the original's 4-page `Docs/TNSolver_commands.pdf`
quick reference -- every `.inp` block's exact syntax next to its Python
`add_*` call, in one compact document. Regenerate with:

```
pandoc docs/command_summary.md -o docs/pyTNSolver_command_summary.pdf \
  --pdf-engine=xelatex -V geometry:margin=0.75in -V fontsize=10pt \
  -V mainfont="Liberation Serif" -V monofont="Liberation Mono" --no-highlight
```

## CLI

```
python -m pyTNSolver <basefilename> [quiet]
```

Reads `<basefilename>.inp` and writes the full original output-file set,
matching the MATLAB/Octave `tnsolver(basefilename, 'quiet')` call.

## Running the original for comparison

The original Octave/MATLAB source lives in `TNSolver_v0p9p3/` and can be run
directly (`octave-cli`) for cross-checking:

```
octave-cli --eval "addpath('TNSolver_v0p9p3'); tnsolver('some_model')"
```

## Tests

```
pip install -e ".[test]"
pytest
```

`tests/unit/` covers the parser, materials/functions engine, individual
conductor correlations, and the solver -- several cases are cross-verified
directly against the real Octave solver's output. `tests/api/` confirms
models built via the Pythonic API match their `.inp`-file equivalents.

## License

The original TNSolver is licensed under the GNU General Public License,
version 3 or later (GPLv3+) -- Copyright (C) Robert J. Cochran, Applied
Computational Heat Transfer (see `TNSolver_v0p9p3/LICENSE.txt` and the
license header in `TNSolver_v0p9p3/tnsolver.m`). This repository -- the
Python port in `src/pyTNSolver/`, and everything else in it -- is
distributed under the same license, **GPL-3.0-or-later**; see
[`LICENSE`](LICENSE) at the repository root for the full text. A faithful
port that reproduces the original's logic and structure is a derivative
work under copyright law, so it carries the same license as the original,
as GPL requires.

`CHANGES.md` documents every intentional behavioral difference from the
original. The new documentation this port adds (`docs/user_manual.md`,
`docs/api.md`, `docs/command_summary.md`, and their rendered PDFs) was
written independently rather than copied from the original's PDFs.

> **Note on the original documentation:** the original TNSolver's user
> manual and command-summary PDFs (Robert J. Cochran, "©2016 Robert J.
> Cochran" on their title pages) had no license statement of their own,
> unlike the GPL'd source -- copyright default is "all rights reserved"
> absent other terms. They are **not included in this repository**; the
> `docs/` directory contains only this port's own, independently-written
> replacements. If you have a copy of the originals and want to confirm
> their redistribution terms, ask the original author,
> rjc@heattransfer.org.
