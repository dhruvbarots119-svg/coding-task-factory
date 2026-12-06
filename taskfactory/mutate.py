"""Deliberately broken versions of a reference solution, limited to the lines it added."""

from __future__ import annotations

import ast
import difflib
import random
import re

COMPARE = {ast.Lt: ("<", "<="), ast.LtE: ("<=", "<"), ast.Gt: (">", ">="), ast.GtE: (">=", ">"),
           ast.Eq: ("==", "!="), ast.NotEq: ("!=", "=="), ast.In: ("in", "not in"),
           ast.NotIn: ("not in", "in"), ast.Is: ("is", "is not"), ast.IsNot: ("is not", "is")}
ARITH = {ast.Add: ("+", "-"), ast.Sub: ("-", "+"), ast.Mult: ("*", "//")}


def added_lines(old: str, new: str) -> set[int]:
    """1-based numbers of the lines in `new` that are not in `old`."""
    out: set[int] = set()
    ops = difflib.SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False)
    for tag, _, _, j1, j2 in ops.get_opcodes():
        if tag in ("insert", "replace"):
            out.update(range(j1 + 1, j2 + 1))
    return out


def _skip(tree: ast.AST) -> set[int]:
    """Nodes whose change cannot alter behaviour: annotations, docstrings, overloads."""
    skip: set[int] = set()

    def drop(node):
        skip.update(id(n) for n in ast.walk(node))

    for node in ast.walk(tree):
        if isinstance(node, (ast.AnnAssign, ast.arg)) and node.annotation:
            drop(node.annotation)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.returns:
                drop(node.returns)
            if any("overload" in ast.unparse(d) for d in node.decorator_list):
                drop(node)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            drop(node)
        if isinstance(node, ast.If) and "TYPE_CHECKING" in ast.unparse(node.test):
            drop(node)
        if isinstance(node, ast.Call) and ast.unparse(node.func).endswith("cast") and node.args:
            drop(node.args[0])
    return skip


SWAPS = [("===", "!=="), ("!==", "==="), ("==", "!="), ("!=", "=="), ("<=", "<"), (">=", ">"),
         ("&&", "||"), ("||", "&&"), ("true", "false"), ("false", "true")]
SWAP = re.compile(r"===|!==|==|!=|<=|>=|&&|\|\||\btrue\b|\bfalse\b|(?<![\w.\"'])\d+(?![\w.\"'])")


def text_mutants(path: str, old: str, new: str) -> list[dict]:
    """Broken versions of TypeScript and C++ code, one changed operator or value at a time."""
    found, lines = [], new.splitlines(keepends=True)
    for number in sorted(added_lines(old, new)):
        line = lines[number - 1]
        if line.lstrip().startswith(("//", "/*", "*", "#", "import", "export type", "type ", "interface")):
            continue
        for m in SWAP.finditer(line.split("//")[0]):
            token = m.group()
            other = dict(SWAPS).get(token) or str(int(token) + 1)
            changed = line[:m.start()] + other + line[m.end():]
            found.append({"path": path, "line": number, "change": f"{token} -> {other}",
                          "text": "".join([*lines[:number - 1], changed, *lines[number:]])})
    return found


def mutants(path: str, old: str, new: str) -> list[dict]:
    if not path.endswith(".py"):
        return text_mutants(path, old, new)
    lines, tree = added_lines(old, new), ast.parse(new)
    skip, data = _skip(tree), new.encode()
    starts = [0]
    for line in data.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))

    def span(node):
        return (starts[node.lineno - 1] + node.col_offset,
                starts[node.end_lineno - 1] + node.end_col_offset)

    found = []

    def add(node, start, end, text, label):
        out = (data[:start] + text.encode() + data[end:]).decode()
        try:
            ast.parse(out)
        except SyntaxError:
            return
        found.append({"path": path, "line": node.lineno, "change": label, "text": out})

    def between(node, left, right, old_op, new_op):
        a, b = span(left)[1], span(right)[0]
        gap = data[a:b].decode()
        if gap.count(old_op) == 1:
            add(node, a, b, gap.replace(old_op, new_op), f"{old_op} -> {new_op}")

    for node in ast.walk(tree):
        if getattr(node, "lineno", None) not in lines or id(node) in skip:
            continue
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in COMPARE:
            between(node, node.left, node.comparators[0], *COMPARE[type(node.ops[0])])
        elif isinstance(node, ast.BinOp) and type(node.op) in ARITH:
            between(node, node.left, node.right, *ARITH[type(node.op)])
        elif isinstance(node, ast.BoolOp):
            pair = ("and", "or") if isinstance(node.op, ast.And) else ("or", "and")
            between(node, node.values[0], node.values[1], *pair)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            start, end = span(node)
            inner = span(node.operand)
            add(node, start, end, data[inner[0]:inner[1]].decode(), "drop not")
        elif isinstance(node, ast.Constant):
            start, end = span(node)
            if isinstance(node.value, bool):
                add(node, start, end, str(not node.value), f"{node.value} -> {not node.value}")
            elif type(node.value) is int:
                add(node, start, end, str(node.value + 1), f"{node.value} -> {node.value + 1}")
        elif isinstance(node, ast.If) and not isinstance(node.test, (ast.Compare, ast.BoolOp)):
            start, end = span(node.test)
            add(node, start, end, f"(not ({data[start:end].decode()}))", "invert if")
        elif isinstance(node, ast.Return) and node.value is not None \
                and not (isinstance(node.value, ast.Constant) and node.value.value is None):
            start, end = span(node.value)
            add(node, start, end, "None", "return None")
        elif isinstance(node, (ast.Raise, ast.Continue, ast.Break)):
            start, end = span(node)
            add(node, start, end, "pass", f"remove {type(node).__name__.lower()}")
    return found


def sample(changed: dict[str, str], read, seed: int, limit: int = 40) -> list[dict]:
    """Up to `limit` broken versions, spread over the whole solution."""
    every = [m for path, text in sorted(changed.items())
             for m in mutants(path, read(path), text)]
    if len(every) > limit:
        every = random.Random(seed).sample(every, limit)
    every.sort(key=lambda m: (m["path"], m["line"], m["change"]))
    for i, m in enumerate(every):
        m["id"] = str(i)
    return every
