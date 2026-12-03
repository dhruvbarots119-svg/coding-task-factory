"""Problem statements.

Statements are written the way tickets are written in real teams: a feature
request with requirements and acceptance criteria, or a bug report with a
reproduction and the observed vs expected result. They never contain the
solution, line numbers or the injected change.

Bug reports come in three disclosure levels, which is one of the difficulty
levers:
  0 "pinpointed" - names the function and quotes its documented contract
  1 "module"     - names the module only
  2 "symptom"    - only the failing scenario; the solver has to localise it
"""

from __future__ import annotations

import ast
import re
import textwrap

LEVELS = ["pinpointed", "module", "symptom"]


def _split_camel(name: str) -> str:
    name = re.sub(r"^Test", "", name)
    words = re.findall(r"[A-Z]+(?=[A-Z][a-z]|$)|[A-Z]?[a-z0-9]+|[A-Z]+", name)
    return " ".join(words).lower()


def humanize_test(nodeid: str) -> str:
    """'tests/test_cart.py::TestRemove::test_remove_unknown[x]' -> 'remove: remove unknown (x)'."""
    parts = nodeid.split("::")
    name = parts[-1]
    params = ""
    if "[" in name:
        name, params = name.split("[", 1)
        params = f" ({params.rstrip(']')})"
    text = re.sub(r"^test_?", "", name).replace("_", " ").strip()
    if len(parts) > 2:
        cls = _split_camel(parts[-2])
        return f"{cls}: {text}{params}"
    return f"{text}{params}"


def criteria(f2p: list[str], limit: int = 12) -> list[str]:
    seen, out = set(), []
    for nid in f2p:
        h = re.sub(r" \(.*\)$", "", humanize_test(nid))
        if h not in seen:
            seen.add(h)
            out.append(h)
    if len(out) > limit:
        out = out[:limit] + [f"... and {len(out) - limit} more checks"]
    return out


def test_source(repo_root, nodeid: str) -> str | None:
    """Source of the test function behind a node id (dedented)."""
    from .edits import test_function_spans
    path, *rest = nodeid.split("::")
    local = "::".join(rest).split("[")[0]
    try:
        src = (repo_root / path).read_text()
    except OSError:
        return None
    spans = test_function_spans(src)
    if local not in spans:
        return None
    s, e = spans[local]
    return textwrap.dedent("".join(src.splitlines(keepends=True)[s - 1:e])).rstrip()


def _short_msg(msg: str, n: int = 6) -> str:
    # strip run-specific noise so the same task always gets the same text
    msg = re.sub(r" at 0x[0-9a-fA-F]+", "", msg)
    msg = re.sub(r"/[^\s'\"]*/ctf-[^/\s]+/repo/", "", msg)
    lines = [l.rstrip() for l in msg.strip().splitlines() if l.strip()]
    return "\n".join(lines[:n])


def module_label(rel: str) -> str:
    return rel[:-3].replace("/", ".") if rel.endswith(".py") else rel


# ------------------------------------------------------------------ features

def feature_statement(cand, f2p: list[str]) -> tuple[str, str]:
    funcs = cand.info["functions"]
    rel = cand.module_path
    if len(funcs) == 1:
        f = funcs[0]
        title = f"Implement `{f['qualname']}` in `{module_label(rel)}`"
    else:
        names = ", ".join(f"`{f['qualname']}`" for f in funcs)
        owner = funcs[0]["qualname"].split(".")[0] if funcs[0]["is_method"] else module_label(rel)
        title = f"Implement {len(funcs)} missing pieces of `{owner}`: {names}"
    body = [f"## {title}", ""]
    body.append(
        f"The following {'function is' if len(funcs) == 1 else 'functions are'} currently "
        f"stubbed out in `{rel}` and {'raises' if len(funcs) == 1 else 'raise'} "
        "`NotImplementedError`. Implement "
        f"{'it' if len(funcs) == 1 else 'them'} so the module behaves as specified below. "
        "Keep the public signatures unchanged; you may add private helpers.")
    body.append("")
    for f in funcs:
        body.append(f"### `{f['signature']}`" + (f"  (method of `{f['qualname'].split('.')[0]}`)"
                                                  if f["is_method"] else ""))
        body.append("")
        if f["docstring"]:
            body.append(textwrap.indent(f["docstring"].strip(), "> "))
        else:
            body.append("> _No docstring; see the acceptance criteria and how the rest of the "
                        "codebase uses this function._")
        body.append("")
    body.append("### Acceptance criteria")
    body.append("")
    body.append("Hidden tests will check (among existing regression tests) that:")
    body += [f"- {c}" for c in criteria(f2p)]
    return title, "\n".join(body) + "\n"


# ---------------------------------------------------------------------- bugs

def bug_statement(cand, f2p: list[str], messages: dict, repo_root, level: int) -> tuple[str, str]:
    info = cand.info
    rel = cand.module_path
    primary = sorted(f2p, key=lambda n: (len(test_source(repo_root, n) or "x" * 9999), n))[0]
    symptom = humanize_test(primary)
    title = f"Bug in {module_label(rel).split('.')[-1]}: \"{symptom}\" fails"
    if level == 2:
        title = f"Bug report: \"{symptom}\" no longer works"
    body = [f"## {title}", ""]
    if level == 0:
        body.append(f"`{info['function']}` in `{rel}` does not behave as documented.")
        if info.get("docstring"):
            body.append("")
            body.append("Documented contract:")
            body.append("")
            body.append(textwrap.indent(info["docstring"].strip(), "> "))
    elif level == 1:
        body.append(f"Something in `{rel}` produces the wrong result in the scenario below.")
    else:
        body.append("A customer-facing check started failing after a recent change. "
                    "We have not located the cause yet.")
    body += ["", "### Steps to reproduce", ""]
    src = test_source(repo_root, primary)
    if src:
        body += ["```python", src, "```"]
        try:
            fn = ast.parse(src).body[0]
            fixtures = [a.arg for a in fn.args.args if a.arg != "self"]
        except (SyntaxError, IndexError, AttributeError):
            fixtures = []
        if fixtures:
            names = "`, `".join(fixtures)
            body += ["", f"_(`{names}` {'is a pytest fixture' if len(fixtures) == 1 else 'are pytest fixtures'}"
                         " defined in the project's test suite)_"]
    msg = _short_msg(messages.get(primary, ""))
    if msg:
        body += ["", "### Actual result", "", "```", msg, "```"]
    body += ["", "### Expected result", "", "The scenario above passes, and nothing else regresses."]
    others = [c for c in criteria([n for n in f2p if n != primary], limit=6)]
    if others:
        body += ["", "### Other scenarios reported as failing", ""] + [f"- {o}" for o in others]
    return title, "\n".join(l for l in body if l is not None) + "\n"


def llm_statement(cand) -> tuple[str, str]:
    title = cand.info.get("title", "New feature")
    return title, f"## {title}\n\n{cand.info.get('statement', '').strip()}\n"


def is_valid_python(src: str) -> bool:
    try:
        ast.parse(src)
        return True
    except SyntaxError:
        return False
