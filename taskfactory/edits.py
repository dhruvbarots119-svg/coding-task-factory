"""Surgical source edits and patch helpers.

Edits work on line/column spans taken from the AST, so everything outside the
edited span is byte-for-byte identical. That keeps reference patches minimal
and readable, like a human-written diff."""

from __future__ import annotations

import ast
import difflib
import re


def line_indent(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def stub_function(src: str, body_start: int, end_lineno: int, message: str) -> str:
    """Replace lines body_start..end_lineno (1-based, inclusive) with a single
    `raise NotImplementedError(...)`, keeping signature and docstring."""
    lines = src.splitlines(keepends=True)
    indent = line_indent(lines[body_start - 1])
    stub = f'{indent}raise NotImplementedError("{message}")\n'
    return "".join(lines[: body_start - 1] + [stub] + lines[end_lineno:])


def remove_spans(src: str, spans: list[tuple[int, int]]) -> str:
    """Delete whole-line spans (1-based inclusive). Applied bottom-up so line
    numbers of earlier spans stay valid."""
    lines = src.splitlines(keepends=True)
    for start, end in sorted(spans, reverse=True):
        # also eat one blank line before the span so spacing stays tidy
        if start >= 2 and not lines[start - 2].strip():
            start -= 1
        del lines[start - 1: end]
    return "".join(lines)


def replace_segment(src: str, lineno: int, col: int, end_col: int, new: str) -> str:
    """Replace text on one line between byte-ish columns (AST offsets are
    UTF-8 byte offsets; convert to str indices)."""
    lines = src.splitlines(keepends=True)
    line = lines[lineno - 1]
    b = line.encode("utf-8")
    new_line = (b[:col].decode("utf-8") + new + b[end_col:].decode("utf-8"))
    lines[lineno - 1] = new_line
    return "".join(lines)


def segment(src_lines: list[str], lineno: int, col: int, end_col: int) -> str:
    return src_lines[lineno - 1].encode("utf-8")[col:end_col].decode("utf-8")


def unified_diff(rel: str, before: str, after: str) -> str:
    """git-style unified diff for one file ('' if identical)."""
    if before == after:
        return ""
    header = f"diff --git a/{rel} b/{rel}\n"
    fromfile, tofile = f"a/{rel}", f"b/{rel}"
    if before == "":
        header += "new file mode 100644\n"
        fromfile = "/dev/null"
    elif after == "":
        header += "deleted file mode 100644\n"
        tofile = "/dev/null"
    diff = difflib.unified_diff(before.splitlines(keepends=True),
                                after.splitlines(keepends=True),
                                fromfile=fromfile, tofile=tofile, n=3)
    text = "".join(d if d.endswith("\n") else d + "\n\\ No newline at end of file\n"
                   for d in diff)
    return header + text


def multi_diff(before: dict[str, str], after: dict[str, str]) -> str:
    out = []
    for rel in sorted(set(before) | set(after)):
        out.append(unified_diff(rel, before.get(rel, ""), after.get(rel, "")))
    return "".join(out)


def diff_stats(patch: str) -> tuple[int, int]:
    added = sum(1 for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++"))
    removed = sum(1 for l in patch.splitlines() if l.startswith("-") and not l.startswith("---"))
    return added, removed


def normalize_for_hash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------- test hiding

def test_function_spans(test_src: str) -> dict[str, tuple[int, int]]:
    """Map 'Class::test_name' / 'test_name' to its (start, end) line span,
    including decorators."""
    tree = ast.parse(test_src)
    spans: dict[str, tuple[int, int]] = {}

    def span(node):
        start = min([node.lineno] + [d.lineno for d in node.decorator_list])
        return start, node.end_lineno

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            spans[node.name] = span(node)
        elif isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    spans[f"{node.name}::{sub.name}"] = span(sub)
    return spans


def hide_tests(test_src: str, local_ids: set[str]) -> str:
    """Remove the given test functions ('Class::name' or 'name', params
    stripped). Classes left without test methods get a `pass` so the file
    still imports."""
    spans = test_function_spans(test_src)
    targets = [spans[i] for i in local_ids if i in spans]
    if not targets:
        return test_src
    new = remove_spans(test_src, targets)
    # repair classes whose body became empty
    try:
        ast.parse(new)
        return new
    except SyntaxError:
        pass
    lines = new.splitlines(keepends=True)
    out = []
    for i, line in enumerate(lines):
        out.append(line)
        if re.match(r"\s*class \w+.*:\s*$", line):
            nxt = next((l for l in lines[i + 1:] if l.strip()), "")
            if line_indent(nxt) <= line_indent(line):
                out.append(line_indent(line) + "    pass\n")
    return "".join(out)
