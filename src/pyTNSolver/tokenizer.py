"""Line fetching and tokenization shared by every block reader.

Ports ``nextline.m`` and the token regex that is inlined at the top of every
block-reading loop in ``readinp.m`` (``regexp(str,'[a-zA-Z_0-9+-./]*','match')``).

That MATLAB character class is ``[a-zA-Z_0-9+-./]`` -- inside the brackets the
substring ``+-.`` is a *range* from ``'+'`` (0x2B) to ``'.'`` (0x2E), which
also happens to include ``','`` (0x2C) and ``'-'`` (0x2D). So commas are
accidentally NOT delimiters in the original tokenizer. We replicate that
exactly rather than "fixing" it, since it changes how e.g. ``title = a, b``
or a stray comma in a line would tokenize.
"""

from __future__ import annotations

import re
from typing import Optional

# Same effective character set as MATLAB's [a-zA-Z_0-9+-./] once the
# accidental '+' to '.' range (which includes ',' and '-') is spelled out.
TOKEN_RE = re.compile(r"[A-Za-z0-9_+,./-]+")


def tokenize(line: str) -> list[str]:
    """Split a line into tokens the same way every MATLAB block reader does."""
    return TOKEN_RE.findall(line)


def try_parse_number(tok: str) -> tuple[Optional[float], bool]:
    """Mirror MATLAB's ``[num, status] = str2num(tok)``.

    Returns ``(value, True)`` if the token is a numeric literal, else
    ``(None, False)``. Unlike ``str2num`` this does not evaluate arbitrary
    MATLAB expressions -- only numeric literals are recognized, which is the
    only thing ``.inp`` files actually rely on.

    Verified directly in Octave: since our tokenizer (see TOKEN_RE above)
    treats ',' as a non-delimiter, a comma-separated parameter list like
    ``1.0, 2.0, 3.0`` tokenizes as ``"1.0,"``, ``"2.0,"``, ``"3.0"`` --
    trailing commas attached to the number. ``str2num('1.0,')`` still
    parses to 1.0 (MATLAB evaluates it as the 1x1 matrix literal ``[1.0,]``,
    which tolerates a trailing comma); we reproduce that by stripping commas
    before parsing.
    """
    try:
        return float(tok.replace(",", "")), True
    except ValueError:
        return None, False


def parse_float(tok: str) -> float:
    """Mirror MATLAB's ``str2double``: NaN on failure instead of raising.

    Verified in Octave: ``str2double`` treats ',' as a thousands separator
    and strips it before parsing (``str2double('1.0,')`` -> 1, and even
    ``str2double('1,000')`` -> 1000), rather than failing on it.
    """
    try:
        return float(tok.replace(",", ""))
    except ValueError:
        return float("nan")


class LineReader:
    """Fetch the next non-blank, comment-stripped line from an input file.

    Port of ``nextline.m``. ``!`` starts a comment that runs to the end of
    the line; blank/comment-only lines are skipped silently.
    """

    def __init__(self, fh):
        self._fh = fh
        self.lnum = 0

    def next_line(self) -> Optional[str]:
        """Return the next content line, or None at end of file."""
        for raw in self._fh:
            self.lnum += 1
            content = raw.split("!", 1)[0].strip()
            if content:
                return content
        return None
