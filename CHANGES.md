# Changes from the original TNSolver (Octave/MATLAB v0.9.3)

This is a line-for-line faithful port of TNSolver from Octave/MATLAB to
Python. It intentionally reproduces the original's structure, code logic,
and quirks. The following are the only intentional behavioral deviations:
items 1-4 and 6 are documented bug fixes in the original; item 5 is a
usability improvement (silent failure replaced with a warning/error) that
changes no numeric result when inputs stay within the material tables'
valid range.

1. **`gravity` solution parameter now actually works.** In the original,
   `Begin Solution Parameters ... gravity = <value>` was parsed into
   `spar.gravity`, but every natural-convection correlation only ever read
   the separate, hardcoded-default field `spar.g` (9.80665). The user-set
   value was silently discarded. The Python port wires the parsed value
   through to the correlations.

2. **`IFCduct` (Gnielinski internal forced convection) transition branch is
   now reachable.** The original MATLAB used a chained comparison
   `2300 < Re < 4000`, which Octave/MATLAB evaluates left-to-right as
   `(2300 < Re) < 4000` — a boolean (0 or 1) compared against 4000, which is
   always true. This made the "transition" branch fire for every
   `Re > 2300` and made the intended "fully turbulent" branch unreachable.
   The Python port uses an explicit `2300 < Re < 4000` condition (which
   Python evaluates as a true chained comparison), so laminar, transition,
   and turbulent regimes are all reachable.

3. **`tstatQ` thermostat source now has real ON/OFF hysteresis.** The
   original recomputed `nd(tnd).T < Ton and nd(tnd).T < Toff` from scratch
   on every nonlinear iteration/time step, with no memory of the previous
   on/off state — not a hysteresis controller, just an instantaneous (and
   somewhat nonsensical, since it requires being below *both* set points)
   comparison that can oscillate. The Python port tracks on/off state
   explicitly: the source turns on when `T <= Ton` and stays on until
   `T >= Toff`.

4. **`Polynomial` *and* `Composite` functions are parsed but explicitly not
   evaluated.** The original grammar parses both `Begin Polynomial <name>`
   and `Begin Composite <name> / <function names> / End Composite`, but
   `evalfunc.m`'s `switch func.type` has no `case` for either one (type
   3 = polynomial, type 4 = composite) — both silently fall through to an
   empty `otherwise` and always evaluate to `NaN`. This was caught while
   building the verification suite (`tests/golden/cases/functions/`): a
   `Time Polynomial` function driving a `qdot` source produces `NaN` heat
   generation from the very first time step in the *real* Octave solver,
   which then propagates into the nonlinear solve and diverges the whole
   model to `NaN` — confirmed empirically against Octave, not just read
   from source. Rather than invent semantics for either type with no
   reference behavior to validate against, the Python port parses and
   stores both, but raises `NotImplementedError` if either is ever
   evaluated.

5. **Material property table/spline lookups now report out-of-range
   temperatures instead of failing silently.** The original mixes two
   out-of-range behaviors with no diagnostic either way: `fluidprop`/
   `betaprop` clamp `T` to the data range before interpolating, while
   `kprop`/`rhoCpprop`/`rhocvprop` neither clamp nor warn, so an
   out-of-range `T` silently returns `NaN` and propagates into the
   conduction/capacitance calculation and, from there, into the whole
   nonlinear solve. The Python port keeps the clamp-vs-no-clamp split
   (clamping to a fluid film or surface temperature is a defensible
   modeling choice; inventing ρ or c_v data past the table edge is not),
   but now surfaces both cases: the clamping functions print a
   `WARNING: material '<name>' <property> - T = ... is out of range:
   ..., clamped to the boundary value.` message (matching the style
   already used for out-of-range Re/Ra in the convection correlations),
   and the non-clamping functions raise `ModelError` naming the
   material, property, and both the requested and valid temperature
   range instead of returning `NaN`. See `materials_lib.py`'s
   `evaluate_property`.

6. **Per-source `Qtot` (the total reported in the `*** Sources ***` section
   of the `.out` file) now sums every node of a multi-node source line,
   not just the first.** In the original this comes from `tnsdriver.m`'s
   `for j=1:length(src(i).nd(j))` — a typo for the intended
   `for j=1:length(src(i).nd)` — which, depending on a *stale* loop
   variable left over from an unrelated `for j=...` loop elsewhere in the
   same function (MATLAB/Octave `for` variables are not block-scoped), can
   either silently collapse to a single iteration (`j=1`, the common case)
   or, if that stale value exceeds the number of nodes on a single-node
   source line, **crash Octave outright** with an `index out of bound`
   error whose message confusingly names the `src` array itself rather
   than the `.nd` field actually being indexed. The Python port sums
   `src.Sc`, the per-node source contributions already assembled each
   time step/iteration (see `solver.py`), giving the intended total over
   every node on the source line and never crashing; as a side effect, a
   `tstatQ` source's `Qtot` now correctly reads `0.0` while the
   thermostat is off, rather than the original's unconditional `+= src.Q`
   regardless of on/off state.
   `tests/golden/cases/sources_bcs_advection/model.inp` is deliberately
   written with only single-node sources anyway, since the *golden
   reference* values still have to come from the real, unmodified Octave
   solver, which can hit the crash above when regenerating golden data
   for a multi-node source line.

Every other quirk found during the port is preserved as-is, including:

- `units = SI|US` and `T units = ...` are **label-only** — no numeric unit
  conversion happens anywhere in the solve path, matching the original
  (the original's `setunits.m` conversion factors are computed but never
  used in the numeric path).
- The nonlinear convergence residual is normalized by the L2 norm of
  *absolute* temperature (K or R), not the displayed unit.
- `spar.maxchange` (the per-iteration clamp on ΔT relative to absolute T)
  has no input-file keyword, same as the original — it is solver-internal
  only, defaulting to 1.0.
