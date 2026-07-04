"""The human-readable .out report. Port of writeout.m."""

from __future__ import annotations

import datetime

from ..model import Model
from ..units import setunits
from .writemat import write_material

_VERDATE = "Version 0.9.3-py, August 19, 2018"

_CORRELATION_SECTIONS = {
    3: ("radiation: Surface to Surface Radiation", "hr"),
    4: ("surfrad: Surface Radiation", "hr"),
    6: ("EFCcyl: External Forced Convection - Cylinder", "Re"),
    7: ("ENChcyl: External Natural Convection - Horizontal Cylinder", "Ra"),
    8: ("EFCdiamond: External Forced Convection - Diamond", "Re"),
    9: ("ENChplateup: External Natural Convection - Horizontal Plate Up", "Ra"),
    10: ("ENChplatedown: External Natural Convection - Horizontal Plate Down", "Ra"),
    11: ("ENCvplate: External Natural Convection - Vertical Plate", "Ra"),
    12: ("ENCiplateup: External Natural Convection - Inclined Plate Up", "Ra"),
    13: ("ENCiplatedown: External Natural Convection - Inclined Plate Down", "Ra"),
    16: ("IFCduct: Internal Forced Convection - Duct", "Re"),
    17: ("EFCplate: External Forced Convection - Flat Plate", "Re"),
    18: ("ENCsphere: External Natural Convection - Sphere", "Ra"),
    19: ("EFCsphere: External Forced Convection - Sphere", "Re"),
    20: ("EFCimpjet: External Forced Convection - Impinging Round Jet", "Re"),
    21: ("INCvenc: Internal Natural Convection - Vertical Rectangular Enclosure", "Ra"),
    22: ("FCuser: Forced Convection User Function", "Re"),
    23: ("NCuser: Natural Convection User Function", "Ra"),
}


def write_out(path: str, model: Model) -> None:
    u = setunits(model.spar.units)
    with open(path, "w") as fh:
        fh.write("\n**********************************************************\n")
        fh.write("*                                                        *\n")
        fh.write("*          TNSolver - A Thermal Network Solver           *\n")
        fh.write("*                                                        *\n")
        fh.write(f"*           {_VERDATE:>33s}            *\n")
        fh.write("*                                                        *\n")
        fh.write("**********************************************************\n")

        fh.write(f"\nModel run finished at {datetime.datetime.now():%I:%M %p, on %B %d, %Y}\n")

        fh.write("\n*** Solution Parameters ***\n\n")
        fh.write(f"  Title: {model.spar.title}\n\n")
        fh.write(f"  Type                          =  {model.spar.type}\n")
        fh.write(f"  Units                         =  {model.spar.units}\n")
        fh.write(f"  Temperature units             =  {model.spar.Tunits}\n")
        fh.write(f"  Nonlinear convergence         =  {model.spar.nonlinconv:g}\n")
        fh.write(f"  Maximum nonlinear iterations  =  {model.spar.maxit:d}\n")
        fh.write(f"  Gravity                       =  {model.spar.g:g} ({u.a})\n")
        fh.write(f"  Stefan-Boltzmann constant     =  {model.spar.sigma:g} ({u.sigma})\n")

        _write_nodes(fh, model, u)
        _write_conductors(fh, model, u)
        _write_sources(fh, model, u)
        _write_bcs(fh, model)
        _write_ics(fh, model)
        _write_enclosures(fh, model)
        _write_correlation_sections(fh, model, u)
        _write_energy_balances(fh, model)
        _write_material_library_used(fh, model)


def _write_nodes(fh, model: Model, u) -> None:
    fh.write("\n*** Nodes ***\n\n")
    fh.write("                        Volume   Temperature\n")
    fh.write(f"   Label    Material     ({u.V})       ({u.T})\n")
    fh.write(" --------- ---------- ---------- -----------\n")
    for node in model.nodes:
        fh.write(f"{node.label:>10s} {node.mat:>10s} {node.vol:>10g} {node.T:>11g}\n")


def _write_conductors(fh, model: Model, u) -> None:
    fh.write("\n*** Conductors ***\n\n")
    fh.write("                                                 Q_ij\n")
    fh.write(f"    Label        Type       Node i     Node j      ({u.Q})\n")
    fh.write(" ---------- ------------- ---------- ---------- ----------\n")
    for c in model.conductors:
        fh.write(f" {c.label:>10s} {c.type:>13s} {c.nd1:>10s} {c.nd2:>10s} {c.Q:>10g}\n")


def _write_sources(fh, model: Model, u) -> None:
    if not model.sources:
        return
    fh.write("\n*** Sources ***\n\n")
    fh.write("               Q_i\n")
    fh.write(f"    Type       ({u.Q})     Node(s)\n")
    fh.write(" ---------- ---------- --------------------\n")
    for src in model.sources:
        fh.write(f" {src.type:>10s} {src.Qtot:>10g} ")
        fh.write(" ".join(src.nds))
        fh.write("\n")


