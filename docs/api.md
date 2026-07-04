# pyTNSolver Python API reference

This is the reference for the Pythonic builder API (`pyTNSolver.Model`,
`src/pyTNSolver/api.py`). For the legacy `.inp` file format itself, see
`docs/command_summary.md` — the builder API's naming intentionally
mirrors that grammar, and this document cross-references it throughout.

- [`pyTNSolver.Model`](#pytnsolvermodel)
  - [`Model(...)` constructor](#modeltype-units-title-solution_parameters)
  - [`add_node`](#add_node)
  - [`add_conductor`](#add_conductor)
  - [`add_boundary_condition`](#add_boundary_condition)
  - [`add_source`](#add_source)
  - [`add_initial_condition`](#add_initial_condition)
  - [`add_radiation_enclosure`](#add_radiation_enclosure)
  - [`add_material`](#add_material)
  - [`add_function`](#add_function)
  - [`register_user_correlation`](#register_user_correlation)
  - [`solve`](#solve)
  - [`write_outputs`](#write_outputs)
  - [`Model.from_inp`](#modelfrom_inppath)
  - [`.raw`](#raw)
- [`pyTNSolver.Results`](#pytnsolverresults)
- [Conductor type reference](#conductor-type-reference) (every `add_conductor` type and its keyword arguments)
- [`pyTNSolver.load_inp`](#pytnsolverload_inp) (the other entry point)

---

## `pyTNSolver.Model`

### `Model(type=, units=, title=, **solution_parameters)`

```python
import pyTNSolver
m = pyTNSolver.Model(type="steady", units="SI", title="My model")
```

| Parameter | Type | Default | Notes |
|---|---|---|---|
| `type` | `"steady"` \| `"transient"` | `"steady"` | Sets `spar.steady` accordingly. |
| `units` | `"SI"` \| `"US"` | `"SI"` | **Label-only** (see CHANGES.md) — does not convert any values you pass in. |
| `title` | `str` | `""` | Free text, only used in the `.out` report header. |
| `**solution_parameters` | — | — | Any other `Begin Solution Parameters` field, by its `spar` name (see table below). |

Common `**solution_parameters` keys (all optional):

| Key | Meaning | Default |
|---|---|---|
| `begtime` | Transient start time | `0.0` |
| `endtime` | Transient end time | required for transient |
| `dt` | Time step (give this or `ntimesteps`) | — |
| `ntimesteps` | Number of time steps (alternative to `dt`) | — |
| `printint` | Print every Nth time step to the time-history output | `1` |
| `nonlinconv` | Nonlinear convergence tolerance (L2 residual / L2 of absolute T) | `1e-9` |
| `maxit` | Maximum nonlinear iterations per step | `100` |
| `sigma` | Stefan-Boltzmann constant | `5.670373e-8` (W/m²·K⁴) |
| `gravity` | Gravitational acceleration used by natural-convection correlations | `9.80665` (m/s²) — see note below |
| `graphviz` | Write a `.gv` file from `write_outputs()` | `False` |
| `plotfnc` | Write a PDF plot per Function (needs the `plots` extra) | `False` |
| `Tunits` | Display-only temperature unit label (`"C"`/`"K"`/`"F"`/`"R"`) | `"C"` |

> **`gravity=` note:** this is the one place the constructor special-cases
> a key — `gravity=1.62` sets the actual field every natural-convection
> correlation reads (`spar.g`). This exists specifically because the
> *original* MATLAB had a bug where its own `gravity` keyword was silently
> discarded (see CHANGES.md #1); the Python port fixes it for both the
> `.inp` parser and this constructor.

### `add_node`

```python
add_node(label, material=None, rhocv=None, volume=None, volume_function=None) -> Node
```

A `Nodes`-block entry — only needed for nodes that have thermal
capacitance (volume) or a non-default material; any node label you
reference from `add_conductor`/`add_boundary_condition`/`add_source` that
you never call `add_node` for is auto-created as a zero-capacitance
("arithmetic") node, exactly like the `.inp` grammar.

| Parameter | Type | Notes |
|---|---|---|
| `label` | `str` | Node label, referenced by conductors/BCs/sources. |
| `material` | `str` | A material name (built-in: `air`, `water`, `steel`, `fir`; or one registered via `add_material`), **or** a Function name for time-varying ρ·c_v. Mutually exclusive with `rhocv`. |
| `rhocv` | `float` | Volumetric heat capacity (ρ·c_v) given directly, bypassing material lookup. Mutually exclusive with `material`. |
| `volume` | `float` | Node volume (m³ in SI). |
| `volume_function` | `str` | A Function name for time-varying volume, instead of a fixed `volume`. |

### `add_conductor`

```python
add_conductor(label, type, node_i, node_j, **params) -> Conductor
```

`type` is any conductor type string from the `.inp` grammar (case-sensitive
match to the names below). `**params` are that type's parameters, using
the exact keyword names in the [conductor type reference](#conductor-type-reference)
table. Both `.inp` files and this method are parsed by the same code
(`parser/conductors.py`), so the numeric validation (ranges, required
fields) is identical either way — an invalid call raises `ValueError` or
`TypeError` with the same diagnostic the `.inp` parser would produce.

For `conduction`/`cylindrical`/`spherical`, give **either** `k=` (a
constant conductivity) **or** `material=` (temperature-dependent, looked
up from the material library at solve time) — never both.

### `add_boundary_condition`

```python
add_boundary_condition(type, nodes, T=None, q=None, A=None) -> BoundaryCondition
```

| `type` | Give | Meaning |
|---|---|---|
| `"fixed_T"` | `T=` | Dirichlet: fixes the temperature of every node in `nodes`. |
| `"heat_flux"` | `q=`, `A=` | Neumann: adds `q*A` to every node in `nodes`'s energy balance. |

`T`/`q`/`A` may each be a plain number, **or** a string naming a Function
(added via `add_function`) for a time-varying value — same
either-a-number-or-a-function-name duality as the `.inp` grammar.

### `add_source`

```python
add_source(type, nodes, qdot=None, Q=None, thermostat_node=None, Ton=None, Toff=None) -> Source
```

| `type` | Give | Meaning |
|---|---|---|
| `"qdot"` | `qdot=` | Volumetric heat generation (W/m³); actual node source = `qdot * node.volume`. Applied once per node in `nodes` (each using *that* node's own volume). |
| `"Qsrc"` | `Q=` | A total heat rate (W), applied in full to *every* node listed in `nodes` (not divided among them). |
| `"tstatQ"` | `Q=`, `thermostat_node=`, `Ton=`, `Toff=` | Thermostatically-gated version of `Qsrc`: turns on when `thermostat_node`'s temperature drops to/below `Ton`, stays on until it reaches/exceeds `Toff`. **This hysteresis is a Python-port fix** — see CHANGES.md #3; the original had no on/off memory at all. |

`qdot`/`Q` (for `"qdot"`/`"Qsrc"`) may be a plain number or a Function
name, same duality as boundary conditions. `tstatQ`'s `Q` does not
currently support a Function name (matches what the constructor exposes
today; the underlying `Source.strQ` field exists if you need it — see
`.raw`).

### `add_initial_condition`

```python
add_initial_condition(T, nodes="all") -> InitialCondition
```

Sets the initial temperature for a transient model. `nodes` is a list of
labels, or `"all"` (default) for every node. Only meaningful for
`type="transient"`; if you never call this, every node starts at `T=0` in
whatever units the model uses (matching the original's default with no
`Begin Initial Conditions` block).

### `add_radiation_enclosure`

```python
add_radiation_enclosure(labels, emissivities, areas, view_factors) -> RadiationEnclosure
```

`labels`/`emissivities`/`areas` are parallel lists (one entry per
surface); `view_factors` is the N×N geometric view-factor matrix
(`view_factors[i][j]` = view factor from surface `i` to surface `j`). Each
row should sum to ~1.0 and reciprocity `A_i·F_ij == A_j·F_ji` should hold
— `pyTNSolver.scriptF.qcf()` checks both, same as the solver does internally
(mismatches print a `WARNING`, same as the original, not an error).

At solve time this expands into one `radiation`-type conductor per surface
pair, auto-labeled `"<label_i>-<label_j>"` with `sF` from the Gebhart
script-F reduction — look for those generated conductors in `Results.Q`
under those labels, not under any label you passed in.

### `add_material`

```python
add_material(material: pyTNSolver.materials_lib.Material) -> None
```

Registers a material so `add_node(material=...)`/`add_conductor(material=...)`
can reference it by name. Build a `Material` directly:

```python
import numpy as np
from pyTNSolver.materials_lib import Material, PropertyData, CONST, TABLE, SOLID

mat = Material(name="mymetal", state=SOLID, ref="made up for this example")
mat.rho = PropertyData(type=CONST, data=np.array([273.15, 8000.0]))  # [T_ref, value]
mat.k = PropertyData(type=TABLE, data=np.array([[273.15, 50.0], [373.15, 55.0]]))  # (T_K, value) rows
m.add_material(mat)
m.add_conductor("c1", "conduction", "hot", "cold", material="mymetal", L=0.05, A=0.01)
```

Property types: `CONST` (`data=[T_ref, value]`, `T_ref` is unused —
constants ignore temperature entirely), `TABLE` (`data` an (N,2) array of
`(T_kelvin, value)` rows, linear interpolation), `SPLINE` (same shape,
monotonic/pchip interpolation), `POLY` (`data` a 1D coefficient array,
highest-degree-first — same convention as `numpy.polyval`/MATLAB's
`polyval`). Every property (`k`, `rho`, `cp`, `cv`, `mu`, `beta`, `Pr`)
follows this same `PropertyData` shape. Temperatures in table/spline data
must already be in Kelvin (or Rankine for `US`) — unlike the `.inp` parser,
this API does **not** add the 273.15 K offset for you, since you're
building the struct directly rather than writing Celsius values in a text
file.

### `add_function`

```python
add_function(function: pyTNSolver.model.Function) -> None
```

Registers a time-varying function so it can be referenced by name from
`add_node`, `add_source`, or `add_boundary_condition`. Build one directly:

```python
import numpy as np
from pyTNSolver.model import Function

m.add_function(Function(name="ramp", indvar=1, type=1,
                         data=np.array([[0.0, 0.0], [10.0, 100.0]])))
m.add_source("qdot", qdot="ramp", nodes=["1"])
```

| `type` | Kind | `data` |
|---|---|---|
| `0` | Constant | a single float |
| `1` | Time table | (N,2) array, linear interpolation |
| `2` | Time spline | (N,2) array, monotonic (pchip) interpolation |
| `3` | Polynomial | **parses but raises `NotImplementedError` on evaluation** (CHANGES.md #4) |
| `4` | Composite | **parses but raises `NotImplementedError` on evaluation** (CHANGES.md #4) |

`indvar` is `1` for every type except constant (`0`), matching the
original's `readfunc.m`. Table/spline data outside the given range
evaluates to `NaN` (no extrapolation), same as `interp1` without
`'extrap'` in the original.

### `register_user_correlation`

```python
register_user_correlation(name: str, func: Callable) -> None
```

For `FCuser`/`NCuser` conductors: registers the Python callable that
`add_conductor(..., "FCuser", ..., function=name, material=..., params=[...], A=...)`
refers to. `func`'s signature must match the original's user-correlation
contract exactly:

```python
def my_correlation(mat, T1, T2, params) -> tuple[float, float, float]:
    """Returns (h, Re_or_Ra, Nu)."""
    ...

m.register_user_correlation("my_correlation", my_correlation)
m.add_conductor("c1", "FCuser", "hot", "cold",
                function="my_correlation", material="air", params=[1.0, 2.0], A=0.01)
```

`mat` is the resolved `materials_lib.Material` for whatever you passed as
`material=`; `T1`/`T2` are the two conductor endpoint temperatures (Kelvin,
matching every other correlation); `params` is the list you passed via
`params=[...]`. If the registered name can't be found at solve time, you
get a `ModelError` naming the missing function (a Python-port-specific
diagnostic — the original resolved this at *parse* time via a MATLAB
`exist`/`str2func` filesystem lookup, which has no Python equivalent; see
the `elements/user_correlation.py` module docstring).

### `solve`

```python
solve(verbose=False) -> Results
```

Builds the model (if not already built — e.g. a freshly-constructed API
model) and runs the nonlinear solver (steady: one pass; transient: an
outer time-step loop with a backward-Euler capacitance term). `verbose=True`
prints the same per-iteration residual table and per-time-step messages as
`tnsolver.m`/`python -m pyTNSolver`. Returns a [`Results`](#pytnsolverresults).

Raises `pyTNSolver.ModelError` for anything the original would raise a fatal
`error()` for: a dangling node/material/function reference, a singular
matrix (usually a missing boundary condition), a transient model missing
both `dt` and `ntimesteps`, etc. Non-convergence within `maxit` iterations
prints a `WARNING` and returns the best available (unconverged) result,
rather than raising — matching the original.

### `write_outputs`

```python
write_outputs(basefilename: str) -> None
```

Writes the same file set as `tnsolver.m` / `python -m pyTNSolver`:
`<basefilename>.out` (the full text report), `_nd.csv`, `_cond.csv`,
`.rst` (restart file), and — for transient models — `_timedata.csv`.
Call after `solve()`.

### `Model.from_inp(path)`

```python
model = pyTNSolver.Model.from_inp("some_model.inp")
```

Classmethod: parses a legacy `.inp` file directly into the builder API
(so you can inspect/modify it further via `.raw`, or just call `.solve()`
on it). Equivalent to `pyTNSolver.load_inp(path)` but wrapped in the `Model`/
`Results` API instead of returning the lower-level dataclass model
directly. Raises `pyTNSolver.ParseError` (with every parse issue found, not
just the first) if the file has errors.

### `.raw`

```python
model.raw  # -> pyTNSolver.model.Model
```

The underlying low-level dataclass model — `.raw.nodes`, `.raw.conductors`,
`.raw.bcs`, `.raw.sources`, `.raw.ics`, `.raw.enclosures`, `.raw.functions`,
`.raw.materials`, `.raw.spar` (`SolutionParameters`) — for anything this
builder doesn't wrap directly (e.g. inspecting a `Conductor`'s computed
`Nu`/`Re`/`Ra` after solving, or reaching into `Source.on` to check
`tstatQ` hysteresis state).

---

## `pyTNSolver.Results`

Returned by `Model.solve()`.

| Attribute | Type | Meaning |
|---|---|---|
| `T` | `dict[str, float]` | Final temperature per node label. |
| `Q` | `dict[str, float]` | Final heat flow per conductor label (`Q_ij`, positive = node i → node j). |
| `U` | `dict[str, float]` | Final effective conductance per conductor label. |
| `time_history` | `list[float]` | Transient models only: the printed time steps (including t=0). Empty for steady models. |
| `T_history` | `list[dict[str, float]]` | Transient models only: one `{label: T}` dict per entry in `time_history`. |

`Results` has no `Q_history`/`U_history` convenience today; use
`model.raw.Q_history`/`model.raw.U_history` (parallel lists, one row per
`time_history` entry, in node/conductor iteration order) if you need those.

---

## Conductor type reference

Every `type` string accepted by `add_conductor`, and its `**params`
keyword names (all required unless noted). This is the same information as
`docs/command_summary.md`'s Conductors table, just as Python kwargs.

| `type` | Keyword parameters | Notes |
|---|---|---|
| `conduction` | `k=` **or** `material=`, `L`, `A` | Plane-wall conduction. |
| `cylindrical` | `k=` **or** `material=`, `ri`, `ro`, `cylL` | Radial conduction through a cylindrical shell. |
| `spherical` | `k=` **or** `material=`, `ri`, `ro` | Radial conduction through a spherical shell. |
| `convection` | `h`, `A` | User-specified film coefficient. |
| `IFCduct` | `material`, `vel`, `D`, `A` | Internal forced convection, duct (Gnielinski). `D` = hydraulic diameter. |
| `EFCcyl` | `material`, `vel`, `D`, `A` | External forced convection, cylinder in cross-flow (Hilpert). |
| `EFCdiamond` | `material`, `vel`, `D`, `A` | External forced convection, rotated-square cylinder. |
| `EFCimpjet` | `material`, `vel`, `D`, `H`, `r` | External forced convection, impinging round jet. `A` is derived (`π·r²`), not given. |
| `EFCplate` | `material`, `vel`, `xbeg`, `xend`, `A` | External forced convection, flat plate (optional unheated starting length `xbeg`). |
| `EFCsphere` | `material`, `vel`, `D` | External forced convection, sphere (Whitaker). `A` is derived (`π·D²`). Node order matters: node_i=surface, node_j=fluid (properties evaluated at each end's own T, not film-averaged). |
| `INCvenc` | `material`, `W`, `H`, `A` | Internal natural convection, vertical rectangular enclosure. `W`=gap, `H`=height. |
| `ENChcyl` | `material`, `D`, `A` | External natural convection, horizontal cylinder. |
| `ENChplateup` | `material`, `L`, `A` | External natural convection, horizontal plate, upper surface. `L` = A/perimeter. |
| `ENChplatedown` | `material`, `L`, `A` | External natural convection, horizontal plate, lower surface. |
| `ENCvplate` | `material`, `L`, `A` | External natural convection, vertical plate. `L` = height. |
| `ENCiplateup` | `material`, `H`, `L`, `theta`, `A` | External natural convection, inclined plate, upper surface. `theta` = degrees from vertical. |
| `ENCiplatedown` | `material`, `H`, `L`, `theta`, `A` | External natural convection, inclined plate, lower surface. |
| `ENCsphere` | `material`, `D` | External natural convection, sphere. `A` is derived (`π·D²`). |
| `FCuser` | `function`, `material`, `params` (list), `A` | User forced-convection correlation — see [`register_user_correlation`](#register_user_correlation). |
| `NCuser` | `function`, `material`, `params` (list), `A` | User natural-convection correlation, same contract as `FCuser`. |
| `radiation` | `sF`, `A` | Direct radiation conductor with a precomputed script-F (Hottel overall interchange factor). |
| `surfrad` | `emissivity`, `A` | Small surface radiating to a much larger environment (`sF = emissivity`). |
| `advection` | `material`, `vel`, `A` | Advection between two nodes; upwind (donor-cell) scheme. `vel > 0` means node_i → node_j is upstream → downstream. |
| `outflow` | `material`, `vel`, `A` | Same as `advection`, plus an extra sink term at node_j (flow leaves the network, doesn't return anywhere). |

Node order convention for every convection/radiation type: **node_i is the
surface, node_j is the fluid/ambient/other-radiating-surface**, matching
the original's documented requirement — some correlations (`EFCsphere`,
and film-temperature averaging generally) depend on this order, not just
on the labels.

---

## `pyTNSolver.load_inp`

```python
model = pyTNSolver.load_inp("some_model.inp")   # -> pyTNSolver.model.Model (RawModel)
from pyTNSolver.solver import solve
solve(model, verbose=False)
```

The other entry point: parses and builds a legacy `.inp` file straight
into the low-level dataclass model (no `Model`/`Results` wrapping), for
callers who want direct access to `Node`/`Conductor`/etc. — e.g. the
golden-file verification tests in `tests/golden/`. Raises
`pyTNSolver.ParseError` if the file has any parse errors (with every issue
found, matching the original's "report everything, then abort" behavior).
Solve it with `pyTNSolver.solver.solve(model)` directly, since this path
doesn't go through `Model.solve()`'s `Results` wrapping.
