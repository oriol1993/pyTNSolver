"""Sanity checks for materials_lib, functions_eval, and scriptF against
hand-computed / Octave-verified values."""

import math

import numpy as np
import pytest

from pyTNSolver.errors import ModelError
from pyTNSolver.functions_eval import evalfunc
from pyTNSolver.materials_lib import PropertyData, betaprop, fluidprop, kprop, matlib
from pyTNSolver.model import Function
from pyTNSolver.scriptF import qcf, script_f


def test_matlib_has_four_named_materials_plus_placeholder():
    mats = matlib()
    names = [m.name for m in mats]
    assert names == ["N/A", "air", "water", "steel", "fir"]


def test_kprop_steel_spline_exact_at_table_point():
    mats = {m.name: m for m in matlib()}
    steel = mats["steel"]
    # kdata table: (273.15, 65.0) is an exact node -> interpolation must be exact.
    assert kprop(steel, 273.15) == pytest.approx(65.0)


def test_kprop_out_of_range_raises_model_error():
    mats = {m.name: m for m in matlib()}
    steel = mats["steel"]
    # kdata table spans 173.15-573.15 K; kprop does NOT clamp (unlike
    # fluidprop) and raises rather than silently returning NaN -- see
    # CHANGES.md item 5.
    with pytest.raises(ModelError):
        kprop(steel, 1000.0)


def test_fluidprop_clamps_out_of_range_air(capsys):
    mats = {m.name: m for m in matlib()}
    air = mats["air"]
    # air table spans 100-450 K; fluidprop clamps, so far out-of-range T
    # should equal the boundary value, not NaN, and should warn.
    k_hi, *_ = fluidprop(air, 10000.0)
    k_at_450, *_ = fluidprop(air, 450.0)
    assert k_hi == pytest.approx(k_at_450)
    assert "WARNING" in capsys.readouterr().out


def test_betaprop_ideal_gas_like_air_positive():
    mats = {m.name: m for m in matlib()}
    air = mats["air"]
    beta = betaprop(air, 300.0)
    assert beta > 0


def test_evalfunc_constant():
    f = Function(name="c", type=0, data=42.0)
    assert evalfunc(f, 0.0) == 42.0
    assert evalfunc(f, 999.0) == 42.0


def test_evalfunc_time_table_linear_interpolation():
    f = Function(name="t", type=1, data=np.array([[0.0, 0.0], [10.0, 100.0]]))
    assert evalfunc(f, 5.0) == pytest.approx(50.0)


def test_evalfunc_out_of_range_is_nan():
    f = Function(name="t", type=1, data=np.array([[0.0, 0.0], [10.0, 100.0]]))
    assert math.isnan(evalfunc(f, -1.0))
    assert math.isnan(evalfunc(f, 11.0))


def test_evalfunc_composite_not_implemented():
    f = Function(name="comp", type=4, data=["a", "b"])
    with pytest.raises(NotImplementedError):
        evalfunc(f, 0.0)


def test_evalfunc_polynomial_not_implemented():
    # CHANGES.md #4: confirmed empirically against the real Octave solver
    # (tests/golden/cases/functions/) that a Polynomial function always
    # evaluates to NaN there too -- evalfunc.m has no case for type 3,
    # same as composite (type 4).
    f = Function(name="poly", type=3, data=np.array([1.0, 0.0]))
    with pytest.raises(NotImplementedError):
        evalfunc(f, 5.0)


def test_scriptf_infinite_parallel_plates_closed_form():
    # F_{1-2} = eps1*eps2 / (eps1 + eps2 - eps1*eps2), from the user manual
    # (eq. 4.126), for two infinite parallel plates (F11=0, F12=1, F21=1, F22=0).
    eps1, eps2 = 0.1, 0.9
    emiss = np.array([eps1, eps2])
    F = np.array([[0.0, 1.0], [1.0, 0.0]])
    sF = script_f(emiss, F)
    expected = eps1 * eps2 / (eps1 + eps2 - eps1 * eps2)
    assert sF[0, 1] == pytest.approx(expected)
    assert sF[1, 0] == pytest.approx(expected)


def test_scriptf_concentric_spheres_closed_form():
    # F_{1-2} = 1 / [1/eps1 + (A1/A2)*(1/eps2 - 1)] (user manual eq. 4.127),
    # concentric spheres r1=0.05, eps1=0.1; r2=0.1, eps2=0.9 -> sF=0.09972
    r1, eps1 = 0.05, 0.1
    r2, eps2 = 0.10, 0.9
    A1 = 4 * math.pi * r1**2
    A2 = 4 * math.pi * r2**2
    emiss = np.array([eps1, eps2])
    F = np.array([[0.0, 1.0], [A1 / A2, 1 - A1 / A2]])
    sF = script_f(emiss, F)
    assert sF[0, 1] == pytest.approx(0.09972, abs=1e-5)


def test_qcf_row_sum_and_symmetry():
    A = np.array([1.0, 1.0])
    F = np.array([[0.0, 1.0], [1.0, 0.0]])
    rowsum, symcheck = qcf(A, F)
    assert rowsum == pytest.approx([1.0, 1.0])
    assert symcheck == pytest.approx([0.0, 0.0])
