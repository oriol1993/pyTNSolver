---
title: "tnsolver (Python) User Manual"
subtitle: "A faithful Python port of TNSolver, with a Pythonic builder API"
author: "Ported by Claude (Anthropic), from TNSolver by Robert J. Cochran"
date: "Document Version 0.1.0, ported from TNSolver User Manual Document Version 0.9.x"
toc: true
toc-depth: 3
numbersections: true
---

\newpage

# Preface: about this manual and this port

This is the user manual for **tnsolver**, a Python port of **TNSolver**, an
Octave/MATLAB lumped-parameter thermal network solver originally written by
Robert J. Cochran (Applied Computational Heat Transfer). It covers the same
physics, the same input-file grammar, and the same output formats as the
original — plus a new Pythonic builder API that did not exist in the
original tool.

**This port, and this manual, were produced automatically by Claude
(Anthropic), an AI coding assistant, with human oversight but without
independent engineering review beyond the automated test suite.** See the
repository `README.md` for the full disclaimer. Verify results
independently before relying on this for engineering work.

## How this port relates to the original

The port is deliberately faithful: the same node/conductor/source/boundary-
condition model, the same correlations (with the same validity ranges and
warnings), the same nonlinear solver structure, and the same output file
formats. Four specific defects in the original were fixed, and are called
out at the point in this manual where they matter, each marked like this:

