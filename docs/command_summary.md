---
title: "pyTNSolver Command Summary"
subtitle: "Quick reference -- .inp grammar and Python builder API, side by side"
date: "Ported from TNSolver Command Summary, Version 0.9.3"
---

Character symbols: `{}` list of valid parameters; `<>` default in that
list; `|` separator between choices; `(I)`/`(I ...)` integer / integer
list; `(R)`/`(R ...)` real / real list; `(S)`/`(S ...)` string / string
list. Full narrative explanation of every item here: `docs/user_manual.md`.
Full Python API reference: `docs/api.md`. Every behavior change from the
original is marked **[changed]** below and detailed in `CHANGES.md`.

## Solution Parameters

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
  Stefan-Boltzmann = {<5.6704E-8 W/m^2-K^4>|1.714e-9 Btu/hr-ft^2-R^4}
  gravity = {<9.80665 m/s^2>|32.174 ft/s^2}   ! [changed] now actually used
  graphviz output              = {<no>|yes}
  plot functions                = {<no>|yes}
End Solution Parameters
```

```python
pyTNSolver.Model(type="steady", units="SI", title="...", nonlinconv=1e-9,
               maxit=100, sigma=5.670373e-8, gravity=9.80665,
               begtime=0.0, endtime=..., dt=..., ntimesteps=...,
               printint=1, graphviz=False, plotfnc=False)
```

`units=`/`T units=` are label-only in both the original and this port —
no numeric conversion happens.

## Nodes

```
Begin Nodes
! label material volume            ! label rho*cv volume
  (S)    (S)      (R)                (S)    (R)     (R)
End Nodes
```
```python
m.add_node(label, material=..., volume=...)   # or rhocv=... instead of material
```

## Conductors

`Q_ij = (coef)(T_i - T_j)`, sign convention: positive = node i -> node j.
Node order matters for every convection/radiation type: **node_i = surface,
node_j = fluid/ambient/other surface.** Every `.inp` line is
`<label> <type> <nd_i> <nd_j> <parameters...>`; every API call is
`m.add_conductor(label, type, node_i, node_j, **params)` -- only `type`
and `parameters`/`**params` vary, shown below.

| type | `.inp` parameters (in order) | Python `**params` |
|---|---|---|
| `conduction` | `k, L, A` | `k=, L=, A=` |
| `conduction` | `material, L, A` | `material=, L=, A=` |
| `cylindrical` | `(k or material), ri, ro, cylL` | `k=` or `material=`, plus `ri=, ro=, cylL=` |
| `spherical` | `(k or material), ri, ro` | `k=` or `material=`, plus `ri=, ro=` |
| `convection` | `h, A` | `h=, A=` |
| `IFCduct` | `material, vel, D, A` | `material=, vel=, D=, A=` |
| `EFCcyl` | `material, vel, D, A` | same names |
| `EFCdiamond` | `material, vel, D, A` | same names |
| `EFCimpjet` | `material, vel, D, H, r` | same names |
| `EFCplate` | `material, vel, xbeg, xend, A` | same names |
| `EFCsphere` | `material, vel, D` | same names |
| `INCvenc` | `material, W, H, A` | same names |
| `ENChcyl` | `material, D, A` | same names |
| `ENChplateup` / `ENChplatedown` | `material, L, A` | same names |
| `ENCiplateup` / `ENCiplatedown` | `material, H, L, theta, A` | same names |
| `ENCsphere` | `material, D` | same names |
| `ENCvplate` | `material, L, A` | same names |
| `FCuser` / `NCuser` | `function, material, params..., A` | `function=, material=, params=[...], A=` |
| `surfrad` | `emissivity, A` | `emissivity=, A=` |
| `radiation` | `sF, A` | `sF=, A=` |
| `advection` / `outflow` | `material, vel, A` | `material=, vel=, A=` |

**[changed]** `IFCduct`'s Gnielinski transition branch (2300<Re<4000) is
now actually reachable — see `docs/user_manual.md` §4.2.2 / CHANGES.md #2.

`FCuser`/`NCuser`: register the Python callable first —
`m.register_user_correlation(name, func)` where
`func(mat, T1, T2, params) -> (h, Re_or_Ra, Nu)`.

## Boundary Conditions

```
Begin Boundary Conditions
! type      parameter(s)  node(s)
  fixed_T   (R)           (S ...)   ! T
  heat_flux (R) (R)       (S ...)   ! q, A
