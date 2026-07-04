"""Same comparison as test_golden.py, but building each case's model via
the Pythonic builder API (model_api.py's build_model()) instead of parsing
model.inp -- confirms both entry points agree with the real Octave solver,
not just with each other.
"""

import csv
import glob
import importlib.util
import os

import pytest

CASES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases")
API_CASE_NAMES = sorted(
    os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(CASES_DIR, "*", "model_api.py"))
)


def _load_build_model(case_dir):
    spec = importlib.util.spec_from_file_location("model_api", os.path.join(case_dir, "model_api.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_model


def _read_csv(path):
    with open(path) as fh:
        return list(csv.DictReader(fh))


@pytest.mark.parametrize("case_name", API_CASE_NAMES)
def test_api_built_model_matches_octave(case_name):
    case_dir = os.path.join(CASES_DIR, case_name)
    build_model = _load_build_model(case_dir)

    api_model = build_model()
    results = api_model.solve()

    nd_path = os.path.join(case_dir, "octave_nd.csv")
    cond_path = os.path.join(case_dir, "octave_cond.csv")

    if os.path.exists(nd_path):
        for row in _read_csv(nd_path):
            label = row["label"]
            expected = float(row["temperature (C)"])
            assert results.T[label] == pytest.approx(expected, abs=2e-3), f"{case_name}: node {label}"

    if os.path.exists(cond_path):
        for row in _read_csv(cond_path):
            label = row["label"]
            expected = float(row["Q (W)"])
            assert results.Q[label] == pytest.approx(expected, abs=2e-2), f"{case_name}: conductor {label}"
