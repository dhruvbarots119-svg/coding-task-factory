"""Reads the base commit, applies model edits to it, and checks novelty upstream."""

from __future__ import annotations

import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from .config import REPO


class EditError(ValueError):
    pass


def git(repo: Path, *args: str, check: bool = True) -> str:
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.strip()}")
    return p.stdout


class Source:
    """A local clone of the repository, checked out at the starting commit. Only ever read."""

    def __init__(self, clone: Path, supplied: bool = False):
        self.clone = clone
        if not supplied:
            if not (clone / ".git").exists():
                clone.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(["git", "clone", "-q", REPO.url, str(clone)], check=True)
            git(clone, "checkout", "-q", "--detach", REPO.base_commit)
        if git(clone, "rev-parse", "HEAD").strip() != REPO.base_commit:
            raise SystemExit(f"{clone} is not at the starting commit. Run:\n"
                             f"  git -C {clone} checkout {REPO.base_commit}")
        self.files = git(clone, "ls-tree", "-r", "--name-only", REPO.base_commit).split("\n")

    def read(self, path: str) -> str:
        return git(self.clone, "show", f"{REPO.base_commit}:{path}")

    def outline(self) -> str:
        """Public classes and functions with the first line of their docstrings."""
        out = []
        if REPO.language != "python":
            names = re.compile(r"^(?:export (?:declare )?(?:abstract )?(?:function|const|class|interface|type) \w+"
                               r"|class JSON_API \w+|  (?:static |virtual |explicit )*[\w:<>&* ]+ \w+\([^;{]*\)[^;{]*;)",
                               re.M)
            for path in self.files:
                if path.startswith(REPO.edit_roots) and path.endswith((".ts", ".h")) and "/tests/" not in path \
                        and "/locales/" not in path:
                    found = names.findall(self.read(path))
                    out.append(f"\n# {path}\n" + "; ".join(x.strip() for x in found)[:12000])
            return "\n".join(out)
        for path in self.files:
            if not (path.startswith(REPO.src) and path.endswith(".py")) or "/_" in path:
                continue
            out.append(f"\n# {path}")
            for node in ast.parse(self.read(path)).body:
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name[0] != "_":
                    out.append(f"{node.name}: {(ast.get_docstring(node) or '').splitlines()[:1]}")
                    if isinstance(node, ast.ClassDef):
                        subs = [s.name for s in node.body
                                if isinstance(s, ast.FunctionDef) and s.name[0] != "_"]
                        if subs:
                            out.append("    methods: " + ", ".join(dict.fromkeys(subs)))
        return "\n".join(out)

    def upstream_heads(self) -> dict[str, str]:
        """Every upstream branch and the commit it points to in this clone."""
        out = git(self.clone, "for-each-ref", "--format=%(refname:short) %(objectname)",
                  "refs/remotes/origin")
        return dict(line.split() for line in out.splitlines() if line.strip()) or {"HEAD": REPO.base_commit}

    def uses(self, name: str, commit: str) -> bool:
        """Whether the package or changelog at `commit` contains the last part of `name`."""
        word = name.split(".")[-1].strip("()` ")
        return bool(git(self.clone, "grep", "-lwF", "-e", word, commit, "--", *REPO.edit_roots,
                        "CHANGES.md", "CHANGES.rst", check=False))

    def novelty(self, names: list[str], heads: dict[str, str]) -> tuple[list[str], list[str]]:
        """Split `names` into those new to the base commit, and those of them that some
        upstream branch has added since (so the feature may exist there)."""
        new = [n for n in names if not self.uses(n, REPO.base_commit)]
        return new, [n for n in new if any(self.uses(n, sha) for sha in heads.values())]

    def changelog(self, commit: str) -> str:
        return git(self.clone, "show", f"{commit}:{REPO.changelog}", check=False)[:30000] if REPO.changelog else ""

    def documented(self) -> str:
        """The full documentation and examples, which hold recipes click already offers."""
        skip = ("docs/changes.md", "docs/license.md", "docs/conf.py", "docs/contributing.md",
                "docs/upgrade-guides.md", "docs/virtualenv.md")
        return "\n\n".join(f'<file path="{path}">\n{self.read(path)}\n</file>' for path in self.files
                           if path.startswith(REPO.docs) and path not in skip
                           and path.endswith((".md", ".mdx", ".py", ".cpp")))

    def tidy(self, changed: dict[str, str]) -> dict[str, str]:
        """Format the changed files the way the repository does, with its own ruff settings."""
        if REPO.language != "python":
            return changed
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "pyproject.toml").write_text(self.read("pyproject.toml"))
            for path, text in changed.items():
                (repo / path).parent.mkdir(parents=True, exist_ok=True)
                (repo / path).write_text(text)
            for command in (["check", "--select", "I,F401", "--fix"], ["format"]):
                p = subprocess.run([sys.executable, "-m", "ruff", *command, "--quiet", "src"],
                                   cwd=repo, capture_output=True, text=True)
                if "No module named ruff" in p.stderr:
                    raise RuntimeError("ruff is not installed: pip install -e .")
            return {path: (repo / path).read_text() for path in changed}

    def apply_edits(self, reply: str, current: dict[str, str]) -> dict[str, str]:
        """Apply <edit> blocks on top of `current` (path -> text) and return the result."""
        edits = re.findall(r'<edit path="([^"]+)">\s*<search>\n?(.*?)\n?</search>\s*'
                           r'<replace>\n?(.*?)\n?</replace>\s*</edit>', reply, re.S)
        if not edits:
            raise EditError("no <edit> blocks found")
        new, errors = dict(current), []
        for path, search, replace in edits:
            if not path.startswith(tuple(f"{root}/" for root in REPO.edit_roots)) or path.startswith(REPO.tests + "/"):
                errors.append(f"{path}: only files under {' and '.join(REPO.edit_roots)} may change")
                continue
            if path not in new:
                new[path] = self.read(path) if path in self.files else ""
            count = new[path].count(search) if search else int(new[path] == "")
            if count != 1:
                errors.append(f"{path}: search text found {count} times, must be exactly once:\n"
                              f"{search[:400]}")
                continue
            new[path] = new[path].replace(search, replace, 1) if search else replace + "\n"
        for path, text in new.items():
            if not path.endswith(".py"):
                continue
            try:
                compile(text, path, "exec", dont_inherit=True)
            except SyntaxError as e:
                errors.append(f"{path}: {e}")
        if errors:
            raise EditError("\n".join(errors))
        return new

    def apply_patch(self, patch: str) -> dict[str, str]:
        """The files a git patch against the base commit changes, with their new text."""
        paths = re.findall(r"^\+\+\+ b/(.+)$", patch, re.M)
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            for path in paths:
                (repo / path).parent.mkdir(parents=True, exist_ok=True)
                if path in self.files:
                    (repo / path).write_text(self.read(path))
            git(repo, "init", "-q")
            (repo / ".patch").write_text(patch)
            git(repo, "apply", ".patch")
            return {path: (repo / path).read_text() for path in paths}

    def patch(self, changed: dict[str, str]) -> str:
        """Git patch from the base commit to `changed`."""
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-q")
            for path in changed:
                target = repo / path
                target.parent.mkdir(parents=True, exist_ok=True)
                if path in self.files:
                    target.write_text(self.read(path))
            git(repo, "add", "-A")
            git(repo, "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q",
                "--allow-empty", "-m", "base")
            for path, text in changed.items():
                (repo / path).write_text(text)
            git(repo, "add", "-A")
            return git(repo, "diff", "--cached", "--no-color", "--no-ext-diff", "--abbrev=12")