End Boundary Conditions
```
```python
m.add_boundary_condition("fixed_T", T=..., nodes=[...])
m.add_boundary_condition("heat_flux", q=..., A=..., nodes=[...])
```
`T`/`q`/`A` may each be a number or a Function name.

## Sources

```
Begin Sources
! type    parameter(s)          node(s)
  qdot     (R)                   (S ...)   ! q_dot, uses node volume: Q=q_dot*V
  Qsrc     (R)                   (S ...)   ! Q, applied in full per node
  tstatQ   (R) (S) (R) (R)       (S ...)   ! Q, thermostat node, Ton, Toff
End Sources
```
```python
m.add_source("qdot", qdot=..., nodes=[...])
m.add_source("Qsrc", Q=..., nodes=[...])
m.add_source("tstatQ", Q=..., thermostat_node=..., Ton=..., Toff=..., nodes=[...])
```
**[changed]** `tstatQ` now has real ON/OFF hysteresis (on at `T<=Ton`,
off at `T>=Toff`, remembers state) instead of the original's stateless,
effectively-`Toff`-ignoring recheck — CHANGES.md #3.

## Initial Conditions

```
Begin Initial Conditions
    (R)    all          ! all nodes
    (R)    (S ...)      ! specific nodes
  read restart = (S)    ! restart file name
End Initial Conditions
```
```python
m.add_initial_condition(T, nodes="all")          # or nodes=[...]
from pyTNSolver.io.restart import read_restart      # for "read restart"
```

## Radiation Enclosure

```
Begin Radiation Enclosure
! label  emiss  area  view factors
   (S)    (R)    (R)   (R ...)
End Radiation Enclosure
```
```python
m.add_radiation_enclosure(labels=[...], emissivities=[...], areas=[...],
                          view_factors=[[...], ...])
```
Generates one `radiation` conductor per surface pair, labeled
`"<i>-<j>"`, `sF` from the Gebhart reduction of the view-factor matrix.

## Functions

```
Begin Functions
  Begin Constant (S)         (R)                       End Constant (S)
  Begin Time Table (S)       ! time value  (R)(R) ...   End Time Table (S)
  Begin Time Spline (S)      ! time value  (R)(R) ...   End Time Spline (S)
  Begin Polynomial (S)       (R ...)  range=(R)(R)      End Polynomial (S)
  Begin Composite (S)        (S ...)                    End Composite (S)
End Functions
```
```python
from pyTNSolver.model import Function
m.add_function(Function(name=..., indvar=1, type=1, data=np.array([[t, v], ...])))
```
type: `0`=constant, `1`=time table (linear), `2`=time spline (pchip),
`3`=polynomial, `4`=composite. **[changed]** types `3` and `4` parse but
raise `NotImplementedError` on evaluation — in the original both silently
evaluated to `NaN` (dead code, undocumented previously) — CHANGES.md #4.

## Material

```
Begin Material (S)
  State = {gas|liquid|solid}
  Density = {(R)|ideal gas}                 Density {Table|Spline}      Density Polynomial
  Conductivity = (R)                        Conductivity {Table|Spline} Conductivity Polynomial
  {Specific Heat|c_v} = (R)                 ... {Table|Spline}          ... Polynomial
  c_p = (R)                                 c_p {Table|Spline}          c_p Polynomial
  Viscosity = (R)                           Viscosity {Table|Spline}    Viscosity Polynomial
  Beta = {(R)|ideal gas}                    Beta {Table|Spline}         Beta Polynomial
  Pr = (R)                                  Pr {Table|Spline}           Pr Polynomial
  gas constant = (R)
  reference = (S ...)
