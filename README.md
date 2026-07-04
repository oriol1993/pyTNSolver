# tnsolver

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

## Install

```
pip install -e .
```

## Two ways to build a model

### From a legacy `.inp` file

```python
import tnsolver

model = tnsolver.load_inp("Examples/compwall/cwall1a.inp")
from tnsolver.solver import solve
solve(model, verbose=False)

for node in model.nodes:
    print(node.label, node.T)
```

### With the Pythonic builder API

The same composite-wall model (`Examples/compwall/cwall1a.inp`), built
directly in Python instead of a text file:

```python
import tnsolver

m = tnsolver.Model(type="steady", units="SI", title="Composite wall")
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
reference (`Docs/TNSolver_commands.pdf`) for that conductor type -- e.g.
`k`/`L`/`A` for `conduction`, `h`/`A` for `convection`, `sF`/`A` for
`radiation`, `material`/`vel`/`D`/`A` for `EFCcyl`, etc. `Model.from_inp(path)`
loads a `.inp` file into the same builder API (so it can be inspected or
modified further); `Model.write_outputs(basefilename)` writes the same
`.out`/`_nd.csv`/`_cond.csv`/`.rst`/`_timedata.csv` file set the original
`tnsolver.m` (and `python -m tnsolver`) produces.

See **[docs/api.md](docs/api.md)** for the full API reference: every method,
every conductor type's required keyword arguments, materials, functions,
and the `Results` object.

## CLI

```
python -m tnsolver <basefilename> [quiet]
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
