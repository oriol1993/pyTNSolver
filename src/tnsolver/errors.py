"""Two-tier error model, matching the original's philosophy.

Tier 1 -- parse errors (``readinp.m`` and friends): malformed lines, bad
numbers, unknown keywords. The original prints ``ERROR: ...`` and sets
``inperr = 1`` but *keeps parsing* so a user sees every problem in one pass.
:class:`InputParser` accumulates these as :class:`ParseIssue` objects instead
of printing immediately; :func:`raise_if_errors` is the equivalent of
``tnsolver.m``'s post-``readinp`` check that aborts before ``init``/solve.

Tier 2 -- fatal structural errors (``init.m``, ``tnsdriver.m``): a dangling
node/material/function reference, a singular matrix, a missing time-step
specification. The original calls MATLAB's ``error()``, which halts
immediately. :class:`ModelError` is the equivalent.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ParseIssue:
    lnum: int
    message: str

    def __str__(self) -> str:
        return f"line {self.lnum}: {self.message}"


class ParseError(Exception):
    """Raised by raise_if_errors() when one or more ParseIssues accumulated."""

    def __init__(self, issues: list[ParseIssue]):
        self.issues = issues
        text = "\n".join(str(i) for i in issues)
        super().__init__(f"{len(issues)} error(s) parsing input file:\n{text}")


class ModelError(Exception):
    """Fatal, immediate error -- equivalent of MATLAB's error() in init.m/tnsdriver.m."""
