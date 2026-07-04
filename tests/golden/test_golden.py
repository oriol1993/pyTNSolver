"""Compare the Python port against golden values captured from the real
Octave TNSolver (see capture_reference.sh) for every case under
tests/golden/cases/. Each case's model.inp is solved by this port and its
per-node temperature / per-conductor Q are checked against that case's
octave_nd.csv / octave_cond.csv.
"""

import csv
import glob
import os

import pytest

import pyTNSolver
from pyTNSolver.solver import solve

CASES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases")
CASE_NAMES = sorted(
    os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(CASES_DIR, "*", "model.inp"))
)


def _read_csv(path):
    with open(path) as fh:
        return list(csv.DictReader(fh))


@pytest.mark.parametrize("case_name", CASE_NAMES)
def test_matches_octave(case_name):
    case_dir = os.path.join(CASES_DIR, case_name)
    model = pyTNSolver.load_inp(os.path.join(case_dir, "model.inp"))
    solve(model, verbose=False)

    nd_path = os.path.join(case_dir, "octave_nd.csv")
    cond_path = os.path.join(case_dir, "octave_cond.csv")

    if os.path.exists(nd_path):
        T = {n.label: n.T for n in model.nodes}
        for row in _read_csv(nd_path):
            label = row["label"]
            expected = float(row["temperature (C)"])
            assert T[label] == pytest.approx(expected, abs=2e-3), f"{case_name}: node {label}"

    if os.path.exists(cond_path):
        Q = {c.label: c.Q for c in model.conductors}
        for row in _read_csv(cond_path):
            label = row["label"]
            expected = float(row["Q (W)"])
            assert Q[label] == pytest.approx(expected, abs=2e-2), f"{case_name}: conductor {label}"
