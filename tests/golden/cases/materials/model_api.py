"""Same model as model.inp, built with the Pythonic builder API instead.

Materials aren't (yet) exposed through a dedicated builder method beyond
add_material(material) -- construct the same materials_lib.Material objects
the parser would produce and register them directly.
"""

import numpy as np

import pyTNSolver
from pyTNSolver.materials_lib import CONST, POLY, SOLID, SPLINE, TABLE, Material, PropertyData

TOFF = 273.15


def build_model() -> pyTNSolver.Model:
    m = pyTNSolver.Model(type="steady", units="SI", title="Verification: user-defined Material block (const/table/spline/polynomial)")

    mymetal = Material(name="mymetal", state=SOLID, ref="made up for pyTNSolver verification testing")
    mymetal.rho = PropertyData(type=CONST, data=np.array([TOFF, 8000.0]))
    mymetal.k = PropertyData(type=TABLE, data=np.array([[0.0 + TOFF, 50.0], [100.0 + TOFF, 55.0], [200.0 + TOFF, 60.0]]))
    mymetal.cv = PropertyData(type=SPLINE, data=np.array([[0.0 + TOFF, 400.0], [100.0 + TOFF, 420.0], [200.0 + TOFF, 450.0]]))
    m.add_material(mymetal)

    mypoly = Material(name="mypoly", state=SOLID, ref="made up for pyTNSolver verification testing")
    mypoly.rho = PropertyData(type=CONST, data=np.array([TOFF, 7500.0]))
    mypoly.k = PropertyData(type=POLY, data=np.array([0.05, 40.0]), range=(250.0 + TOFF, 400.0 + TOFF))
    mypoly.cv = PropertyData(type=CONST, data=np.array([TOFF, 500.0]))
    m.add_material(mypoly)

    m.add_conductor("c_const", "conduction", "hot1", "cold1", material="mymetal", L=0.05, A=0.01)
    m.add_conductor("c_poly", "conduction", "hot2", "cold2", material="mypoly", L=0.05, A=0.01)

    m.add_boundary_condition("fixed_T", T=120.0, nodes=["hot1", "hot2"])
    m.add_boundary_condition("fixed_T", T=20.0, nodes=["cold1", "cold2"])

    return m
