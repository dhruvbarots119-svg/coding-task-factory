"""Fast tests for the factory itself. They need no Docker and no model."""
import json
import tomllib

import pytest

from taskfactory import author, harbor, mutate
from taskfactory.config import AREAS, REPO, variation_plan
from taskfactory.llm import ModelError, Session
from taskfactory.source import EditError, Source

OLD = "def f(a):\n    return a\n"
NEW = "def f(a, b: int = 0):\n    if a > b and not b:\n        return a + b\n    return a\n"


def test_plan_is_seeded_and_never_repeats_an_area_or_kind():
    plan = variation_plan(5, seed=3)
    assert plan == variation_plan(5, seed=3)
    assert plan != variation_plan(5, seed=4)
    assert len({s.area for s in plan}) == len({s.kind for s in plan}) == 5


def test_plan_refuses_more_tasks_than_areas():
    with pytest.raises(ValueError):
        variation_plan(len(AREAS) + 1, seed=1)


def test_mutants_only_touch_added_lines_and_always_parse():
    found = mutate.mutants("m.py", OLD, NEW)
    changes = {m["change"] for m in found}
    assert {"> -> >=", "and -> or", "drop not", "+ -> -", "return None"} <= changes
    assert all(m["line"] in mutate.added_lines(OLD, NEW) for m in found)
    for m in found:
        assert m["text"] != NEW
        compile(m["text"], "m.py", "exec")


def test_mutants_skip_docstrings_and_annotations():
    new = 'def f(a: "int") -> "str":\n    """Doc 1."""\n    x: int\n'
    assert mutate.mutants("m.py", "", new) == []


def test_mutants_handle_non_ascii_source():
    new = 'def f(a):\n    s = "₹₹"; return a == 1\n'
    assert any("!= 1" in m["text"] for m in mutate.mutants("m.py", "", new))


class FakeSource(Source):
    def __init__(self, files):
        self.contents, self.files = files, list(files)

    def read(self, path):
        return self.contents[path]


def edit(path, search, replace):
    return f'<edit path="{path}">\n<search>\n{search}\n</search>\n<replace>\n{replace}\n</replace>\n</edit>'


def test_edits_apply_and_become_a_git_patch():
    src = FakeSource({"src/click/a.py": OLD})
    changed = src.apply_edits(edit("src/click/a.py", "    return a", "    return a + 1"), {})
    assert changed["src/click/a.py"] == "def f(a):\n    return a + 1\n"
    patch = src.patch(changed)
    assert "--- a/src/click/a.py" in patch and "+    return a + 1" in patch


@pytest.mark.parametrize("reply, message", [
    ("nothing here", "no <edit> blocks"),
    (edit("tests/a.py", "x", "y"), "only files under"),
    (edit("src/click/a.py", "missing", "y"), "found 0 times"),
    (edit("src/click/a.py", "a", "y"), "must be exactly once"),
    (edit("src/click/a.py", "    return a", "    return ("), "src/click/a.py"),
])
def test_bad_edits_are_refused(reply, message):
    with pytest.raises(EditError, match=message):
        FakeSource({"src/click/a.py": OLD}).apply_edits(reply, {})


def test_replay_needs_no_model_and_fails_when_the_recording_ends(tmp_path):
    (tmp_path / "01-propose.json").write_text(json.dumps({"reply": "hello"}))
    ask = Session(tmp_path, replay=True)
    assert ask.ask("propose", "", "") == "hello"
    with pytest.raises(ModelError):
        ask.ask("requirement", "", "")


def test_reply_parsing():
    assert author.tag("<tests>\nx = 1\n</tests>", "tests") == "x = 1\n"
    assert author.tag("<tests>\n```python\nx = 1\n```\n</tests>", "tests") == "x = 1\n"
    assert author.tag("<tests>\n```cpp\nint x;\n```\n</tests>", "tests") == "int x;\n"
    assert author.tests_error("def test_a(): pass\n") == ""
    assert "not valid" in author.tests_error("def (")
    assert author.parse_json('Sure: {"a": 1}') == {"a": 1}
    with pytest.raises(author.FormatError):
        author.parse_json("no json")


def test_a_reply_with_missing_fields_is_asked_for_again(tmp_path):
    for name, reply in (("01-audit", "{}"), ("02-audit-retry", '{"gaps": []}')):
        (tmp_path / f"{name}.json").write_text(json.dumps({"reply": reply}))
    assert author.audit(Session(tmp_path, replay=True), "", "") == {"gaps": []}


def test_package_has_every_part_the_rules_ask_for(tmp_path):
    folder = tmp_path / "click-demo"
    harbor.write_package(folder, {
        "title": 'A "quoted" title', "area": "a", "kind": "k",
        "request": {"url": "https://example.com/1"}, "instruction": "# Do it\n",
        "patch": "diff", "tests": "def test_x(): pass\n", "test_file": "test_demo.py",
        "fail_to_pass": ["tests/test_demo.py::test_x"], "pass_to_pass": ["tests/test_a.py::test_y"]})
    assert {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()} == {
        "instruction.md", "task.toml", "environment/Dockerfile", "solution/solve.sh",
        "solution/solution.patch", "tests/test.sh", "tests/grade.py", "tests/test_demo.py",
        "tests/fail_to_pass.json", "tests/pass_to_pass.json"}
    config = tomllib.loads((folder / "task.toml").read_text())
    assert config["metadata"]["base_commit"] == REPO.base_commit and len(REPO.base_commit) == 40
    assert config["task"]["description"] == 'A "quoted" title'
    script = (folder / "tests/test.sh").read_text()
    assert REPO.base_commit in script and "test_demo.py" in script and "{" not in script
    assert REPO.base_commit in (folder / "environment/Dockerfile").read_text()


def test_a_patch_turns_back_into_the_changed_files():
    src = FakeSource({"src/click/a.py": OLD})
    changed = {"src/click/a.py": NEW, "src/click/new.py": "x = 1\n"}
    assert src.apply_patch(src.patch(changed)) == changed


def test_remembered_results_are_produced_once_and_replayed(tmp_path):
    made = []
    first = Session(tmp_path).remember("rival", lambda: made.append(1) or {"reward": 0.5})
    again = Session(tmp_path, replay=True).remember("rival", lambda: made.append(1))
    assert first == again == {"reward": 0.5} and made == [1]


def test_a_supplied_clone_must_be_at_the_starting_commit(tmp_path):
    from taskfactory.source import git
    git(tmp_path, "init", "-q")
    git(tmp_path, "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "--allow-empty", "-m", "x")
    with pytest.raises(SystemExit, match="not at the starting commit"):
        Source(tmp_path, supplied=True)
