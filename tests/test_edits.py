import ast
import subprocess

from taskfactory.edits import hide_tests, multi_diff, stub_function, unified_diff

SRC = '''def keep():
    return 1


def target(x):
    """Doc."""
    y = x + 1
    return y * 2


class C:
    def m(self):
        return 3
'''

TESTS = '''import pytest


class TestA:
    def test_one(self):
        assert 1

    @pytest.mark.parametrize("v", [1, 2])
    def test_two(self, v):
        assert v


class TestOnly:
    def test_solo(self):
        assert True


def test_free():
    assert True
'''


def test_stub_keeps_signature_and_docstring():
    out = stub_function(SRC, 7, 8, "TODO: implement target")
    assert 'def target(x):\n    """Doc."""\n    raise NotImplementedError("TODO: implement target")\n' in out
    assert "y = x + 1" not in out
    assert out.startswith("def keep():\n    return 1\n")       # rest untouched
    ast.parse(out)


def test_diff_is_minimal():
    out = stub_function(SRC, 7, 8, "x")
    d = unified_diff("m.py", SRC, out)
    assert d.count("\n-") == 2 + 1 and d.count("\n+") == 1 + 1   # incl. ---/+++ headers


def test_new_file_diff_header():
    d = unified_diff("t.py", "", "a = 1\n")
    assert "new file mode" in d and "--- /dev/null" in d


def test_hide_tests_methods_and_params():
    out = hide_tests(TESTS, {"TestA::test_two", "test_free"})
    ast.parse(out)
    assert "test_two" not in out and "parametrize" not in out and "test_free" not in out
    assert "test_one" in out and "test_solo" in out


def test_hide_last_method_leaves_valid_class():
    out = hide_tests(TESTS, {"TestOnly::test_solo"})
    tree = ast.parse(out)
    cls = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "TestOnly"][0]
    assert isinstance(cls.body[0], ast.Pass)


def test_patches_apply_with_git(tmp_path):
    (tmp_path / "m.py").write_text(SRC)
    after = stub_function(SRC, 7, 8, "x")
    patch = multi_diff({"m.py": SRC}, {"m.py": after})
    (tmp_path / "p.patch").write_text(patch)
    r = subprocess.run(["git", "apply", "p.patch"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "m.py").read_text() == after
