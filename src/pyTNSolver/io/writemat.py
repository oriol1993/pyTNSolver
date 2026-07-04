"""Material library property listing. Port of writemat.m."""

from __future__ import annotations

from ..materials_lib import CONST, GAS, LIQUID, POLY, Material, SOLID, USER

_STATE_NAME = {SOLID: "solid", LIQUID: "liquid", GAS: "gas"}
_TYPE_NAME = {CONST: "constant", 2: "table", 3: "monotonic spline", POLY: "polynomial", USER: "user"}


def _write_property(fh, title: str, prop, units: tuple[str, str]) -> None:
    if prop.type is None:
        return
    fh.write("\n")
    fh.write(f"{title}\n")
    fh.write(f"  Type  = {_TYPE_NAME[prop.type]}\n")
    if prop.type in (POLY, USER):
        return
    fh.write(f"  {units[0]:>6s}      {units[1]:>6s}\n")
    data = prop.data
    rows = data if data.ndim == 2 else [(data[0], data[1])]
    for row in rows:
        fh.write(f"  {row[0]:7.1f}  {row[1]:10g}\n")


def write_material(fh, mat: Material) -> None:
    fh.write("\n")
    fh.write(f"Name  = {mat.name}\n")
    if mat.state is None:
        return
    fh.write(f"State = {_STATE_NAME[mat.state]}\n")

    _write_property(fh, "Thermal Conductivity", mat.k, ("(K)", "(W/m-K)"))
    _write_property(fh, "Density", mat.rho, ("(K)", "(kg/m^3)"))
    _write_property(fh, "Constant Pressure Specific Heat", mat.cp, ("(K)", "(J/kg-K)"))
    _write_property(fh, "Constant Volume Specific Heat", mat.cv, ("(K)", "(J/kg-K)"))

    if mat.state in (LIQUID, GAS):
        _write_property(fh, "Viscosity", mat.mu, ("(K)", "(kg/m-s)"))
        _write_property(fh, "Volumetric Thermal Expansion Coefficient, beta", mat.beta, ("(K)", "(1/K)"))
        _write_property(fh, "Prandtl number, Pr", mat.Pr, ("(K)", "(dimensionless)"))

    fh.write("\nReference:\n")
    fh.write(mat.ref)
