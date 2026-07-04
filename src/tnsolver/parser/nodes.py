"""Nodes block parser. Port of ``readnodes.m``."""

from __future__ import annotations

import re

from ..errors import ParseIssue
from ..model import Node
from ..tokenizer import LineReader, tokenize, try_parse_number


def parse_nodes_block(reader: LineReader, issues: list[ParseIssue]) -> list[Node]:
    nodes: list[Node] = []

    while True:
        line = reader.next_line()
        if line is None or re.search(r"end.*nodes", line, re.I):
            break
        tok = tokenize(line)
        if len(tok) != 3:
            issues.append(
                ParseIssue(reader.lnum, f"Invalid node command: 3 parameters are required, {len(tok)} were found.")
            )
            continue

        label = tok[0]
        node = Node(label=label)
        num, status = try_parse_number(tok[1])
        if status:
            node.rhocv = num
        else:
            node.mat = tok[1]
        num, status = try_parse_number(tok[2])
        if status:
            node.vol = num
        else:
            node.strvol = tok[2]
        nodes.append(node)

    return nodes
