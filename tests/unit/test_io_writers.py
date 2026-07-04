"""End-to-end CLI/writer smoke tests: run the full pipeline (parse, build,
solve, write every output file) and check the generated files are present
and contain the expected values -- not a byte-for-byte text diff (report
formatting is cosmetic), but the numbers must be right."""

import os

import pytest

import pyTNSolver
from pyTNSolver.cli import run
from pyTNSolver.solver import solve

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
GOLDEN_CASES = os.path.join(REPO_ROOT, "tests", "golden", "cases")


def test_cli_run_steady_writes_all_expected_files(tmp_path, monkeypatch):
    src = os.path.join(GOLDEN_CASES, "composite_wall_series_parallel", "model.inp")
    dst = tmp_path / "cwall1a.inp"
    dst.write_text(open(src).read())

    monkeypatch.chdir(tmp_path)
    model = run("cwall1a", quiet=True)

    for suffix in [".out", "_nd.csv", "_cond.csv", ".rst"]:
        assert (tmp_path / f"cwall1a{suffix}").exists()
    assert not (tmp_path / "cwall1a_timedata.csv").exists()  # steady: no time history

    out_text = (tmp_path / "cwall1a.out").read_text()
    assert "79.994" in out_text
    assert "40.012" in out_text

    nd_csv = (tmp_path / "cwall1a_nd.csv").read_text()
    assert "79.994" in nd_csv


def test_cli_run_transient_writes_timedata_csv(tmp_path, monkeypatch):
    src = os.path.join(FIXTURES, "lumped_transient.inp")
    dst = tmp_path / "lumped.inp"
    dst.write_text(open(src).read())

    monkeypatch.chdir(tmp_path)
    model = run("lumped", quiet=True)

    timedata = (tmp_path / "lumped_timedata.csv").read_text()
    lines = [l for l in timedata.splitlines() if l.strip()]
    assert lines[0].startswith(' "time"')
    assert "91.7648" in lines[-1]  # final temperature, cross-checked against Octave


def test_restart_round_trip(tmp_path):
    m = pyTNSolver.load_inp(os.path.join(GOLDEN_CASES, "composite_wall_series_parallel", "model.inp"))
    solve(m, verbose=False)

    from pyTNSolver.io.restart import read_restart, write_restart

    rst_path = str(tmp_path / "cwall1a.rst")
    write_restart(rst_path, m.spar.time, [n.label for n in m.nodes], [n.T for n in m.nodes])

    ic = read_restart(rst_path)
    by_label = dict(zip(ic.nds, ic.Tinit))
    # `%g`-style formatting in the restart file is lossy to ~6 significant
    # digits in both the original and this port -- not a bug, see writerst.m.
    assert by_label["1"] == pytest.approx(m.get_node("1").T, rel=1e-6)
    assert by_label["Tin"] == pytest.approx(m.get_node("Tin").T, rel=1e-6)
