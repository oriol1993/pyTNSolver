"""The nonlinear solver: steady and transient. Port of ``tnsdriver.m``.

Every element type implements ``elpre(el, mat, Tel)`` (refresh T/velocity-
dependent properties) and ``elmat(el, Tel) -> (lhs, rhs)`` (a *locally
linearized* 2x2 conductance/Jacobian and residual contribution -- linear
conductors like conduction/convection are trivially "linear" already;
radiation's T^4 term is linearized about the current iterate). Because
every element looks the same to the driver, one generalized Newton loop
handles both linear and nonlinear conductors, and steady vs. transient
differ only by whether a capacitance term is added and whether there's an
outer time-step loop.

Simplification vs. the original: MATLAB's ``elmat_*(el, Tel, rhs)`` takes an
``rhs`` accumulator argument, but the caller always resets it to zero
immediately before each call (see tnsdriver.m: ``rhs(:) = 0.0`` right before
``el(e).elmat(...)``), so it is never actually anything but a zero vector on
entry. Dropping that always-zero parameter changes no numeric result.
"""

from __future__ import annotations

import math

import numpy as np

from .errors import ModelError
from .functions_eval import evalfunc
from .materials_lib import rhocvprop
from .model import Model


def solve(model: Model, verbose: bool = True) -> None:
    """Solve the model in place: steady (one pass) or transient (time
    stepping), matching ``tnsdriver.m``.

    Populates, for every node, ``node.T`` (back in I/O units on return);
    for every conductor, ``elpre``/``elmat``/``elpost`` results (``Q``,
    ``U``, etc.); for every source, ``Qtot``; and, for transient models,
    ``model.time_history`` / ``model.T_history`` / ``model.Q_history``
    (one row per printed step, mirroring the in-memory ``timeT``/``timeQ``
    arrays the original buffers before writing ``*_timedata.csv``).
    """
    spar = model.spar
    nodes = model.nodes
    conductors = model.conductors
    nnd = len(nodes)

    if spar.steady:
        ntimesteps = 1
        time = 0.0
        spar.time = time
        dt = 0.0
        transient = False
    else:
        transient = True
        time = spar.begtime
        if spar.dt is not None:
            dt = spar.dt
            ntimesteps = (spar.endtime - spar.begtime) / dt
        elif spar.ntimesteps is not None:
            ntimesteps = spar.ntimesteps
            dt = (spar.endtime - spar.begtime) / spar.ntimesteps
        else:
            raise ModelError("TNSolver - You must set a time step or number of steps.")

    T = np.array(model.T, dtype=float)

    if transient:
        for c in conductors:
            c.Q = 0.0
        model.time_history = [time]
        model.T_history = [[node.T - spar.Toff for node in nodes]]
        model.Q_history = [[0.0 for _ in conductors]]
        model.U_history = [[c.U for c in conductors]]
        nextout = spar.printint

    n_steps = math.floor(ntimesteps)
    for n in range(1, n_steps + 1):
        if transient:
            time = time + dt
            if n == ntimesteps:
                time = spar.endtime
            spar.time = time
            if verbose:
                print(f"\n  Taking a time step to: {time:g}")
            for node in nodes:
                node.Told = node.T

        # -- source terms for this time step (see CHANGES.md #3 for tstatQ) --
        for src in model.sources:
            if src.ntype == 1:
                if src.fncqdot:
                    src.qdot = evalfunc(model.functions[src.fncqdot - 1], time)
                src.Sc = [src.qdot * nodes[j - 1].vol for j in src.nd]
            elif src.ntype == 2:
                if src.fncQ:
                    src.Q = evalfunc(model.functions[src.fncQ - 1], time)
                src.Sc = [src.Q for _ in src.nd]
            elif src.ntype == 3:
                # CHANGES.md #3: real ON/OFF hysteresis, unlike the original's
                # stateless "T < Ton and T < Toff" recheck (which, since a
                # thermostat's Ton is normally below its Toff, degenerates to
                # just "T < Ton" every time -- Toff was never actually used
                # to decide when to turn back off, and nothing remembered
                # whether the heater was already on).
                Ttnd = nodes[src.tnd - 1].T
                if src.on:
                    if Ttnd >= src.Toff:
                        src.on = False
                else:
                    if Ttnd <= src.Ton:
                        src.on = True
                src.Sc = [src.Q if src.on else 0.0 for _ in src.nd]
            else:
                raise ModelError("TNSolver: Oops - unknown source type in assembly.")

        # -- BC values for this time step --
        for bc in model.bcs:
            if bc.fncTinf:
                bc.Tinf = evalfunc(model.functions[bc.fncTinf - 1], time)
                for j in bc.nd:
                    nodes[j - 1].T = bc.Tinf + spar.Toff
                    T[j - 1] = nodes[j - 1].T
            if bc.fncq:
                bc.q = evalfunc(model.functions[bc.fncq - 1], time)
            if bc.fncA:
                bc.A = evalfunc(model.functions[bc.fncA - 1], time)

        # -- nonlinear loop --
        converged = False
        iter_count = 0
        if verbose:
            print("\n     Nonlinear Solve")
            print("  Iteration    Residual")
            print("  ---------  ------------")

        while not converged:
            iter_count += 1

            if transient:
                for node in nodes:
                    if node.matID and node.matID > 1:
                        ndT = (node.T + node.Told) / 2.0
                        rho, cv = rhocvprop(model.materials[node.matID - 1], ndT)
                        node.rhocv = rho * cv
                    if node.mfncID:
                        node.rhocv = evalfunc(model.functions[node.mfncID - 1], time)
                    if node.vfncID:
                        node.vol = evalfunc(model.functions[node.vfncID - 1], time)

            for c in conductors:
                Tel = (nodes[c.elnd[0] - 1].T, nodes[c.elnd[1] - 1].T)
                c.elpre(c, model.materials, Tel)

            A = np.zeros((nnd, nnd))
            b = np.zeros(nnd)

            if transient:
                for node in nodes:
                    if node.vol > 0:
                        row = node.eqn - 1
                        cap = (node.rhocv * node.vol) / dt
                        A[row, row] += cap
                        b[row] += cap * (node.Told - node.T)

            for c in conductors:
                eq1 = nodes[c.elnd[0] - 1].eqn - 1
                eq2 = nodes[c.elnd[1] - 1].eqn - 1
                Tel = (nodes[c.elnd[0] - 1].T, nodes[c.elnd[1] - 1].T)
                lhs, rhs = c.elmat(c, Tel)
                rows = (eq1, eq2)
                for i in range(2):
                    b[rows[i]] += rhs[i]
                    for j in range(2):
                        A[rows[i], rows[j]] += lhs[i, j]

            for src in model.sources:
                for j, sc in zip(src.nd, src.Sc):
                    b[j - 1] += sc

            for i in model.spar.Neumann:
                bc = model.bcs[i - 1]
                if bc.type.lower() == "heat_flux":
                    for j in bc.nd:
                        b[j - 1] += bc.q * bc.A

            for i in model.spar.Dirichlet:
                bc = model.bcs[i - 1]
                for j in bc.nd:
                    eqn = j - 1
                    A[eqn, :] = 0.0
                    A[eqn, eqn] = 1.0
                    b[eqn] = 0.0

            residual = np.linalg.norm(b, 2) / np.linalg.norm(T, 2)
            if verbose:
                print(f"   {iter_count:6d}     {residual:g}")
            if residual < spar.nonlinconv:
                converged = True

            try:
                dT = np.linalg.solve(A, b)
            except np.linalg.LinAlgError as exc:
                raise ModelError(
                    "ERROR: Singular matrix, thermal model is most likely missing a boundary condition."
                ) from exc

            for i, node in enumerate(nodes):
                if abs(dT[i]) > spar.maxchange * node.T:
                    node.T = node.T + math.copysign(spar.maxchange * node.T, dT[i])
                else:
                    node.T = node.T + dT[i]
                T[i] = node.T

            if iter_count > spar.maxit:
                if verbose:
                    print(f"\nWARNING: Nonlinear iterations have exceeded their limit of {spar.maxit}.")
                break

        # -- post-process: heat flow rates --
        for c in conductors:
            Tel = (nodes[c.elnd[0] - 1].T, nodes[c.elnd[1] - 1].T)
            c.Q = c.elpost(c, Tel)

        # Qtot: matches the original's typical (non-crashing) behavior for
        # `for j=1:length(src(i).nd(j))` -- a typo for `length(src(i).nd)`
        # that, depending on a stale `j` left over from an unrelated loop
        # elsewhere in tnsdriver.m, usually collapses to a single j=1
        # iteration but can also crash Octave outright for a single-node
        # source (see CHANGES.md). We always take just the first node,
        # matching the common case, and never crash.
        for src in model.sources:
            src.Qtot = 0.0
            if src.nd:
                j0 = src.nd[0]
                if src.ntype == 1:
                    src.Qtot = src.qdot * nodes[j0 - 1].vol
                else:
                    src.Qtot = src.Q

        if transient and n >= nextout:
            model.time_history.append(time)
            model.T_history.append([node.T - spar.Toff for node in nodes])
            model.Q_history.append([c.Q for c in conductors])
            model.U_history.append([c.U for c in conductors])
            nextout = min(nextout + spar.printint, n_steps)

    model.Q = [c.Q for c in conductors]

    if transient:
        for i, node in enumerate(nodes):
            node.T = model.T_history[-1][i]
            node.Told = node.Told - spar.Toff
        model.T = model.T_history[-1]
    else:
        for i, node in enumerate(nodes):
            node.T = T[i] - spar.Toff
        model.T = [node.T for node in nodes]