> **Port change (CHANGES.md #N):** description of what changed and why.

Every other quirk of the original — including several that might look like
bugs — is preserved exactly, and noted where relevant. The full technical
rationale for every change is in `CHANGES.md` at the repository root; this
manual gives the user-facing summary at each relevant point instead of
repeating the whole rationale inline.

Two things are consistently different from the original throughout this
manual, stated once here rather than at every mention:

1. **Every `.inp` example in this manual also has a Python builder-API
   equivalent shown alongside it.** See `docs/api.md` for the full API
   reference (every method, every conductor type's keyword arguments).
2. **Units are label-only, exactly as in the original.** Setting
   `units = US` (or `units="US"` in the API) does not convert anything —
   it is your responsibility to supply self-consistent values. This was
   true of the original too (its unit-conversion tables were computed but
   never actually used in the solve path); it is called out again in
   Chapter 2 and Appendix A because it surprises people.

\newpage

# Chapter 1: Introduction

tnsolver solves lumped/network representations of heat transfer problems:
a set of temperature **nodes** connected by **conductors**, optionally
driven by **sources** and constrained by **boundary conditions**. You
either describe the network in a text `.inp` file (the original format,
unchanged) or build it directly in Python with the builder API
(`tnsolver.Model`).

## 1.1 Heat transfer math model

The solver's governing equation is the integral (control-volume) form of
energy conservation, not the differential form — a fixed volume $V$
bounded by a fixed surface $A$:

$$
\frac{d}{dt}\iiint_V \rho c_v T\, dV
\;+\; \int_A q_i n_i\, dA
\;+\; \int_A \rho c_p u_i T n_i\, dA
\;=\; \iiint_V \dot q \, dV
$$
$$
\underbrace{\phantom{\frac{d}{dt}\iiint_V \rho c_v T\, dV}}_{\text{capacitance}}
\qquad
\underbrace{\phantom{\int_A q_i n_i\, dA}}_{\text{conduction}}
\qquad
\underbrace{\phantom{\int_A \rho c_p u_i T n_i\, dA}}_{\text{advection}}
\qquad
\underbrace{\phantom{\iiint_V \dot q \, dV}}_{\text{source}}
$$

where $u_i$ is the flow (advection) velocity field, and $c_p = c_v = c$
for a solid. Mass conservation constrains the velocity field:

$$\frac{d}{dt}\iint_V \rho\, dV + \int_A \rho u_i n_i\, dA = 0$$

### 1.1.1 Conduction

With no advection, the steady balance reduces to
$\int_A q_i n_i\, dA = \iiint_V \dot q\, dV$. The constitutive model is
Fourier's law — for an anisotropic conductivity tensor $k_{ij}$:

$$q_i = -k_{ij}\,\frac{\partial T}{\partial x_j}$$

or, for isotropic conductivity $k$ (the only case tnsolver's `conduction`
conductor models):

$$q_i = -k\,\frac{\partial T}{\partial x_i}$$

### 1.1.2 Convection

At a convecting surface $\Gamma_c$:

$$\int_{\Gamma_c} q_i n_i\, dA = \int_{\Gamma_c} h\,(T_s - T_c)\, dA$$

$T_s > T_c$ means the surface is cooling; $T_s < T_c$ means it's heating.
The film coefficient $h(x_i, t, T_s, T_c)$ is not a material property — it
comes from an empirical correlation, generally a function of position,
time, and both temperatures. Chapter 4 covers every correlation the solver
implements.

### 1.1.3 Radiation

For a surface radiating to a much larger far-field environment (view
factor 1.0 to that environment):

$$\int_{\Gamma_r} q_i n_i\, dA = \int_{\Gamma_r} \sigma\varepsilon_s\,(T_s^4 - T_r^4)\, dA$$

$T_s > T_r$ means the surface is cooling by radiation; $\varepsilon_s$ is
surface emissivity; $\sigma$ is the Stefan-Boltzmann constant.
**Temperatures here must be absolute** — the solver always works
internally in Kelvin (SI) or Rankine (US), converting to/from your chosen
display unit only for input/output. Default $\sigma$:

- SI: $5.670373\times10^{-8}\ \mathrm{W/(m^2{\cdot}K^4)}$
- US: $1.714\times10^{-9}\ \mathrm{Btu/(hr{\cdot}ft^2{\cdot}{}^\circ R^4)}$

### 1.1.4 Advection

Advection carries energy along with a moving fluid stream between two
nodes; see §4.4 for the conductor forms (`advection`, `outflow`) and their
equations.

## 1.2 Overview of the input file / model structure

A model, however you build it, is composed of these building blocks —
each is one chapter of this manual:

| Block | Chapter | Python builder method |
|---|---|---|
| Solution Parameters | 2 | `tnsolver.Model(...)` constructor kwargs |
| Nodes | 3 | `Model.add_node` |
| Conductors | 4 | `Model.add_conductor` |
| Boundary Conditions | 5 | `Model.add_boundary_condition` |
| Sources | 6 | `Model.add_source` |
| Initial Conditions | 7 | `Model.add_initial_condition` |
| Functions | 8 | `Model.add_function` |
| Radiation Enclosure | 9 | `Model.add_radiation_enclosure` |
| Material | 10 | `Model.add_material` |

A node referenced by a conductor/BC/source but never declared in the
Nodes block is auto-created as a **zero-capacitance node** (no thermal
mass) — the usual way to represent a fixed environment or a purely
algebraic junction. This applies identically whether you're writing
`.inp` text or calling the builder API.

## 1.3 Document status

This manual documents tnsolver as ported through the work described in
`CHANGES.md`. Like the original manual (which was itself always a working
draft), treat this as a living document: it should track the port, not
freeze it. If you find a discrepancy between this manual and the actual
code, the code (and the test suite in `tests/`) is authoritative — please
file it as a documentation bug.

\newpage

# Chapter 2: Solution Parameters

The `Solution Parameters` block (or the `Model(...)` constructor in the
API) configures global settings for a run.

```
Begin Solution Parameters
  title                        = (S ...)
  type                         = {<steady>|transient}
  units                        = {<SI>|US}
  T units                      = {<C>|K|F|R}
  nonlinear convergence        = {<1.0E-9>|(R)}
  maximum nonlinear iterations = {<100>|(I)}
  begin time                   = {<0.0>|(R)}
  end time                     = (R)
  time step                    = (R)
  number of time steps         = (I)
  print interval               = {<1>|(I)}
  Stefan-Boltzmann             = {<5.6704E-8 W/m^2-K^4>|1.714e-9 Btu/hr-ft^2-R^4}
  gravity                      = {<9.80665 m/s^2>|32.174 ft/s^2}
  graphviz output              = {<no>|yes}
  plot functions               = {<no>|yes}
End Solution Parameters
```

```python
m = tnsolver.Model(type="steady", units="SI", title="...",
                   nonlinconv=1e-9, maxit=100, sigma=5.670373e-8, gravity=9.80665)
```

## 2.1 `title`

A free-text descriptive title, used only in the `.out` report header.
Default: none.

## 2.2 `type`

`{<steady>|transient}`. A steady model has no thermal-capacitance term at
all — every node is solved as an instantaneous algebraic energy balance. A
transient model requires `end time` plus either `time step` or `number of
time steps` (§2.7–2.10), and every node capacitance (from its declared
volume and material/ρc_v — Chapter 3) is included in a backward-Euler time
integration.

## 2.3 `units`

`{<SI>|US}`, default `SI`.

> **Note (unchanged from the original):** this setting is **label-only**.
> No numeric conversion is applied anywhere in the solve path — the
> original computed SI↔US conversion factors internally but never actually
> used them in the solver, and this port preserves that behavior exactly
> rather than silently starting to convert your numbers for you (a
> behavior change that could easily go unnoticed and produce
> confidently-wrong results). If you set `units = US`, every number you
> supply — lengths, areas, velocities, everything — must already be
> self-consistent in US customary units. See Appendix A for the unit
> tables.

## 2.4 `T units`

`{<C>|K|F|R}`, default `C`. This is a **display label only** — it appears
in report headers but does not change how temperatures are interpreted
internally (internally, everything is absolute: Kelvin for SI, Rankine for
US, via the fixed offset `Toff = 273.15` for SI). Setting `T units = F`
while `units = SI` does not convert your Celsius inputs to Fahrenheit; it
just mislabels the output. This is unchanged from the original.

## 2.5 `nonlinear convergence`

`{<1.0E-9>|(R)}`. The nonlinear (Newton) solve iterates until the
residual, normalized by the L2 norm of the *absolute* temperature vector,
drops below this value:

$$\frac{\lVert R \rVert_2}{\sqrt{\sum_{k=1}^n T_k^2}} < \text{nonlinear convergence}$$

Because $T_k$ is absolute (hundreds of Kelvin, not the small Celsius
numbers you typed), this tolerance is effectively looser than the raw
number suggests for models with many nodes or high absolute temperatures
— a quirk of the original, preserved here.

## 2.6 `maximum nonlinear iterations`

`{<100>|(I)}`. Caps the Newton iteration count per solve (steady) or per
time step (transient). If exceeded, the solver **prints a warning and
returns the best available (unconverged) result** — it does not raise an
error. Check your results' residual/convergence if you see this warning.

## 2.7–2.10 Transient timing: `begin time`, `end time`, `time step`, `number of time steps`

- `begin time` (default `0.0`) and `end time` bound the simulation.
- Give **either** `time step` (the step size $\Delta t$; step count
  derived as $n = (t_{end}-t_{begin})/\Delta t$) **or** `number of time
  steps` (step size derived as $\Delta t = (t_{end}-t_{begin})/n$) — not
  both. Omitting both when `type = transient` is a fatal error.
- The last time step is snapped exactly to `end time`; earlier steps
  accumulate via repeated `time = time + dt`, so very non-round `dt`
  values can accumulate a small amount of floating-point drift before the
  final snap — unchanged from the original.

## 2.11 `print interval`

`{<1>|(I)}`. For transient runs, results are recorded to the
`_timedata.csv` output (and to `Results.time_history`/`T_history` in the
API) only every Nth time step; step 0 (the initial state) is always
recorded, and the final step is always recorded even if it doesn't land
on the interval.

## 2.12 `Stefan-Boltzmann`

Overrides $\sigma$ for radiation calculations. Defaults given above in
§1.1.3.

## 2.13 `gravity`

Overrides $g$, the gravitational acceleration used by every
natural-convection correlation (Rayleigh number calculations, §4.2.8 and
§4.2.9–4.2.15). Default `9.80665` m/s² (SI) / `32.174` ft/s² (US).

> **Port change (CHANGES.md #1):** in the original, this setting was
> silently discarded — it was parsed into an internal field
> (`spar.gravity`) that no correlation ever actually read; every
> natural-convection calculation always used the hardcoded default
> regardless of what you set here. **In this port, `gravity = ...` (and
> the API's `gravity=` constructor kwarg) actually work.** If you're
> modeling a non-Earth environment (e.g. `gravity = 1.62` for the Moon)
> and compare against an old Octave-generated result, expect the natural
> convection numbers to now differ — that's this fix taking effect, not a
> discrepancy to debug.

## 2.14 `graphviz output`

`{<no>|yes}`. If `yes`, writes a Graphviz `.dot` file (`<basefile>.gv`)
visualizing the solved network — see §12.6.

> **Port note:** the original hand-rolled a ~300-line perceptually-uniform
> (CIELAB) diverging colormap for this visualization. This port uses a
> simpler direct RGB interpolation between the same two endpoint colors —
> visually very similar, much less code, for a purely cosmetic feature.

## `plot functions`

`{<no>|yes}`. If `yes` and the model has any `Begin Functions` entries,
writes one PDF plot per function (needs the `tnsolver[plots]` optional
dependency, since it uses matplotlib). See §8.

\newpage

# Chapter 3: Nodes

The `Nodes` block gives a node thermal capacitance (volume and either a
material or a direct volumetric heat capacity, $\rho c_v$). **Surface
nodes, by convention, have zero volume** — no capacitance, purely an
algebraic energy balance.

```
Begin Nodes
! label   material    volume
   (S)      (S)        (R)

! label   density*specific heat    volume
   (S)            (R)               (R)
End Nodes
```

```python
m.add_node("1", material="steel", volume=0.001)     # named material
m.add_node("2", rhocv=1.2e6, volume=0.002)           # direct ρ·c_v
```

Any node label referenced by a conductor, boundary condition, or source
but never declared here is auto-created with `mat="N/A"` and `vol=0.0` —
a zero-capacitance node. This is the normal way to represent a fixed
ambient/environment node (paired with a `fixed_T` boundary condition) or a
purely algebraic junction between conductors, in both a steady and a
transient model.

The governing capacitance term is the first (time-derivative) term of the
energy balance in §1.1 — $\rho c_v V\,\partial T/\partial t$ — evaluated
per node from whichever of material or direct $\rho c_v$ you gave it.

\newpage

# Chapter 4: Conductors

Conductors carry one of four transport mechanisms — conduction,
convection, radiation, or advection — between exactly two nodes (`nd_i`,
`nd_j`). The full command-block grammar:

```
Begin Conductors
! label      type          nd_i  nd_j  parameters
  (S)      conduction      (S)   (S)   (R)(R)(R)              ! k, L, A
  (S)      conduction      (S)   (S)   (S)(R)(R)              ! material, L, A
  (S)      cylindrical     (S)   (S)   (R)(R)(R)(R)            ! k, ri, ro, L
  (S)      cylindrical     (S)   (S)   (S)(R)(R)(R)            ! material, ri, ro, L
  (S)      spherical       (S)   (S)   (R)(R)(R)               ! k, ri, ro
  (S)      spherical       (S)   (S)   (S)(R)(R)               ! material, ri, ro

  (S)      convection      (S)   (S)   (R)(R)                  ! h, A
  (S)      IFCduct         (S)   (S)   (S)(R)(R)(R)            ! material, velocity, Dh, A
  (S)      EFCcyl          (S)   (S)   (S)(R)(R)(R)            ! material, velocity, D, A
  (S)      EFCdiamond      (S)   (S)   (S)(R)(R)(R)            ! material, velocity, D, A
  (S)      EFCimpjet       (S)   (S)   (S)(R)(R)(R)(R)         ! material, velocity, D, H, r
  (S)      EFCplate        (S)   (S)   (S)(R)(R)(R)(R)         ! material, velocity, Xbegin, Xend, A
  (S)      EFCsphere       (S)   (S)   (S)(R)(R)               ! material, velocity, D
  (S)      INCvenc         (S)   (S)   (S)(R)(R)(R)            ! material, W, H, A
  (S)      ENChcyl         (S)   (S)   (S)(R)(R)               ! material, D, A
  (S)      ENChplatedown   (S)   (S)   (S)(R)(R)               ! material, L=A/P, A
  (S)      ENChplateup     (S)   (S)   (S)(R)(R)               ! material, L=A/P, A
  (S)      ENCiplatedown   (S)   (S)   (S)(R)(R)(R)(R)         ! material, H, L=A/P, angle, A
  (S)      ENCiplateup     (S)   (S)   (S)(R)(R)(R)(R)         ! material, H, L=A/P, angle, A
  (S)      ENCsphere       (S)   (S)   (S)(R)                  ! material, D
  (S)      ENCvplate       (S)   (S)   (S)(R)(R)               ! material, L, A
  (S)      FCuser          (S)   (S)   (S)(S)(R...)(R)         ! function, material, parameters, A
  (S)      NCuser          (S)   (S)   (S)(S)(R...)(R)         ! function, material, parameters, A

  (S)      surfrad         (S)   (S)   (R)(R)                  ! emissivity, A
  (S)      radiation       (S)   (S)   (R)(R)                  ! script-F, A

  (S)      advection       (S)   (S)   (S)(R)(R)               ! material, velocity, A
  (S)      outflow         (S)   (S)   (S)(R)(R)               ! material, velocity, A
End Conductors
```

```python
m.add_conductor(label, type, node_i, node_j, **params)
```

`**params` uses exactly the same names as the `! ...` comments above. See
`docs/api.md`'s conductor-type table for the complete, exact list per
type. Every convection/radiation conductor type follows one **node-order
convention that matters physically, not just cosmetically**: *node_i is
always the surface, node_j is always the fluid/ambient/other-radiating
surface* — several correlations look up fluid properties or evaluate
$T^4$ terms asymmetrically between the two ends, so swapping the order
changes the numeric result, not just which label prints where.

## 4.1 Conduction

Three geometries, all isotropic Fourier conduction (§1.1.1).

### 4.1.1 `conduction`

Params: `k` **or** `material`, `L`, `A`.

$$Q_{ij} = \frac{kA}{L}(T_i - T_j)$$

`k` may be a plain number, or a material name (in which case $k$ is
re-evaluated every nonlinear iteration at the average of the two node
temperatures — see Chapter 10).

```python
m.add_conductor("wall", "conduction", "in", "out", k=45.0, L=0.05, A=0.01)
m.add_conductor("wall2", "conduction", "in", "out", material="steel", L=0.05, A=0.01)
```

### 4.1.2 `cylindrical`

Params: `k` **or** `material`, `r_i`, `r_o`, `cylL` (cylinder length).

$$Q_{io} = \frac{2\pi\,\text{cylL}\cdot k}{\ln(r_o/r_i)}(T_i - T_o)$$

Internally this is implemented as an equivalent plane-wall conduction with
$A = 2\pi\,\text{cylL}\cdot r_m$ (log-mean radius $r_m=(r_o-r_i)/\ln(r_o/r_i)$)
and $L = r_o - r_i$ — same formula, same code path as `conduction`.

### 4.1.3 `spherical`

Params: `k` **or** `material`, `r_i`, `r_o`.

$$Q_{io} = \frac{4\pi\,r_o r_i\,k}{r_o - r_i}(T_i - T_o)$$

Same trick: equivalent $A = 4\pi r_i r_o$, $L = r_o - r_i$.

## 4.2 Convection

Every convection conductor shares one linear form once $h$ is known —

$$Q_{ij} = hA(T_i - T_j)$$

— and differs only in how $h$ is computed. §4.2.1 is the base case where
you supply $h$ directly; every other type computes it from an empirical
correlation using a material (fluid) and geometry/velocity parameters.

**Table 4.1 — correlations by geometry and approximate validity range**

| Category | Type | Approx. validity |
|---|---|---|
| Internal forced convection | `IFCduct` | $0 \lesssim Re \lesssim 5{\times}10^6$; $0.5 \lesssim Pr \lesssim 2000$ |
| External forced convection, cylinder | `EFCcyl` | $0.4 \lesssim Re \lesssim 4{\times}10^5$ |
| External forced convection, diamond | `EFCdiamond` | $6{,}000 \lesssim Re \lesssim 6{\times}10^4$ |
| External forced convection, impinging jet | `EFCimpjet` | $2{,}000 \lesssim Re \lesssim 4{\times}10^5$; $H/D \in [2,12]$; $A_r \in [0.004,0.04]$ |
| External forced convection, flat plate | `EFCplate` | transition at $Re_{cr}=5{\times}10^5$ |
| External forced convection, sphere | `EFCsphere` | $3.5 \lesssim Re \lesssim 7.6{\times}10^4$ |
| Internal natural convection, enclosure | `INCvenc` | aspect-ratio-dependent, see §4.2.8 |
| External natural convection, horiz. cylinder | `ENChcyl` | $Ra \lesssim 10^{12}$ |
| External natural convection, horiz. plate | `ENChplateup`/`ENChplatedown` | $Ra \in [10^4, 10^{11}]$, branch-dependent |
| External natural convection, inclined plate | `ENCiplateup`/`ENCiplatedown` | see §4.2.12–4.2.13 |
| External natural convection, sphere | `ENCsphere` | $Ra \lesssim 10^{11}$ |
| External natural convection, vertical plate | `ENCvplate` | $Ra \lesssim 10^9$ transition |

Out-of-range warnings print to the console (and, unlike the original,
consistently — see Chapter 12) but never abort the solve; some
correlations (e.g. `EFCcyl`) clamp to the nearest tabulated coefficient
bin, others just warn and proceed with the formula as given.

### 4.2.1 `convection`

Params: `h`, `A`. $Q_{ij}=hA(T_i-T_j)$ directly, no correlation.

### 4.2.2 `IFCduct` — internal forced convection, duct/pipe

Params: `material`, `vel`, `D` (hydraulic diameter, $D_h = 4A_c/P$), `A`.

Gnielinski approach:

$$
Nu_D = \begin{cases}
3.66 & Re \le 2300 \quad(\text{laminar}) \\[4pt]
(1-\gamma)(3.66) + \gamma\,Nu_{turb} & 2300 < Re < 4000 \quad(\text{transition}) \\[4pt]
Nu_{turb} & Re \ge 4000 \quad(\text{turbulent})
\end{cases}
$$

$$Nu_{turb} = \frac{(f/8)(Re-1000)Pr}{1+12.7\sqrt{f/8}\,(Pr^{2/3}-1)}, \qquad f = (1.8\log_{10}Re - 1.5)^{-2}, \qquad \gamma = \frac{Re-2300}{1700}$$

$Re = \rho V D/\mu$ at film temperature $T_f=(T_i+T_j)/2$; $h = Nu_D\,k/D$.

> **Port change (CHANGES.md #2):** the original wrote the transition
> condition as the chained comparison `2300 < Re < 4000`. Octave/MATLAB
> evaluates that left-to-right as `(2300 < Re) < 4000` — a boolean (0 or
> 1) compared against 4000, which is *always true* — so the "fully
> turbulent" branch above was **unreachable** in the original for any
> $Re>2300$; every flow past the laminar cutoff used the transition-blend
> formula, even deep into the turbulent regime. This port's `if 2300 <
> Re < 4000:` is a genuine chained comparison in Python, so the turbulent
> branch is now reachable. If you compare against an old Octave run at
> high Reynolds number, expect a (usually small) numeric difference —
> that's this fix.

### 4.2.3 `EFCcyl` — external forced convection, cylinder in cross-flow

Params: `material`, `vel`, `D`, `A`.

$$Nu_D = C\,Re_D^{\,m}\,Pr^{1/3}, \qquad h = Nu_D\,k/D$$

**Table 4.2 — Hilpert-style coefficients**

| $Re_D$ range | $C$ | $m$ |
|---|---|---|
| 0.4–4 | 0.989 | 0.330 |
| 4–40 | 0.911 | 0.385 |
| 40–4,000 | 0.683 | 0.466 |
| 4,000–40,000 | 0.193 | 0.618 |
| 40,000–400,000 | 0.027 | 0.805 |

Outside 0.4–400,000, the nearest endpoint's coefficients are used and a
warning is printed. Properties at film temperature.

### 4.2.4 `EFCdiamond` — external forced convection, diamond/rotated square

Params: `material`, `vel`, `D`, `A`. Same $Nu_D=C\,Re_D^m Pr^{1/3}$ form,
single coefficient set $C=0.304$, $m=0.59$, valid $6{,}000 \le Re_D \le
60{,}000$ (warns outside, no clamping).

### 4.2.5 `EFCimpjet` — external forced convection, impinging round jet

Params: `material`, `vel`, `D` (jet diameter), `H` (nozzle-to-surface
height), `r` (radius of the averaging area; $A=\pi r^2$).

$$G = \frac{2\sqrt{A_r}\,(1-2.2\sqrt{A_r})}{1+0.2(H/D-6)\sqrt{A_r}}, \qquad A_r = \frac{D^2}{4r^2}$$
$$Nu_D = G\cdot 2\sqrt{Re}\sqrt{1+0.005\,Re^{0.55}}, \qquad h = Nu_D\,k/D$$

Valid $2000 \le Re \le 4{\times}10^5$, $0.004 \le A_r \le 0.04$, $2 \le
H/D \le 12$ (Martin 1977).

### 4.2.6 `EFCplate` — external forced convection, flat plate

Params: `material`, `vel`, `xbeg` (distance from leading edge; 0 if the
plate starts at the leading edge), `xend`, `A`. Transition at
$Re_{cr}=5{\times}10^5$; three regimes depending on whether $x_{beg}=0$ or
$x_{beg}>0$, and whether $x_{end}$ falls before/after $Re_{cr}$:

$$
Nu = \begin{cases}
0.664\,Re_x^{1/2}Pr^{1/3} & \text{all-laminar} \\[4pt]
\bigl(0.664(Re_{cr}^{1/2}-Re_{x_{beg}}^{1/2}) + 0.037(Re_x^{4/5}-Re_{cr}^{4/5})\bigr)Pr^{1/3} & \text{mixed} \\[4pt]
0.037\,Re_x^{4/5}Pr^{1/3} \;(\text{or}\; (0.037\,Re_x^{4/5}-871.3)Pr^{1/3}\text{ if } x_{beg}=0) & \text{all-turbulent}
\end{cases}
$$

$h = k\,Nu/(x_{end}-x_{beg})$. If `vel = 0`, $h=Re=Nu=0$.

### 4.2.7 `EFCsphere` — external forced convection, sphere

Params: `material`, `vel`, `D`. Whitaker (1972):

$$Nu_D = 2 + \bigl(0.4\,Re_D^{1/2}+0.06\,Re_D^{2/3}\bigr)Pr^{0.4}\left(\frac{\mu_\infty}{\mu_s}\right)^{1/4}$$

**All properties (including $Re_D$) are evaluated at the fluid node's own
temperature ($T_j$/node_j) — not a film average** — except viscosity
$\mu_s$, which is evaluated at the surface node's own temperature
($T_i$/node_i). This is the one correlation where node order changes
*which temperature is used for what*, not just which end is "surface."
Valid $3.5 \le Re_D \le 7.6{\times}10^4$. $h=Nu_D\,k/D$.

### 4.2.8 `INCvenc` — internal natural convection, vertical rectangular enclosure

Params: `material`, `W` (gap width — the characteristic length), `H`
(height), `A`. Three regimes by aspect ratio $AR=H/W$ (Catton /
MacGregor-Emery):

$$
Nu_W = \begin{cases}
0.18\left(\dfrac{Ra_W\,Pr}{0.2+Pr}\right)^{0.29} & 1\le AR\le 2 \\[8pt]
0.22\left(\dfrac{Ra_W\,Pr}{0.2+Pr}\right)^{0.28} AR^{-0.25} & 2< AR\le 10 \\[8pt]
0.42\,Ra_W^{0.25}\,Pr^{0.012}\,AR^{-0.3} & AR>10
\end{cases}
$$

$Ra_W = g\rho^2 c_p\beta W^3|T_1-T_2|/(k\mu)$, properties (including
$\beta$) at $T_f=(T_1+T_2)/2$; $h=Nu_W\,k/W$.

### 4.2.9 `ENChcyl` — external natural convection, horizontal cylinder

Params: `material`, `D`, `A`. Churchill-Chu:

$$Nu_D = \left(0.60 + \frac{0.387\,Ra_D^{1/6}}{\bigl[1+(0.559/Pr)^{9/16}\bigr]^{8/27}}\right)^{2}$$

$Ra_D=g\rho^2 c_p\beta D^3|T_s-T_\infty|/(k\mu)$ ($\beta$ at $T_\infty$,
other properties at film temperature); valid $Ra_D\le10^{12}$; $h=Nu_D
k/D$.

### 4.2.10–4.2.11 `ENChplateup` / `ENChplatedown` — horizontal plate, up/down facing

Params: `material`, `L` (characteristic length $=A/P$), `A`. Lloyd-Moran,
with the hot/cold branch depending on plate orientation:

- **Upper surface** (`ENChplateup`): hot-facing-up ($T_s\ge T_\infty$)
  uses $Nu_L=0.54\,Ra_L^{1/4}$ for $Ra_L<10^7$ or $Nu_L=0.15\,Ra_L^{1/3}$
  above; cold-facing-up uses $Nu_L=0.52\,Ra_L^{1/5}$.
- **Lower surface** (`ENChplatedown`): mirror image — cold-facing-down
  gets the $0.54$/$0.15$ branch, hot-facing-down gets $0.52\,Ra_L^{1/5}$.

$Ra_L=g\rho^2c_p\beta L^3|T_s-T_\infty|/(k\mu)$; $h=Nu_L k/L$.

### 4.2.12–4.2.13 `ENCiplatedown` / `ENCiplateup` — inclined plate, down/up facing

Params: `material`, `H` (vertical-component characteristic length), `L`
(horizontal-component characteristic length, $=A/P$), `theta` (degrees
from vertical, $0$–$90$), `A`. Uses the Raithby-Hollands approach: the
**stable** orientation (buoyancy pins the boundary layer to the plate)
uses the vertical-plate Churchill-Chu form alone with gravity resolved by
$\cos\theta$:

$$Nu_H = 0.68+\frac{0.670\,Ra_H^{1/4}}{[1+(0.492/Pr)^{9/16}]^{4/9}}\ (Ra_H<10^9), \quad
\left(0.825+\frac{0.387\,Ra_H^{1/6}}{[1+(0.492/Pr)^{9/16}]^{8/27}}\right)^{2}\ (Ra_H\ge10^9)$$

The **unstable** orientation (buoyancy drives cross-flow) computes both
this vertical-plate result and a horizontal-plate (Lloyd-Moran) result
using $g\cos(90-\theta)$ and characteristic length $L$, and **takes
whichever gives the larger $h$**:

- `ENCiplateup`: stable = cold-facing-up ($T_s<T_\infty$); unstable =
  hot-facing-up.
- `ENCiplatedown`: stable = hot-facing-down ($T_s>T_\infty$); unstable =
  cold-facing-down.

### 4.2.14 `ENCsphere` — external natural convection, sphere

Params: `material`, `D`. Churchill:

$$Nu_D = 2+\frac{0.589\,Ra_D^{1/4}}{\bigl[1+(0.469/Pr)^{9/16}\bigr]^{4/9}}, \qquad Ra_D\lesssim10^{11}$$

### 4.2.15 `ENCvplate` — external natural convection, vertical plate

Params: `material`, `L` (plate height), `A`. Churchill-Chu, same two-branch
form as the stable inclined-plate case (§4.2.12–13) with $\theta=0$:

$$Nu_L = 0.68+\frac{0.670\,Ra_L^{1/4}}{[1+(0.492/Pr)^{9/16}]^{4/9}}\ (Ra_L<10^9), \quad
\left(0.825+\frac{0.387\,Ra_L^{1/6}}{[1+(0.492/Pr)^{9/16}]^{8/27}}\right)^{2}\ (Ra_L\ge10^9)$$

### 4.2.16–4.2.17 `FCuser` / `NCuser` — user-supplied correlations

Params: `function` (a name you register), `material`, `params` (a list of
numbers forwarded to your function), `A`.

In the original, `function` named a MATLAB `.m` file resolved via
`str2func`/`exist` on the filesystem at parse time. Python has no
equivalent implicit lookup, so instead:

```python
def my_fc(mat, T1, T2, params) -> tuple[float, float, float]:
    """Return (h, Re_or_Ra, Nu)."""
    ...

m.register_user_correlation("my_fc", my_fc)
m.add_conductor("c1", "FCuser", "hot", "cold",
                function="my_fc", material="air", params=[1.0, 2.0], A=0.01)
```

`mat` is the resolved `Material`; `T1`/`T2` are the two conductor endpoint
absolute temperatures; `params` is your list, verbatim. This is a
deliberate, minor deviation in **when** an unregistered function is
caught (build time, with a clear `ModelError`, instead of a MATLAB
path-lookup failure at parse time) — not in any numeric result.

## 4.3 Radiation

### 4.3.1 `surfrad` — surface to a much larger environment

Params: `emissivity`, `A`.

$$Q_{ij} = \sigma\varepsilon_i A_i (T_i^4-T_j^4)$$

Only physically valid when $A_i \ll A_j$ (the "environment" side must be
effectively infinite compared to the radiating surface) — not enforced by
the solver, just a modeling assumption you're responsible for.

### 4.3.2 `radiation` — direct script-F conductor

Params: `sF` (script-F, Hottel's overall interchange factor), `A`.

$$Q_{ij} = \mathcal{F}_{ij}A_i(\sigma T_i^4 - \sigma T_j^4)$$

satisfying symmetry $\mathcal{F}_{ij}A_i=\mathcal{F}_{ji}A_j$ and row-sum
$\sum_j\mathcal{F}_{ij}=\varepsilon_i$. Because $T^4$ is nonlinear, the
solver linearizes it about the current Newton iterate $T^*$ every
iteration (a standard Taylor-expansion Jacobian, not a fixed-point
approximation) — see the solver notes in Chapter 11 for how this fits into
the overall Newton loop.

Two closed forms, useful for hand-checking a `Begin Radiation Enclosure`
result (Chapter 9):

- **Infinite parallel plates:**
  $\mathcal{F}_{1\text{-}2}=\varepsilon_1\varepsilon_2/(\varepsilon_1+\varepsilon_2-\varepsilon_1\varepsilon_2)$
- **A gray surface fully enclosed by another** (concentric spheres or
  infinite concentric cylinders):
  $\mathcal{F}_{1\text{-}2}=\bigl[1/\varepsilon_1+(A_1/A_2)(1/\varepsilon_2-1)\bigr]^{-1}$

## 4.4 Advection

### 4.4.1 `advection`

Params: `material`, `vel`, `A`. Upwind (donor-cell) scheme — the full
enthalpy flux leaves whichever node is upstream (by the sign of `vel`)
and enters the downstream node, with no artificial diffusion:

$$Q_{ij} = \dot m\,c_p\,(T_i-T_j), \qquad \dot m = \rho\,\text{vel}\,A$$

`vel > 0` means node_i is upstream, node_j downstream.

### 4.4.2 `outflow`

Same equation and parameters as `advection`. The difference is topological,
not physical: `outflow` models flow *leaving the network* at node_j (an
implicit sink with no return path), by adding an extra $+\dot m$ term at
node_j's diagonal in the element matrix — use it at the boundary where a
flow stream exits your model, and `advection` for links between two
interior flow nodes.

\newpage

# Chapter 5: Boundary Conditions

```
Begin Boundary Conditions
! type        parameter    node(s)
  fixed_T     (R)          (S ...)   ! T
  heat_flux   (R) (R)      (S ...)   ! q, A
End Boundary Conditions
```

```python
m.add_boundary_condition("fixed_T", T=100.0, nodes=["hot"])
m.add_boundary_condition("heat_flux", q=500.0, A=0.02, nodes=["surf"])
```

## 5.1 `fixed_T`

A Dirichlet condition: fixes the temperature of every listed node. This
removes that node's row from the solved system entirely (its equation is
replaced with $\Delta T=0$ every Newton iteration) — it is not merely a
strong initial guess, it is an exact constraint for the whole solve.

## 5.2 `heat_flux`

A Neumann condition: adds $q\cdot A$ to every listed node's energy
balance, alongside whatever conductors/sources also touch that node.

Both `T` (for `fixed_T`) and `q`/`A` (for `heat_flux`) may be a plain
number or a Function name (Chapter 8) for a time-varying boundary
condition.

\newpage

# Chapter 6: Sources

```
Begin Sources
! type    parameter(s)              node(s)
  qdot    (R)                       (S ...)   ! q̇, uses node volume: Q=q̇V
  Qsrc    (R)                       (S ...)   ! Q
  tstatQ  (R) (S) (R) (R)           (S ...)   ! Q, thermostat node, Ton, Toff
End Sources
```

```python
m.add_source("qdot", qdot=50000.0, nodes=["1"])
m.add_source("Qsrc", Q=75.0, nodes=["2"])
m.add_source("tstatQ", Q=1000.0, thermostat_node="air", Ton=18.0, Toff=22.0, nodes=["heater"])
```

## 6.1 `qdot`

A volumetric heat generation rate ($\mathrm{W/m^3}$). Applied **per
node**, using *that node's own volume*: $Q = \dot q \cdot V_{\text{node}}$
— so listing several nodes with different volumes on one line gives each
a different absolute source, all from the same $\dot q$.

## 6.2 `Qsrc`

A total heat rate ($\mathrm{W}$), applied **in full to every listed
node** — not divided among them. Two nodes on one `Qsrc` line each get the
whole `Q`, not `Q/2` each.

## 6.3 `tstatQ`

A thermostatically-gated version of `Qsrc`: `Q` is applied (in full, to
every listed node, same rule as `Qsrc`) only while the named
`thermostat_node`'s temperature is within the controlled band.

> **Port change (CHANGES.md #3):** the original re-evaluated a stateless
> condition — `T < Ton AND T < Toff` — from scratch every time it checked
> (once per time step for a transient model, or once total for a steady
> model, using whatever temperature the thermostat node held at that
> point). Since a sensible thermostat setup has `Ton < Toff` (turn on when
> cold, off once warm), this condition mathematically collapses to just
> `T < Ton` — `Toff` was never actually used to decide when to turn back
> *off*, and there was no memory of whether the heater was already on. A
> heater could not exhibit real hysteresis at all.
>
> **This port tracks real on/off state:** the source turns on when
> `T <= Ton` and, once on, stays on until `T >= Toff` — a proper
> thermostat, not an instantaneous recheck. `model.raw.sources[i].on`
> exposes the current state if you want to inspect it. If you're
> reproducing an old Octave transient run with a thermostat source,
> expect the heater's on/off timing (and therefore the whole temperature
> trajectory) to differ — that's this fix, working as intended.
>
> Note also that (both before and after this fix) the thermostat state is
> only re-evaluated **once per time step**, using the temperature from the
> *end of the previous* step — not re-checked every nonlinear iteration
> within a step. For a **steady** model this means the thermostat state is
> decided once, from the initial condition, and never changes for the
> rest of that (single-pass) solve; a thermostat only really makes sense
> in a transient model.

\newpage

# Chapter 7: Initial Conditions

```
Begin Initial Conditions
! Initial T   node(s)
    (R)         all       ! apply to all nodes in the model
    (R)         (S ...)
  read restart = (S)      ! read T from a restart file
End Initial Conditions
```

```python
m.add_initial_condition(20.0)                       # all nodes
m.add_initial_condition(96.0, nodes=["1"])          # specific nodes
```

Only meaningful for a transient model (a steady solve has no "initial"
state to iterate from in the usual sense). If you never give an initial
condition, every node starts at $T=0$ in whatever display units the model
uses. A specific-node line overrides the `all` default for just that node.
Supplying a realistic initial guess measurably improves the nonlinear
solve's early-iteration behavior, especially with radiation.

## 7.1 Read restart

`read restart = <filename>` loads initial temperatures from a previous
run's restart file (Chapter 12.5) instead of literal values — the same
plain-text format either implementation writes, so a restart file from
the original Octave TNSolver is readable by this port and vice versa.

```python
from tnsolver.io.restart import read_restart
ic = read_restart("previous_run.rst")
```

\newpage

# Chapter 8: Functions

Any BC/source/node parameter that accepts a number can instead reference a
named, time-varying **Function**.

```
Begin Functions
  Begin Constant (S)          ! function name
    (R)
  End Constant (S)

  Begin Time Table (S)
  ! time  value
    (R)   (R)
    ...
  End Time Table (S)

  Begin Time Spline (S)
  ! time  value
    (R)   (R)
    ...
  End Time Spline (S)

  Begin Polynomial (S)
    (R ...)             ! coefficients, highest degree first
    range = (R) (R)
  End Polynomial (S)

  Begin Composite (S)
    (S ...)             ! list of function names
  End Composite (S)
End Functions
```

```python
import numpy as np
from tnsolver.model import Function

m.add_function(Function(name="ramp", indvar=1, type=1,
                         data=np.array([[0.0, 0.0], [10.0, 100.0]])))
m.add_source("qdot", qdot="ramp", nodes=["1"])
```

## 8.1 Constant

A fixed value, independent of time. Mostly useful as a placeholder or for
programmatically swapping a "function-driven" parameter for a plain
number without restructuring the model.

## 8.2 Time Table

Piecewise-linear interpolation between `(time, value)` points.

## 8.3 Time Spline

Monotonic (PCHIP) cubic interpolation between the same kind of points —
smoother than the table form, without the overshoot a plain cubic spline
can introduce.

Both Time Table and Time Spline evaluate to `NaN` outside the given time
range (no extrapolation) — same as the original's use of Octave's
`interp1` without `'extrap'`.

## 8.4 Polynomial and Composite

> **Port change (CHANGES.md #4):** the grammar for `Begin Polynomial` and
> `Begin Composite` parses correctly (in both the original and this port),
> but **the original never actually evaluates either one** —
> `evalfunc.m`'s dispatch has no case for polynomial (type 3) or composite
> (type 4) functions, so both silently evaluate to `NaN` in the original
> whenever they're used to drive a source or boundary condition. This
> wasn't previously documented anywhere; it was found empirically while
> building this port's verification suite, when a `Time Polynomial`-driven
> `qdot` source produced `NaN` heat generation from the first time step
> and diverged the whole model — confirmed against the real Octave
> solver, not just read from source.
>
> Rather than invent semantics for either type with no reference behavior
> to validate against, **this port parses both but raises
> `NotImplementedError` if either is ever evaluated** (i.e. ever actually
> used by a source, BC, or node). You can still declare them in a model —
> they just can't be referenced by anything that gets evaluated.

\newpage

# Chapter 9: Radiation Enclosure

```
Begin Radiation Enclosure
! label   emiss   area   view factor matrix entries
   (S)     (R)    (R)    (R ...)
End Radiation Enclosure
```

```python
m.add_radiation_enclosure(
    labels=["s1", "s2"], emissivities=[0.3, 0.7], areas=[0.05, 0.05],
    view_factors=[[0.0, 1.0], [1.0, 0.0]],
)
```

Defines an $N$-surface gray-diffuse enclosure by its geometric view-factor
matrix $F$ (row $i$: view factors from surface $i$ to every surface,
including itself — a zero self-view-factor entry must still be present to
keep the matrix square) and per-surface emissivity/area. Each row should
sum to $\approx 1$ (reciprocity $A_iF_{ij}=A_jF_{ji}$ should also hold);
mismatches print a `WARNING` but do not stop the solve, exactly as in the
original.

At build time, this expands into one `radiation`-type conductor per
surface pair (auto-labeled `"<label_i>-<label_j>"`), with `sF` computed
via the Gebhart absorption-factor reduction:

$$([I]-[F][\rho])[B] = [F][\varepsilon], \qquad [\mathcal{F}] = [\varepsilon][B]$$

($[\rho]=[I]-[\varepsilon]$ is the diagonal reflectivity matrix for opaque
surfaces.) This is exactly the closed-form relationship behind the two
special cases given in §4.3.2 (infinite parallel plates; a surface fully
enclosed by another).

### Worked example: three-surface groove

A V-groove of included angle $\alpha$, surfaces of width $w$, closed by an
"opening" surface treated as a black ($\varepsilon=1$) environment:

$$F_{1\text{-}2} = F_{2\text{-}1} = 1-\sin(\alpha/2)$$

For $\alpha=30°$, $w=1.2$:

```
Begin Radiation Enclosure
! label  emiss  area  view factors
   1     0.3    1.2   0.0      0.7412   0.2588
   2     0.8    1.2   0.7412   0.0      0.2588
   env   1.0    2.0   0.15528  0.15528  0.68944
End Radiation Enclosure
```

produces generated conductors `1-2` (script-F 0.19271), `1-env`
(0.0965774), `2-env` (0.340662) — verify this against `tnsolver.scriptF.script_f`
directly, or against `tests/unit/test_materials_and_functions.py`'s
closed-form checks (infinite parallel plates and concentric spheres),
both cross-checked in this port's test suite.

\newpage

# Chapter 10: Material Properties

Any conductor/node parameter that names a `material` looks it up from the
**built-in library** (four materials) or from a **user-defined `Material`
block**, which overrides a library entry of the same name.

**Table 10.1 — which properties each analysis needs**

| Property | Steady | Transient | Forced convection | Natural convection | Advection |
|---|:-:|:-:|:-:|:-:|:-:|
| conductivity, $k$ | X | X | X | X | |
| density, $\rho$ | | X | X | X | X |
| specific heat, $c_v$ | | X | | | |
| $c_p$ | | | | X | X |
| viscosity, $\mu$ | | | X | X | |
| thermal expansion, $\beta$ | | | | X | |
| Prandtl number, $Pr=c_p\mu/k$ | | | X | X | |

## 10.1 Material library

**Table 10.2 — built-in materials**

| Material | Notes |
|---|---|
| `air` | Gas, at atmospheric pressure (101.325 kPa) |
| `water` | Liquid, at atmospheric pressure |
| `steel` | Solid, AISI 1010 |
| `fir` | Solid, perpendicular to the grain |

All four are ported directly from the original's data tables (same
source: Lienhard & Lienhard, *A Heat Transfer Textbook*, 4th ed.) — same
numbers, same interpolation type per property (spline for `air`/`water`,
mostly constant for `steel`/`fir`). See `materials_lib.matlib()` for the
exact data if you need it.

## 10.2 `Material` block

```
Begin Material (S)                       ! material name
  State = (S)                            ! {gas|liquid|solid}, required

  Density = {(R)|ideal gas}              ! ideal gas: rho = P/RT
  Density {Table|Spline}
    (R) (R)  ...
  End Density {Table|Spline}
  Density Polynomial
    (R ...)                              ! coefficients, highest degree first
    range = (R) (R)
  End Density Polynomial

  Conductivity = (R)
  Conductivity {Table|Spline} / Polynomial   ! same three forms as Density

  {Specific Heat|c_v} = (R)              ! constant-volume specific heat
  {Specific Heat|c_v} {Table|Spline} / Polynomial

  c_p = (R)                              ! constant-pressure specific heat
  c_p {Table|Spline} / Polynomial

  Viscosity = (R)                        ! dynamic viscosity, mu
  Viscosity {Table|Spline} / Polynomial

  Beta = {(R)|ideal gas}                 ! thermal expansion; ideal gas: beta = 1/T
  Beta {Table|Spline} / Polynomial

  Pr = (R)                               ! Prandtl number
  Pr {Table|Spline} / Polynomial

  gas constant = (R)                     ! for ideal gas: R = R_hat / M
  reference = (S ...)                    ! free-text citation
End Material (S)
```

```python
import numpy as np
from tnsolver.materials_lib import Material, PropertyData, CONST, TABLE, SOLID

mat = Material(name="mymetal", state=SOLID, ref="made up for this example")
mat.rho = PropertyData(type=CONST, data=np.array([273.15, 8000.0]))     # [T_ref, value]
mat.k = PropertyData(type=TABLE, data=np.array([[273.15, 50.0], [373.15, 55.0]]))  # (T_K, value)
m.add_material(mat)
```

Every property (`k`, `rho`, `cp`, `cv`, `mu`, `beta`, `Pr`) follows the
same four representations:

- **Constant** (`= (R)`) — one value, no temperature dependence at all.
- **Table** — piecewise-linear interpolation vs. temperature.
- **Spline** — monotonic (PCHIP) interpolation vs. temperature.
- **Polynomial** — `polyval`-convention coefficients (highest degree
  first), with an optional `range` (not enforced — a polynomial
  extrapolates freely outside its stated range, same as the original).

**A clamping inconsistency, preserved from the original:** table/spline
lookups for `k`/`rho`/`cp`/`mu`/`beta`/`Pr` used by the convection
correlations (`fluidprop`, `betaprop` in the code) *clamp* the query
temperature to the data's range before interpolating. But the
`rho`/`c_v` lookup used for a node's **capacitance** (`rhocvprop`) does
**not** clamp — an out-of-range node temperature during a transient solve
will silently propagate `NaN` there rather than clamping like the
convection-correlation path does. If you see unexplained `NaN`s in a
transient run, check whether your capacitance material's ρ/c_v table
actually spans your model's temperature range.

`State` (`solid`/`liquid`/`gas`) is required for every material, though
only liquids and gases actually need viscosity/β/Pr (solids skip those
per Table 10.1). `Density = ideal gas` and `Beta = ideal gas` are
**documented in the original's own command reference but were never
functional there either** — `Density = ideal gas` silently leaves density
undefined (a no-op in the original's parser, reproduced as-is here, so it
still does nothing rather than computing $\rho=P/RT$), and `Beta = ideal
gas` actually fails to parse as a number and is rejected as invalid input.
Neither is "fixed" in this port (they weren't among the 4 documented
changes, and — like Composite/Polynomial functions — there's no reference
behavior to validate a real implementation against); don't rely on either
keyword actually doing anything.

\newpage

# Chapter 11: Solver, and a Condensed Command Reference

## 11.1 How the solver works

Every conductor type implements three operations (`elpre`, `elmat`,
`elpost` in the code) regardless of whether it's "really" linear:

1. **`elpre`** — refresh any temperature/velocity-dependent properties
   ($k$, $h$, $Re$/$Ra$/$Nu$) using the current Newton iterate's
   temperatures.
2. **`elmat`** — assemble a local $2\times2$ linearized
   conductance/Jacobian matrix and residual contribution. For a linear
   conductor (conduction, convection, advection) this is exact; for
   radiation it's a first-order Taylor linearization of the $T^4$ term
   about the current iterate (§4.3.2).
3. **`elpost`** — after convergence, compute the reportable $Q$ and $U$.

Because every type looks the same to the solver, **one generalized Newton
loop handles every model**, linear or not:

- **Steady**: one pass — assemble, solve for $\Delta T$, update, repeat
  until the residual (§2.5) converges or `maximum nonlinear iterations`
  is hit.
- **Transient**: an outer time-step loop; each step adds a backward-Euler
  capacitance term ($\rho c_v V/\Delta t$ on the diagonal, forced by
  $(T_{\text{old}}-T)$) to the same assembly, then runs the identical
  Newton loop to convergence before advancing.

Each Newton update is clamped: if $|\Delta T|$ exceeds `maxchange`
(internal-only, not a Solution Parameters keyword, default 1.0 = 100% of
the node's own absolute temperature) it's scaled back rather than applied
directly — a basic damped-Newton safeguard, especially relevant with
radiation's $T^4$ nonlinearity.

A singular assembly matrix (usually: a floating sub-network with no
boundary condition to anchor it) raises a clear `ModelError`
("Singular matrix, thermal model is most likely missing a boundary
condition"), same diagnostic as the original.

## 11.2 Condensed command reference

For the complete `.inp` grammar in one place, see `Docs/TNSolver_commands.pdf`
(unchanged from the original — every keyword, default, and conductor
parameter list in this port matches it exactly, aside from the behavior
changes flagged throughout this manual and in `CHANGES.md`). For the
Python builder API in the same condensed form, see **`docs/api.md`**,
which mirrors that command reference's conductor-type table as Python
keyword arguments.

\newpage

# Chapter 12: Output Files

Every run (via `python -m tnsolver <basefile>` or `Model.write_outputs`)
produces the same file set as the original:

## 12.1 `<basefile>.out` — text report

A human-readable report: solution parameters, a node table (label,
material, volume, temperature), a conductor table (label, type, node_i,
node_j, $Q_{ij}$), sources/BCs/ICs tables, radiation-enclosure tables (if
any), per-correlation-type $Re$/$Ra$/$Nu$/$h$ tables grouped by conductor
type, a **control-volume energy balance per node** (every connected
conductor, its $Q$, and whether that $Q$ flows "in" or "out" of the node),
and a listing of any material-library properties actually used by the
model.

## 12.2 `<basefile>_nd.csv` — per-node CSV

Columns: `label, material, volume (m^3), temperature (C)`. A material of
`N/A` means the node's capacitance was given directly (or it's a
zero-capacitance auto-created node) rather than via a named material.

## 12.3 `<basefile>_cond.csv` — per-conductor CSV

Columns: `label, type, nd_i, nd_j, T_i (C), T_j (C), Q (W), U (W/m^2-K), A (m^2)`.
$U$ is whatever "overall conductance" is meaningful for that type: $k/L$
for conduction, $h$ for convection variants, the linearized radiative film
coefficient $h_r=\sigma\mathcal{F}(T_i+T_j)(T_i^2+T_j^2)$ for radiation.

## 12.4 `<basefile>_timedata.csv` — transient history

Wide format: one row per printed time step (§2.11), columns `time`, then
one `T_<label>` per node, one `Q_<label>` per conductor, one `U_<label>`
per conductor. In the API, the same data is available without a file via
`Results.time_history`/`Results.T_history` (and `model.raw.Q_history`/
`U_history` for the conductor series).

## 12.5 `<basefile>.rst` — restart file

Plain text, unchanged format:

```
time = <t>
  <node label>  <T value>
  ...
```

Read back via `read restart = <file>` (§7.1) or
`tnsolver.io.restart.read_restart(path)`.

## 12.6 `<basefile>.gv` — Graphviz visualization

Only written if `graphviz output = yes`. Nodes are colored by temperature,
edges by $Q$ and labeled with the conductor's label and $Q$ value;
Dirichlet (`fixed_T`) nodes are drawn as triangles. Render with Graphviz's
`dot`:

```
dot -Tpdf model.gv -o model.pdf
```

See §2.14 for the one intentional simplification (a simpler diverging
colormap than the original's hand-rolled perceptual one).

\newpage

# Chapter 13: Examples

## 13.1 Simple plane wall

Steady 1D conduction through a wall with a fixed inner-surface
temperature, then convection to ambient air at the outer surface — three
nodes: `in`, `out`, `Tinf`.

```
Begin Solution Parameters
  title = Simple Wall Model
  type = steady
End Solution Parameters

Begin Conductors
! label  type        nd_i  nd_j  parameters
  wall   conduction  in    out   2.3  0.1524  1.0   ! k, L, A
  fluid  convection  out   Tinf  12.0 1.0            ! h, A
End Conductors

Begin Boundary Conditions
! type      parameter  node(s)
  fixed_T   21.0       in     ! Inner wall temperature
  fixed_T   5.0        Tinf   ! Fluid temperature
End Boundary Conditions
```

The same model with the builder API:

```python
import tnsolver

m = tnsolver.Model(type="steady", units="SI", title="Simple Wall Model")
m.add_conductor("wall", "conduction", "in", "out", k=2.3, L=0.1524, A=1.0)
m.add_conductor("fluid", "convection", "out", "Tinf", h=12.0, A=1.0)
m.add_boundary_condition("fixed_T", T=21.0, nodes=["in"])
m.add_boundary_condition("fixed_T", T=5.0, nodes=["Tinf"])
results = m.solve()
print(results.T, results.Q)
```

At steady state, $Q$ is the same through both conductors (series network,
energy conservation): $Q = (T_{in}-T_{Tinf}) / (L/(kA) + 1/(hA))$.

> **Note:** the original manual's own version of this example was
> internally inconsistent — its prose described a 0.1524 m wall but its
> literal input-file listing used `L=1.2`. This version is
> self-consistent (uses 0.1524 m in both the description and the file).

## 13.2 Composite wall

A wall built from five regions: a full-height layer **E**, then two
parallel layers **F** (upper) and **G** (lower) side by side, then a
full-height layer **H** — i.e. **E** in series with the parallel
combination of **F**/**G**, in series with **H**.

> **Note:** the original manual never actually finished this section — it
> shipped with only a geometry figure and a single sentence, no input
> file or numbers. This port's repository already contains two complete,
> working versions of exactly this model (`Examples/compwall/cwall1a.inp`
> and `cwall2a.inp`, both used as this port's own verification fixtures —
> see `tests/golden/` and `tests/unit/test_parse_examples.py`), so this
> section completes what the original left unfinished.

**Approach 1 — one conductor per region, explicit parallel paths:**

```
Begin Conductors
! label  type        nd_i  nd_j  parameters
  100    conduction  Tin   1     1.0    1.0  2.0   ! k_E  L_E  A_E
  101    conduction  1     2     0.001  3.0  1.0   ! k_F  L_F  A_F
  102    conduction  1     2     2.0    3.0  1.0   ! k_G  L_G  A_G
  103    conduction  2     Tout  1.0    1.0  2.0   ! k_H  L_H  A_H
End Conductors

Begin Boundary Conditions
  fixed_T  100.0  Tin
  fixed_T    0.0  Tout
End Boundary Conditions
```

Region **F** and **G** are two separate `conduction` conductors that both
connect node `1` to node `2` — the network topology itself expresses the
parallel path, and the solver's ordinary series/parallel energy balance
does the rest. This is `Examples/compwall/cwall1a.inp` (Approach 1;
"series-parallel" in the original file's title), verified in this port
against Octave to match to displayed precision.

**Approach 2 — series conductors through separate parallel legs, no
shared middle node:**

```
Begin Conductors
  100  conduction  Tin  1     1.0  1.0  1.0   ! k_A  L_A  A_B
  101  conduction  1    2     0.001 3.0 1.0   ! k_B  L_B  A_B
  102  conduction  2    Tout  1.0  1.0  1.0   ! k_D  L_D  A_B
  103  conduction  Tin  3     1.0  1.0  1.0   ! k_A  L_A  A_C
  104  conduction  3    4     2.0  3.0  1.0   ! k_C  L_C  A_C
  105  conduction  4    Tout  1.0  1.0  1.0   ! k_D  L_D  A_C
End Conductors
```

Here the two parallel legs (through nodes `1`→`2` and `3`→`4`) never share
a node at all — each is fully independent series path from `Tin` to
`Tout`, and the model's total heat flow is the sum of the two legs' $Q$
at the shared boundary temperatures. This is
`Examples/compwall/cwall2a.inp` (Approach 2), also in this port's
Octave-verified test suite.

\newpage

# Appendix A: Units

Same physical quantities and conversion factors as the original — see
§2.3 for the reminder that `units=` is label-only in both the original and
this port.

## A.1 International System of Units (SI)

| Quantity | Derived SI unit |
|---|---|
| Mass | kg |
| Length | m |
| Area | m² |
| Volume | m³ |
| Time | s |
| Force | N = kg·m/s² |
| Energy | J = N·m |
| Power / rate of heat transfer, $Q$ | W = J/s |
| Heat flux, $q$ | W/m² |
| Volumetric heat generation, $\dot q$ | W/m³ |
| Temperature | K ($°C = K - 273.15$) |
| Density, $\rho$ | kg/m³ |
| Thermal conductivity, $k$ | W/(m·K) |
| Specific heat, $c$ | J/(kg·K) |
| Dynamic viscosity, $\mu$ | Pa·s = N·s/m² |
| Thermal expansion, $\beta$ | 1/K |
| Convection coefficient, $h$ | W/(m²·K) |

## A.2 English (US customary) system of units

| Quantity | Derived US unit |
|---|---|
| Mass | lbm |
| Length | ft |
| Force | lbf ($=32.174\ \mathrm{lbm{\cdot}ft/s^2}$) |
| Energy | Btu |
| Rate of heat transfer, $Q$ | Btu/hr |
| Heat flux, $q$ | Btu/(hr·ft²) |
| Temperature | °R ($°F = °R - 459.67$) |
| Density, $\rho$ | lbm/ft³ |
| Thermal conductivity, $k$ | Btu/(hr·ft·°R) |
| Specific heat, $c$ | Btu/(lbm·°R) |
| Convection coefficient, $h$ | Btu/(hr·ft²·°R) |

## A.3 Conversion (SI → US, multiply by...)

| Quantity | SI | Factor | US |
|---|---|---:|---|
| time | s | 0.000277778 | hr |
| length | m | 3.2808399 | ft |
| area | m² | 10.76391 | ft² |
| volume | m³ | 35.314667 | ft³ |
| temperature (interval) | K | 1.8 | °R |
| density | kg/m³ | 0.062427961 | lbm/ft³ |
| thermal conductivity | W/(m·K) | 0.57778932 | Btu/(hr·ft·°R) |
| specific heat | J/(kg·K) | 0.0002388459 | Btu/(lbm·°R) |
| viscosity | Pa·s | 2419.0883 | lbm/(ft·hr) |
| thermal expansion | 1/K | 0.555556 | 1/°R |
| convection coefficient | W/(m²·K) | 0.17611018 | Btu/(hr·ft²·°R) |
| heat flux | W/m² | 0.31699833 | Btu/(hr·ft²) |
| rate of heat transfer | W | 3.4121416 | Btu/hr |

Practical reference points: 0°F = -17.8°C, 32°F = 0°C, 70°F = 21.1°C,
212°F = 100°C; 1 mph = 0.44704 m/s; 1 psi = 6894.8 Pa; 1 atm =
101,325 Pa.

\newpage

# Further reading

The correlations in Chapter 4 are the same textbook/journal correlations
the original cited — Hilpert (cylinder cross-flow), Sparrow-Abraham-Tong
(diamond cross-flow), Martin (impinging jet), Whitaker (sphere forced
convection), Gnielinski (duct flow), Churchill-Chu (horizontal cylinder,
vertical plate, sphere), Lloyd-Moran (horizontal plate), Raithby-Hollands
(inclined plate), Catton and MacGregor-Emery (enclosures), and Hottel /
Gebhart (radiation script-F). See the original TNSolver source code
comments (`TNSolver_v0p9p3/*.m`) for the exact citation on each
correlation function, or a standard heat transfer textbook (e.g. Bergman,
Lavine, Incropera & DeWitt, *Fundamentals of Heat and Mass Transfer*) for
the underlying derivations.

For the complete list of intentional behavioral differences from the
original, see **`CHANGES.md`**. For the complete Python API reference, see
**`docs/api.md`**.
