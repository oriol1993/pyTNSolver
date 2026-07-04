#!/usr/bin/env bash
# Run a golden-fixture case's model.inp through the real Octave TNSolver and
# save the resulting _nd.csv/_cond.csv into the case directory as
# octave_nd.csv/octave_cond.csv -- the ground truth tests/golden/test_golden.py
# compares the Python port against. Needs `octave-cli` installed.
#
# Usage: capture_reference.sh <case_dir> [<case_dir> ...]
set -euo pipefail

SOLVER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../TNSolver_v0p9p3" && pwd)"

for CASE_DIR in "$@"; do
  CASE_DIR="$(cd "$CASE_DIR" && pwd)"
  WORK=$(mktemp -d)
  cp "$CASE_DIR/model.inp" "$WORK/model.inp"
  ( cd "$WORK" && octave-cli --eval "addpath('$SOLVER_DIR'); tnsolver('model','quiet')" )
  cp "$WORK/model_nd.csv" "$CASE_DIR/octave_nd.csv"
  cp "$WORK/model_cond.csv" "$CASE_DIR/octave_cond.csv"
  rm -rf "$WORK"
  echo "Captured golden files for $CASE_DIR"
done
