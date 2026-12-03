"""Index a target repository: find every function and method with its exact
source span, so strategies can edit code surgically without reformatting the
rest of the file."""

from __future__ import annotations

import ast
import hashlib
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class FunctionInfo:
    module_path: str          # path relative to repo root, e.g. "more_itertools/more.py"
    qualname: str             # e.g. "chunked" or "Foo.bar"
    lineno: int               # first line of the def (1-based, includes decorators? no)
    end_lineno: int
    body_start: int           # first line of executable body (after docstring)
    docstring: str | None
    signature: str            # "chunked(iterable, n, strict=False)"
    body_lines: int
    is_method: bool
    complexity: int           # rough cyclomatic complexity

    @property
    def id(self) -> str:
        return f"{self.module_path}::{self.qualname}"


@dataclass
class RepoIndex:
    root: Path
    package_dirs: list[str]
    functions: list[FunctionInfo] = field(default_factory=list)
    commit: str = "unknown"

    def by_module(self) -> dict[str, list[FunctionInfo]]:
        out: dict[str, list[FunctionInfo]] = {}
        for f in self.functions:
            out.setdefault(f.module_path, []).append(f)
        return out


_BRANCH_NODES = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.BoolOp,
                 ast.IfExp, ast.comprehension, ast.ExceptHandler, ast.Match)


def _complexity(node: ast.AST) -> int:
    return 1 + sum(isinstance(n, _BRANCH_NODES) for n in ast.walk(node))


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef, qualname: str) -> str:
    args = ast.unparse(node.args)
    return f"{qualname}({args})"


def _iter_functions(tree: ast.Module):
    """Yield (qualname, node, is_method) for top-level functions and methods
    of top-level classes. Nested functions are skipped: they are hard to
    describe as a standalone task."""
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node.name, node, False
        elif isinstance(node, ast.ClassDef):
            for sub in node.body:
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    yield f"{node.name}.{sub.name}", sub, True


def git_commit(root: Path) -> str:
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001
        return "unknown"


def index_repo(root: Path, package_dirs: list[str]) -> RepoIndex:
    root = root.resolve()
    idx = RepoIndex(root=root, package_dirs=package_dirs, commit=git_commit(root))
    for pkg in package_dirs:
        for path in sorted((root / pkg).rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            if "/tests/" in f"/{rel}" or path.name.startswith("test_"):
                continue
            src = path.read_text(encoding="utf-8")
            try:
                tree = ast.parse(src)
            except SyntaxError:
                continue
            for qualname, node, is_method in _iter_functions(tree):
                doc = ast.get_docstring(node)
                body = node.body
                has_doc = (doc is not None and body and isinstance(body[0], ast.Expr)
                           and isinstance(getattr(body[0], "value", None), ast.Constant))
                exec_body = body[1:] if has_doc else body
                if not exec_body:
                    continue
                body_start = exec_body[0].lineno
                # skip trivial bodies (pass / ... / single raise)
                if len(exec_body) == 1 and isinstance(exec_body[0], (ast.Pass, ast.Raise)):
                    continue
                idx.functions.append(FunctionInfo(
                    module_path=rel,
                    qualname=qualname,
                    lineno=node.lineno,
                    end_lineno=node.end_lineno or node.lineno,
                    body_start=body_start,
                    docstring=doc,
                    signature=_signature(node, qualname.split(".")[-1]),
                    body_lines=(node.end_lineno or node.lineno) - body_start + 1,
                    is_method=is_method,
                    complexity=_complexity(node),
                ))
    return idx


def stable_hash(*parts: str, n: int = 10) -> str:
    h = hashlib.sha256("\x00".join(parts).encode()).hexdigest()
    return h[:n]
