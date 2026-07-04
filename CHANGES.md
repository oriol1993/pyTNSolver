# Changes from the original TNSolver (Octave/MATLAB v0.9.3)

This is a line-for-line faithful port of TNSolver from Octave/MATLAB to
Python. It intentionally reproduces the original's structure, code logic,
and quirks. The following are the only intentional behavioral deviations,
each a documented bug fix in the original:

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

4. **`Composite` functions are parsed but explicitly not evaluated.** The
   original grammar parses `Begin Composite <name> / <function names> /
   End Composite`, but `evalfunc.m` has no case for this function type —
   it is silently dead code. Rather than invent semantics with no reference
   behavior to validate against, the Python port parses and stores
   Composite functions but raises `NotImplementedError` if one is ever
   evaluated.

Every other quirk found during the port is preserved as-is, including:

- `units = SI|US` and `T units = ...` are **label-only** — no numeric unit
  conversion happens anywhere in the solve path, matching the original
  (the original's `setunits.m` conversion factors are computed but never
  used in the numeric path).
- The nonlinear convergence residual is normalized by the L2 norm of
  *absolute* temperature (K or R), not the displayed unit.
- Material property table/spline lookups clamp `T` to the data range in
  `fluidprop`/`kprop`/`betaprop`-equivalent code, but the ρ·c_v capacitance
  lookup does not clamp — same inconsistency as the original.
- `spar.maxchange` (the per-iteration clamp on ΔT relative to absolute T)
  has no input-file keyword, same as the original — it is solver-internal
  only, defaulting to 1.0.
