"""Every existing Examples/*.inp file must parse and build without error."""

import glob
import os

import pytest

import tnsolver

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXAMPLE_FILES = sorted(glob.glob(os.path.join(REPO_ROOT, "Examples", "**", "*.inp"), recursive=True))


@pytest.mark.parametrize("path", EXAMPLE_FILES, ids=[os.path.relpath(p, REPO_ROOT) for p in EXAMPLE_FILES])
def test_example_parses_and_builds(path):
    model = tnsolver.load_inp(path)
    assert len(model.nodes) > 0
    assert len(model.T) == len(model.nodes)