def _write_bcs(fh, model: Model) -> None:
    if not model.bcs:
        return
    fh.write("\n*** Boundary Conditions ***\n\n")
    fh.write("    Type       Parameter(s)        Node(s)\n")
    fh.write(" ---------- ------------------ --------------------\n")
    for bc in model.bcs:
        if bc.type.lower() == "fixed_t":
            fh.write(f" {bc.type:>10s} {bc.Tinf:>8g}          ")
        elif bc.type.lower() == "heat_flux":
            fh.write(f" {bc.type:>10s} {bc.q:>8g} {bc.A:>8g} ")
        fh.write(" ".join(bc.nds))
        fh.write("\n")


def _write_ics(fh, model: Model) -> None:
    if not model.ics:
        return
    fh.write("\n*** Initial Conditions ***\n\n")
    fh.write(" Temperature       Node (s)\n")
    fh.write(" -----------  --------------------\n")
    for ic in model.ics:
        fh.write(f" {ic.Tinit[0]:>10g}  ")
        fh.write(" ".join(model.nodes[n - 1].label for n in ic.nd))
        fh.write("\n")


def _write_enclosures(fh, model: Model) -> None:
    for i, enc in enumerate(model.enclosures, start=1):
        fh.write(f"\n*** Radiation Enclosure Number {i} ***\n\n")
        fh.write("   Surface   Emissivity     Area    View Factors\n")
        fh.write(" ----------- ---------- ----------- -------------------\n")
        for k in range(enc.nsurf):
            fh.write(f" {enc.label[k]:>11s} {enc.emiss[k]:>10g}  {enc.A[k]:>10g} ")
            for f in enc.F[k]:
                fh.write(f" {f:6.4f}")
            fh.write("\n")

        fh.write("\n    Generated Radiation Conductors for this Enclosure\n\n")
        fh.write("    Label        Type       Node i     Node j    script-F     Area\n")
        fh.write(" ---------- ------------- ---------- ---------- ---------- ----------\n")
        for e in enc.eln:
            c = model.conductors[e - 1]
            fh.write(f" {c.label:>10s} {c.type:>13s} {c.nd1:>10s} {c.nd2:>10s} {c.sF:>10g} {c.A:>10g}\n")


def _write_correlation_sections(fh, model: Model, u) -> None:
    fh.write("\n*** Conductor Parameters ***\n")

    types = sorted({c.elst for c in model.conductors})
    for elst in types:
        section = _CORRELATION_SECTIONS.get(elst)
        if section is None:
            continue
        title, dimless_name = section
        fh.write(f"\n{title}\n\n")

        if elst in (3, 4):  # radiation, surfrad: no Re/Ra/Nu
            fh.write("                h_r\n")
            fh.write(f"    label    ({u.h})\n")
            fh.write(" ---------- ----------\n")
            for c in model.conductors:
                if c.elst == elst:
                    fh.write(f" {c.label:>10s} {c.hr:>10g}\n")
        elif elst in (22, 23):  # FCuser/NCuser: includes function name
            fh.write("                                       h\n")
            fh.write(f"    label    function   {dimless_name} Number  Nu Number  ({u.h})\n")
            fh.write(" ---------- ---------- ---------- ---------- ----------\n")
            for c in model.conductors:
                if c.elst == elst:
                    dimless = c.Re if dimless_name == "Re" else c.Ra
                    fh.write(f" {c.label:>10s} {c.function_name:>10s} {dimless:>10g} {c.Nu:>10g} {c.h:>10g}\n")
        else:
            fh.write("                                       h\n")
            fh.write(f"    label    {dimless_name} Number  Nu Number  ({u.h})\n")
            fh.write(" ---------- ---------- ---------- ----------\n")
            for c in model.conductors:
                if c.elst == elst:
                    dimless = c.Re if dimless_name == "Re" else c.Ra
                    fh.write(f" {c.label:>10s} {dimless:>10g} {c.Nu:>10g} {c.h:>10g}\n")


def _write_energy_balances(fh, model: Model) -> None:
    nnd = len(model.nodes)
    nel = len(model.conductors)

    node_elements: list[list[int]] = [[] for _ in range(nnd)]
    for e, c in enumerate(model.conductors):
        node_elements[c.elnd[0] - 1].append(e)
        node_elements[c.elnd[1] - 1].append(e)

    fh.write("\n*** Control Volume Energy Balances ***\n")
    for n, node in enumerate(model.nodes):
        fh.write(f"\nEnergy balance for node: {node.label}\n\n")
        fh.write("    nd_i   -  conductor -     nd_j        T_i        T_j       Q_ij    direction\n")
        for e in node_elements[n]:
            c = model.conductors[e]
            if c.elnd[0] - 1 == n:
                direction = "in" if c.Q < 0.0 else "out"
            else:
                direction = "out" if c.Q < 0.0 else "in"
            Ti = model.nodes[c.elnd[0] - 1].T
            Tj = model.nodes[c.elnd[1] - 1].T
            fh.write(f"{c.nd1:>10s} - {c.label:>10s} - {c.nd2:>10s}, {Ti:>10g} {Tj:>10g} {c.Q:>10g}    {direction}\n")


def _write_material_library_used(fh, model: Model) -> None:
    ids = sorted({c.matID for c in model.conductors if c.matID} | {n.matID for n in model.nodes if n.matID})
    if not ids:
        return
    fh.write("\n*** Material Library Properties Used in the Model ***\n")
    for matID in ids:
        write_material(fh, model.materials[matID - 1])