End Material (S)
```
```python
from pyTNSolver.materials_lib import Material, PropertyData, CONST, TABLE, SPLINE, POLY, SOLID
mat = Material(name=..., state=SOLID, ref="...")
mat.k = PropertyData(type=TABLE, data=np.array([[T_kelvin, value], ...]))
m.add_material(mat)
```
Built-in library: `air`, `water`, `steel`, `fir`. `Density = ideal gas`
and `Beta = ideal gas` were never functional in the original either (not
one of the 4 fixes — no reference behavior to implement against); don't
rely on them.

## Units

| | SI | US |
|---|---|---|
| $t$ | s | hr |
| $L,D$ | m | ft |
| $A$ | m² | ft² |
| $V$ | m³ | ft³ |
| $\rho$ | kg/m³ | lbm/ft³ |
| $c_v,c_p$ | J/(kg·K) | Btu/(lbm·°R) |
| $k$ | W/(m·K) | Btu/(hr·ft·°R) |
| $\mu$ | kg/(m·s) | lbm/(ft·hr) |
| $h$ | W/(m²·K) | Btu/(hr·ft²·°R) |
| $T$ | $°C=K-273.15$ | $°F=°R-459.67$ |
| $Q$ | W | Btu/hr |
| $q$ | W/m² | Btu/(hr·ft²) |
| $\dot q$ | W/m³ | Btu/(hr·ft³) |
| $u,v,w$ | m/s | ft/hr |

**Label-only** — see Chapter 2 of `docs/user_manual.md`.

## Dimensionless numbers

$$Pr=\frac{c_p\mu}{k}=\frac{\nu}{\alpha} \qquad Nu_L=\frac{hL}{k} \qquad Re_L=\frac{\rho u L}{\mu}=\frac{uL}{\nu} \qquad D_h=\frac{4A_c}{P}$$
$$Gr_L=\frac{g\rho^2\beta L^3\Delta T}{\mu^2}=\frac{g\beta L^3\Delta T}{\nu^2} \qquad Ra_L=Gr_L Pr=\frac{g\beta L^3\Delta T}{\nu\alpha} \qquad Bi=\frac{hL_c}{k}<0.1,\ L_c=\frac{V}{A} \qquad Fo=\frac{\alpha t}{L_c^2}$$

## Conversion factors

$1\,\mathrm{s}=0.0002777778\,\mathrm{hr}$; $1\,\mathrm{m}=3.28084\,\mathrm{ft}$;
$1\,\mathrm{kg}=2.204623\,\mathrm{lbm}$; $1\,\mathrm{K}=1.8\,{}^\circ\mathrm{R}$;
$C=\tfrac{5}{9}({}^\circ F-32)$; $1\,\mathrm{J}=0.00094781712\,\mathrm{BTU}$;
$1\,\mathrm{W}=3.412142\,\mathrm{BTU/hr}$.

Full SI-to-US quantity conversion table: `docs/user_manual.md` Appendix A.

## Practical values

| Temperature F | Temperature C | Velocity mph | Velocity m/s | Pressure psi | Pressure Pa |
|---:|---:|---:|---:|---:|---:|
| 0.0 | -17.8 | 1.0 | 0.44704 | 1.0 | 6,894.8 |
| 32.0 | 0.0 | 5.0 | 2.2352 | 5.0 | 34,473.8 |
| 70.0 | 21.1 | 10.0 | 4.4704 | 14.696 | 101,325.0 |
| 100.0 | 37.8 | 20.0 | 8.9408 | 50.0 | 344,737.9 |
| 212.0 | 100.0 | 50.0 | 22.352 | 100.0 | 689,475.7 |
| | | 100.0 | 44.704 | | |

## Material property library

| material | Notes |
|---|---|
| `air` | At atmospheric pressure, 101.325 kPa |
| `water` | At atmospheric pressure |
| `steel` | AISI 1010 |
| `fir` | Perpendicular to the grain |

## Parameters replaceable by Functions

| Block | Parameters |
|---|---|
| Nodes | $\rho C$ and $V$ |
| Boundary Conditions | `fixed_T`: $T_b$ &nbsp;&nbsp; `heat_flux`: $q$ and $A$ |
| Sources | `qdot`: $\dot q$ &nbsp;&nbsp; `Qsrc`: $Q$ |
