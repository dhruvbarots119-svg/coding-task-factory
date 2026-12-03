"""Bug-fix tasks.

Apply one small, realistic mutation (off-by-one boundary, flipped condition,
min/max mix-up, wrong arithmetic operator, ...) to a line that the test suite
actually executes. Validation keeps only mutants that some test catches, so
every task has a reproducible failing test. The problem statement is written
like a user bug report: the symptom, never the line."""

from __future__ import annotations

import ast
import random
import re

from ..coverage_map import covered_lines
from ..edits import replace_segment, segment
from ..tasks import Candidate

CMP_SWAP = {ast.Lt: (ast.LtE, "<="), ast.LtE: (ast.Lt, "<"), ast.Gt: (ast.GtE, ">="),
            ast.GtE: (ast.Gt, ">"), ast.Eq: (ast.NotEq, "!="), ast.NotEq: (ast.Eq, "=="),
            ast.In: (ast.NotIn, "not in"), ast.NotIn: (ast.In, "in"),
            ast.Is: (ast.IsNot, "is not"), ast.IsNot: (ast.Is, "is")}
CMP_TOKEN = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==",
             ast.NotEq: "!=", ast.In: "in", ast.NotIn: "not in", ast.Is: "is",
             ast.IsNot: "is not"}
BIN_SWAP = {ast.Add: ("+", "-"), ast.Sub: ("-", "+"), ast.FloorDiv: ("//", "/"),
            ast.Mult: ("*", "//")}
BUG_FAMILY = {
    "boundary": "off-by-one boundary condition",
    "negate": "inverted condition",
    "arith": "wrong arithmetic operator",
    "const": "off-by-one constant",
    "logic": "wrong boolean connective",
    "not": "missing negation",
    "minmax": "min/max mix-up",
}


def _gap_replace(src, lines, left, right, old_tok, new_tok):
    """Replace the operator token that sits between two sibling nodes on one line."""
    if left.end_lineno != right.lineno:
        return None
    gap = segment(lines, left.end_lineno, left.end_col_offset, right.col_offset)
    pattern = r"(?<![\w<>=!])" + re.escape(old_tok) + r"(?![\w<>=])"
    if old_tok.isalpha() or " " in old_tok:
        pattern = r"\b" + re.escape(old_tok).replace(r"\ ", r"\s+") + r"\b"
    hits = list(re.finditer(pattern, gap))
    if len(hits) != 1:
        return None
    m = hits[0]
    new_gap = gap[: m.start()] + new_tok + gap[m.end():]
    return replace_segment(src, left.end_lineno, left.end_col_offset, right.col_offset, new_gap)


class BugInjection:
    name = "bug_injection"

    def __init__(self, index, sources, covmap):
        self.index = index
        self.sources = sources
        self.covmap = covmap

    def _mutations(self, src, fn_node, covered):
        lines = src.splitlines(keepends=True)
        for node in ast.walk(fn_node):
            ln = getattr(node, "lineno", None)
            if ln is None or ln not in covered:
                continue
            if isinstance(node, ast.Compare) and len(node.ops) == 1:
                op = type(node.ops[0])
                if op in CMP_SWAP:
                    new_tok = CMP_SWAP[op][1]
                    fam = "boundary" if op in (ast.Lt, ast.LtE, ast.Gt, ast.GtE) else "negate"
                    out = _gap_replace(src, lines, node.left, node.comparators[0],
                                       CMP_TOKEN[op], new_tok)
                    if out:
                        yield out, f"{fam}:{CMP_TOKEN[op]}->{new_tok}", ln
            elif isinstance(node, ast.BinOp) and type(node.op) in BIN_SWAP:
                old, new = BIN_SWAP[type(node.op)]
                out = _gap_replace(src, lines, node.left, node.right, old, new)
                if out:
                    yield out, f"arith:{old}->{new}", ln
            elif isinstance(node, ast.BoolOp) and len(node.values) == 2:
                old, new = ("and", "or") if isinstance(node.op, ast.And) else ("or", "and")
                out = _gap_replace(src, lines, node.values[0], node.values[1], old, new)
                if out:
                    yield out, f"logic:{old}->{new}", ln
            elif (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not)
                  and node.lineno == node.end_lineno):
                inner = segment(lines, node.operand.lineno, node.operand.col_offset,
                                node.operand.end_col_offset)
                if node.operand.lineno == node.lineno:
                    yield (replace_segment(src, ln, node.col_offset, node.end_col_offset, inner),
                           "not:drop", ln)
            elif (isinstance(node, ast.Constant) and type(node.value) is int
                  and node.lineno == node.end_lineno):
                text = segment(lines, ln, node.col_offset, node.end_col_offset)
                if not re.fullmatch(r"\d+", text):
                    continue
                for delta in (1, -1):
                    v = node.value + delta
                    if v < 0:
                        continue
                    yield (replace_segment(src, ln, node.col_offset, node.end_col_offset, str(v)),
                           f"const:{node.value}->{v}", ln)
            elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                  and node.func.id in ("min", "max")):
                new = "max" if node.func.id == "min" else "min"
                f = node.func
                yield (replace_segment(src, f.lineno, f.col_offset, f.end_col_offset, new),
                       f"minmax:{f.id}->{new}", ln)

    def candidates(self, rng: random.Random):
        by_module = self.index.by_module()
        for rel, funcs in sorted(by_module.items()):
            src = self.sources[rel]
            tree = ast.parse(src)
            covered = covered_lines(self.covmap, rel)
            nodes = {}
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    nodes[node.name] = node
                elif isinstance(node, ast.ClassDef):
                    for sub in node.body:
                        if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            nodes[f"{node.name}.{sub.name}"] = sub
            for f in funcs:
                fn = nodes.get(f.qualname)
                if fn is None:
                    continue
                for broken, kind, line in self._mutations(src, fn, covered):
                    if broken == src:
                        continue
                    try:
                        ast.parse(broken)
                    except SyntaxError:
                        continue
                    fam = kind.split(":")[0]
                    yield Candidate(
                        strategy=self.name, kind=kind, targets=[f.id], module_path=rel,
                        broken={rel: broken}, original={rel: src},
                        info={"function": f.qualname, "signature": f.signature,
                              "docstring": f.docstring, "line": line, "family": fam,
                              "family_desc": BUG_FAMILY[fam], "complexity": f.complexity})
