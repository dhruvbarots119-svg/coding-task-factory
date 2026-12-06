import json
import pathlib

import pytest

import click
from click.testing import CliRunner

HELP_TEXT = "Print the command tree as JSON and exit."
BAD_FIELD_MSG = "Unknown field 'bogus'. Valid fields: path, usage, help, short_help."


def build_app():
    @click.group()
    def app():
        pass

    @app.group()
    def db():
        pass

    @db.command()
    def migrate():
        """Run migrations."""

    @app.command()
    def hello():
        """Say hi."""

    return app


def names(node):
    return [c["name"] for c in node["commands"]]


# ---------------------------------------------------------------- 1, 2, 3


def test_example_paths_and_usage():
    app = build_app()
    tree = click.export_command_tree(app, "app")
    assert tree["name"] == "app"
    assert tree["path"] == "app"
    assert tree["usage"] == "Usage: app [OPTIONS] COMMAND [ARGS]..."
    db = tree["commands"][0]
    assert db["name"] == "db"
    assert db["path"] == "app db"
    assert db["usage"] == "Usage: app db [OPTIONS] COMMAND [ARGS]..."
    migrate = db["commands"][0]
    assert migrate["path"] == "app db migrate"
    assert migrate["usage"] == "Usage: app db migrate [OPTIONS]"
    assert migrate["help"] == "Run migrations."
    assert names(tree) == ["db", "hello"]


def test_key_order_for_leaf_and_group():
    app = build_app()
    tree = click.export_command_tree(app, "app")
    assert list(tree) == [
        "name",
        "path",
        "usage",
        "help",
        "short_help",
        "deprecated",
        "hidden",
        "chain",
        "params",
        "commands",
    ]
    leaf = tree["commands"][1]
    assert list(leaf) == [
        "name",
        "path",
        "usage",
        "help",
        "short_help",
        "deprecated",
        "hidden",
        "chain",
        "params",
    ]
    assert "commands" not in leaf
    assert leaf["chain"] is False
    assert tree["chain"] is False


def test_fields_order_subset_and_empty():
    app = build_app()
    tree = click.export_command_tree(app, "app", fields=("usage", "path"))
    assert list(tree)[:3] == ["name", "usage", "path"]
    child = tree["commands"][1]
    assert list(child)[:3] == ["name", "usage", "path"]

    tree = click.export_command_tree(app, "app", fields=("help",))
    assert "path" not in tree and "usage" not in tree and "short_help" not in tree
    assert list(tree) == [
        "name",
        "help",
        "deprecated",
        "hidden",
        "chain",
        "params",
        "commands",
    ]

    tree = click.export_command_tree(app, "app", fields=())
    assert list(tree) == [
        "name",
        "deprecated",
        "hidden",
        "chain",
        "params",
        "commands",
    ]
    assert list(tree["commands"][0]) == [
        "name",
        "deprecated",
        "hidden",
        "chain",
        "params",
        "commands",
    ]


def test_root_name_defaults_to_command_name():
    app = build_app()
    assert click.export_command_tree(app)["name"] == "app"
    assert click.export_command_tree(app, "custom")["name"] == "custom"
    tree = click.export_command_tree(app, "custom")
    assert tree["commands"][1]["path"] == "custom hello"


def test_child_name_is_listed_name_not_command_name():
    root = click.Group("root")
    root.add_command(click.Command("original"), "alias")
    tree = click.export_command_tree(root, "root")
    assert names(tree) == ["alias"]
    assert tree["commands"][0]["path"] == "root alias"


def test_help_short_help_deprecated_hidden_values():
    cmd = click.Command(
        "c",
        help="  Raw help text.  \n  More.",
        short_help="Short",
        deprecated="use d instead",
    )
    hid = click.Command("h", hidden=True)
    root = click.Group("root")
    root.add_command(cmd)
    root.add_command(hid)
    tree = click.export_command_tree(root, "root", include_hidden=True)
    c = tree["commands"][0]
    assert c["help"] == "  Raw help text.  \n  More."
    assert c["short_help"] == cmd.get_short_help_str()
    assert c["short_help"] == "Short (DEPRECATED: use d instead)"
    assert c["deprecated"] == "use d instead"
    assert c["hidden"] is False
    h = tree["commands"][1]
    assert h["help"] is None
    assert h["deprecated"] is False
    assert h["hidden"] is True


def test_short_help_derived_from_help_uses_default_limit():
    cmd = click.Command("c", help="First sentence. Second sentence goes on and on.")
    tree = click.export_command_tree(cmd, "c")
    assert tree["short_help"] == cmd.get_short_help_str()
    assert "commands" not in tree


def test_params_match_full_param_list_including_help():
    cmd = click.Command(
        "c",
        params=[
            click.Argument(["x"]),
            click.Option(["--name"], default="n", help="A name"),
        ],
    )
    ctx = cmd.make_context("c", [], resilient_parsing=True)
    expected = [p.to_info_dict() for p in cmd.get_params(ctx)]
    tree = click.export_command_tree(cmd, "c")
    assert tree["params"] == expected
    assert tree["params"][0]["name"] == "x"
    assert tree["params"][1]["name"] == "name"
    assert tree["params"][-1]["opts"] == ["--help"]
    assert tree["usage"] == "Usage: c [OPTIONS] X"


def test_commands_empty_list_for_group_without_children():
    tree = click.export_command_tree(click.Group("g"), "g")
    assert tree["commands"] == []


def test_children_only_through_list_and_get_command_order_and_none_skipped():
    class Dynamic(click.Group):
        def list_commands(self, ctx):
            return ["zeta", "alpha", "missing", "mid"]

        def get_command(self, ctx, name):
            if name == "missing":
                return None
            return click.Command(name, help=f"help {name}")

    tree = click.export_command_tree(Dynamic("dyn"), "dyn")
    assert names(tree) == ["zeta", "alpha", "mid"]
    assert tree["commands"][0]["path"] == "dyn zeta"
    assert tree["commands"][1]["help"] == "help alpha"


# ---------------------------------------------------------------- 4


def test_export_with_required_things_and_no_args_is_help_does_not_fail():
    @click.group()
    @click.argument("must")
    @click.option("--req", required=True)
    def g(must, req):
        pass

    @g.command()
    @click.argument("thing")
    @click.option("--who", prompt=True)
    def sub(thing, who):
        pass

    assert g.no_args_is_help
    tree = click.export_command_tree(g, "g")
    assert tree["commands"][0]["path"] == "g MUST sub"
    assert tree["usage"] == "Usage: g [OPTIONS] MUST COMMAND [ARGS]..."


def test_export_with_version_option_does_not_print_or_exit(capsys):
    @click.group()
    @click.version_option("1.2.3", prog_name="app")
    def app():
        pass

    @app.command()
    def run():
        pass

    tree = click.export_command_tree(app, "app")
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""
    opts = [p["opts"] for p in tree["params"]]
    assert ["--version"] in opts
    assert ["--help"] in opts
    assert names(tree) == ["run"]


def test_export_is_repeatable_and_does_not_disturb_normal_invocation():
    calls = []

    @click.group()
    def app():
        calls.append("app")

    @app.command()
    def go():
        calls.append("go")
        click.echo("went")

    first = click.export_command_tree(app, "app")
    second = click.export_command_tree(app, "app")
    assert first == second
    assert calls == []
    result = CliRunner().invoke(app, ["go"])
    assert result.exit_code == 0
    assert result.output == "went\n"
    assert calls == ["app", "go"]


def test_help_option_names_from_context_settings_reach_children():
    g = click.Group("g", context_settings={"help_option_names": ["-h"]})
    g.add_command(click.Command("c"))
    tree = click.export_command_tree(g, "g")
    assert tree["params"][-1]["opts"] == ["-h"]
    assert tree["commands"][0]["params"][-1]["opts"] == ["-h"]
    assert tree["commands"][0]["usage"] == "Usage: g c [OPTIONS]"


# ---------------------------------------------------------------- 5


@pytest.mark.parametrize(
    "fields",
    [("bogus",), ("path", "bogus"), ("path", "bogus", "other"), ("bogus", "path")],
)
def test_unknown_field_names_first_offender(fields):
    with pytest.raises(ValueError) as exc:
        click.export_command_tree(build_app(), "app", fields=fields)
    assert str(exc.value) == BAD_FIELD_MSG


def test_name_is_not_a_valid_field():
    with pytest.raises(ValueError) as exc:
        click.export_command_tree(build_app(), "app", fields=("name",))
    assert str(exc.value) == (
        "Unknown field 'name'. Valid fields: path, usage, help, short_help."
    )


def test_validation_happens_before_traversal():
    seen = []

    class Spy(click.Group):
        def list_commands(self, ctx):
            seen.append("list")
            return []

    with pytest.raises(ValueError) as exc:
        click.export_command_tree(Spy("s"), "s", fields=("bogus",))
    assert str(exc.value) == BAD_FIELD_MSG
    with pytest.raises(ValueError) as exc:
        click.export_command_tree(Spy("s"), "s", max_depth=-1)
    assert str(exc.value) == "max_depth must be non-negative."
    assert seen == []


# ---------------------------------------------------------------- 6


def test_max_depth_zero_truncates_root_group():
    tree = click.export_command_tree(build_app(), "app", max_depth=0)
    assert tree["truncated"] is True
    assert "commands" not in tree


def test_max_depth_one_truncates_subgroups_only_at_limit():
    tree = click.export_command_tree(build_app(), "app", max_depth=1)
    assert "truncated" not in tree
    db, hello = tree["commands"]
    assert db["truncated"] is True
    assert "commands" not in db
    assert "truncated" not in hello


def test_max_depth_two_and_unlimited_expand_everything():
    app = build_app()
    for depth in (2, 3, None):
        tree = click.export_command_tree(app, "app", max_depth=depth)
        db = tree["commands"][0]
        assert "truncated" not in tree
        assert "truncated" not in db
        assert names(db) == ["migrate"]


# ---------------------------------------------------------------- 7


def make_hidden_tree():
    root = click.Group("root")
    visible = click.Command("visible")
    secret = click.Group("secret", hidden=True)
    secret.add_command(click.Command("inner"))
    root.add_command(visible)
    root.add_command(secret)
    return root


def test_hidden_children_and_subtrees_omitted_by_default():
    tree = click.export_command_tree(make_hidden_tree(), "root")
    assert names(tree) == ["secret", "visible"][1:]
    assert "secret" not in json.dumps(tree)


def test_include_hidden_exports_hidden_with_flag_and_subtree():
    tree = click.export_command_tree(make_hidden_tree(), "root", include_hidden=True)
    assert names(tree) == ["secret", "visible"]
    secret = tree["commands"][0]
    assert secret["hidden"] is True
    assert names(secret) == ["inner"]
    assert tree["commands"][1]["hidden"] is False


def test_hidden_root_is_always_exported():
    root = click.Group("root", hidden=True)
    root.add_command(click.Command("c"))
    tree = click.export_command_tree(root, "root")
    assert tree["hidden"] is True
    assert names(tree) == ["c"]


# ---------------------------------------------------------------- 8


def test_self_cycle_marked_once_without_commands():
    g = click.Group("g")
    g.add_command(g, "again")
    tree = click.export_command_tree(g, "g")
    node = tree["commands"][0]
    assert node["name"] == "again"
    assert node["cycle"] is True
    assert "commands" not in node
    assert node["path"] == "g again"
    assert node["usage"] == "Usage: g again [OPTIONS] COMMAND [ARGS]..."
    assert "cycle" not in tree


def test_cycle_through_intermediate_group_to_root():
    root = click.Group("root")
    mid = click.Group("mid")
    root.add_command(mid)
    mid.add_command(root, "back")
    tree = click.export_command_tree(root, "root")
    mid_node = tree["commands"][0]
    assert "cycle" not in mid_node
    back = mid_node["commands"][0]
    assert back["cycle"] is True
    assert back["path"] == "root mid back"
    assert "commands" not in back


def test_same_command_siblings_and_separate_branches_exported_in_full():
    leaf = click.Command("leaf")
    shared = click.Group("shared")
    shared.add_command(click.Command("x"))
    left = click.Group("left")
    right = click.Group("right")
    left.add_command(shared)
    right.add_command(shared)
    root = click.Group("root")
    root.add_command(leaf, "a")
    root.add_command(leaf, "b")
    root.add_command(left)
    root.add_command(right)
    tree = click.export_command_tree(root, "root")
    by_name = {c["name"]: c for c in tree["commands"]}
    assert "cycle" not in by_name["a"] and "cycle" not in by_name["b"]
    assert by_name["a"]["path"] == "root a"
    assert by_name["b"]["path"] == "root b"
    for side in ("left", "right"):
        sh = by_name[side]["commands"][0]
        assert "cycle" not in sh
        assert names(sh) == ["x"]
        assert sh["path"] == f"root {side} shared"


def test_hidden_check_precedes_cycle_check():
    root = click.Group("root", hidden=True)
    root.add_command(root, "self")
    tree = click.export_command_tree(root, "root")
    assert tree["commands"] == []
    tree = click.export_command_tree(root, "root", include_hidden=True)
    node = tree["commands"][0]
    assert node["cycle"] is True
    assert node["hidden"] is True


# ---------------------------------------------------------------- 9


def test_get_command_failure_isolated_to_child():
    class Boom(click.Group):
        def get_command(self, ctx, name):
            if name == "bad":
                raise RuntimeError("boom")
            return super().get_command(ctx, name)

    g = Boom("g")
    g.add_command(click.Command("bad"))
    g.add_command(click.Command("ok"))
    tree = click.export_command_tree(g, "g")
    assert tree["commands"][0] == {"name": "bad", "error": "RuntimeError: boom"}
    assert tree["commands"][1]["name"] == "ok"
    assert tree["commands"][1]["path"] == "g ok"


def test_context_creation_failure_isolated_to_child():
    class BadCtx(click.Command):
        def make_context(self, *args, **kwargs):
            raise ValueError("no ctx")

    g = click.Group("g")
    g.add_command(BadCtx("bad"))
    g.add_command(click.Command("ok"))
    tree = click.export_command_tree(g, "g")
    assert tree["commands"][0] == {"name": "bad", "error": "ValueError: no ctx"}
    assert tree["commands"][1]["name"] == "ok"


def test_node_building_failure_isolated_to_child():
    class BadUsage(click.Command):
        def get_usage(self, ctx):
            raise RuntimeError("usage boom")

    g = click.Group("g")
    g.add_command(BadUsage("bad"))
    g.add_command(click.Command("ok"))
    tree = click.export_command_tree(g, "g")
    assert tree["commands"][0] == {"name": "bad", "error": "RuntimeError: usage boom"}
    assert tree["commands"][1]["usage"] == "Usage: g ok [OPTIONS]"


def test_list_commands_failure_makes_group_an_error_node():
    class BadList(click.Group):
        def list_commands(self, ctx):
            raise OSError("nope")

    root = click.Group("root")
    root.add_command(BadList("inner"))
    root.add_command(click.Command("z"))
    tree = click.export_command_tree(root, "root")
    assert tree["commands"][0] == {"name": "inner", "error": "OSError: nope"}
    assert tree["commands"][1]["name"] == "z"


def test_root_exceptions_propagate_unchanged():
    class BadList(click.Group):
        def list_commands(self, ctx):
            raise KeyError("k")

    class BadUsage(click.Command):
        def get_usage(self, ctx):
            raise ValueError("root usage")

    with pytest.raises(KeyError):
        click.export_command_tree(BadList("r"), "r")
    with pytest.raises(ValueError, match="root usage"):
        click.export_command_tree(BadUsage("r"), "r")


@pytest.mark.parametrize("exc", [KeyboardInterrupt, SystemExit])
def test_base_exceptions_always_propagate(exc):
    class Raiser(click.Group):
        def get_command(self, ctx, name):
            raise exc()

    g = Raiser("g")
    g.add_command(click.Command("c"))
    with pytest.raises(exc):
        click.export_command_tree(g, "g")


# ---------------------------------------------------------------- chain


def test_chain_flag_for_groups_only():
    g = click.Group("c", chain=True)
    g.add_command(click.Command("a"))
    g.add_command(click.Command("b"))
    tree = click.export_command_tree(g, "c")
    assert tree["chain"] is True
    assert names(tree) == ["a", "b"]
    assert all(c["chain"] is False for c in tree["commands"])
    assert tree["commands"][1]["path"] == "c b"


# ---------------------------------------------------------------- 10


def test_command_tree_option_defaults():
    @click.command()
    @click.command_tree_option()
    def cmd():
        pass

    opt = cmd.params[0]
    assert opt.opts == ["--dump-command-tree"]
    assert opt.is_flag
    assert opt.is_eager
    assert opt.hidden
    assert opt.expose_value is False
    assert opt.help == HELP_TEXT


def test_command_tree_option_kwargs_override_and_custom_name():
    @click.command()
    @click.command_tree_option("--tree", hidden=False, help="Custom help")
    def cmd():
        pass

    opt = cmd.params[0]
    assert opt.opts == ["--tree"]
    assert opt.hidden is False
    assert opt.help == "Custom help"
    runner = CliRunner()
    ok = runner.invoke(cmd, ["--tree"], prog_name="cmd")
    assert ok.exit_code == 0
    assert json.loads(ok.output)["name"] == "cmd"
    bad = runner.invoke(cmd, ["--dump-command-tree"], prog_name="cmd")
    assert bad.exit_code == 2


def test_option_hidden_from_help_but_override_shows_it():
    @click.group()
    @click.command_tree_option()
    def hidden_app():
        pass

    @click.group()
    @click.command_tree_option(hidden=False)
    def shown_app():
        pass

    runner = CliRunner()
    r1 = runner.invoke(hidden_app, ["--help"], prog_name="a")
    assert r1.exit_code == 0
    assert "--dump-command-tree" not in r1.output
    r2 = runner.invoke(shown_app, ["--help"], prog_name="a")
    assert r2.exit_code == 0
    assert "--dump-command-tree" in r2.output


def test_help_output_unchanged_by_hidden_option():
    def make(with_opt):
        @click.group()
        def app():
            """Doc."""

        @app.command()
        def go():
            pass

        if with_opt:
            click.command_tree_option()(app)
        return app

    runner = CliRunner()
    plain = runner.invoke(make(False), ["--help"], prog_name="app")
    with_opt = runner.invoke(make(True), ["--help"], prog_name="app")
    assert plain.output == with_opt.output
    assert click.export_command_tree is not None


def test_option_not_passed_to_callback_and_normal_run_unaffected():
    seen = []

    @click.command()
    @click.command_tree_option()
    @click.option("--n", default=1)
    def cmd(n):
        seen.append(n)
        click.echo("ran")

    result = CliRunner().invoke(cmd, ["--n", "3"])
    assert result.exit_code == 0
    assert result.output == "ran\n"
    assert seen == [3]


# ---------------------------------------------------------------- 11


def make_dump_app(**opt_kwargs):
    @click.group()
    @click.command_tree_option(**opt_kwargs)
    def app():
        click.echo("group ran")

    @app.group()
    def db():
        pass

    @db.command()
    def migrate():
        """Run migrations."""

    @app.command(hidden=True)
    def secret():
        pass

    return app


def test_dump_outputs_json_and_exits_zero():
    app = make_dump_app()
    result = CliRunner().invoke(app, ["--dump-command-tree"], prog_name="app")
    assert result.exit_code == 0
    expected = click.export_command_tree(app, "app")
    assert result.output == json.dumps(expected, indent=2, default=str) + "\n"
    data = json.loads(result.output)
    assert data["name"] == "app"
    assert list(data)[:5] == ["name", "path", "usage", "help", "short_help"]
    assert "group ran" not in result.output
    assert names(data) == ["db"]
    assert data["commands"][0]["commands"][0]["path"] == "app db migrate"


def test_dump_uses_info_name_from_invocation():
    app = make_dump_app()
    result = CliRunner().invoke(app, ["--dump-command-tree"], prog_name="myprog")
    data = json.loads(result.output)
    assert data["name"] == "myprog"
    assert data["path"] == "myprog"
    assert data["commands"][0]["path"] == "myprog db"


def test_dump_honours_include_hidden_and_max_depth():
    runner = CliRunner()
    app = make_dump_app(include_hidden=True)
    data = json.loads(
        runner.invoke(app, ["--dump-command-tree"], prog_name="app").output
    )
    assert names(data) == ["db", "secret"]
    assert data["commands"][1]["hidden"] is True

    app = make_dump_app(max_depth=0)
    data = json.loads(
        runner.invoke(app, ["--dump-command-tree"], prog_name="app").output
    )
    assert data["truncated"] is True
    assert "commands" not in data

    app = make_dump_app(max_depth=1)
    data = json.loads(
        runner.invoke(app, ["--dump-command-tree"], prog_name="app").output
    )
    assert data["commands"][0]["truncated"] is True


def test_dump_settings_do_not_leak_between_commands():
    runner = CliRunner()
    shallow = make_dump_app(max_depth=0)
    deep = make_dump_app()
    first = json.loads(
        runner.invoke(shallow, ["--dump-command-tree"], prog_name="app").output
    )
    second = json.loads(
        runner.invoke(deep, ["--dump-command-tree"], prog_name="app").output
    )
    third = json.loads(
        runner.invoke(shallow, ["--dump-command-tree"], prog_name="app").output
    )
    assert first == third
    assert "commands" not in first
    assert "truncated" not in second
    assert names(second) == ["db"]


def test_dump_works_with_missing_required_argument_and_option():
    @click.group()
    @click.command_tree_option()
    @click.argument("must")
    @click.option("--req", required=True)
    @click.option("--who", prompt=True)
    def app(must, req, who):
        pass

    @app.command()
    def sub():
        pass

    result = CliRunner().invoke(app, ["--dump-command-tree"], prog_name="app")
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["usage"].startswith("Usage: app")
    assert names(data) == ["sub"]


def test_dump_is_eager_and_skips_other_callbacks():
    seen = []

    def record(ctx, param, value):
        seen.append(value)
        return value

    @click.command()
    @click.command_tree_option()
    @click.option("--name", callback=record)
    def cmd(name):
        seen.append("body")

    result = CliRunner().invoke(
        cmd, ["--name", "x", "--dump-command-tree"], prog_name="cmd"
    )
    assert result.exit_code == 0
    assert json.loads(result.output)["name"] == "cmd"
    assert "x" not in seen and "body" not in seen


def test_dump_on_subcommand_exports_that_command_with_its_info_name():
    @click.group()
    def app():
        pass

    @app.group()
    @click.command_tree_option()
    def db():
        pass

    @db.command()
    def migrate():
        pass

    result = CliRunner().invoke(app, ["db", "--dump-command-tree"], prog_name="app")
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["name"] == "db"
    assert data["path"] == "db"
    assert data["commands"][0]["path"] == "db migrate"


def test_dump_on_plain_command_has_no_commands_key():
    @click.command()
    @click.command_tree_option()
    @click.argument("x")
    def cmd(x):
        pass

    result = CliRunner().invoke(cmd, ["--dump-command-tree"], prog_name="cmd")
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert "commands" not in data
    assert data["usage"] == "Usage: cmd [OPTIONS] X"
    assert any(p["opts"] == ["--dump-command-tree"] for p in data["params"])


def test_dump_not_triggered_with_resilient_parsing(capsys):
    app = make_dump_app()
    ctx = app.make_context("app", ["--dump-command-tree"], resilient_parsing=True)
    assert ctx.command is app
    captured = capsys.readouterr()
    assert captured.out == ""


def test_dump_serializes_non_json_values_with_str():
    path = pathlib.Path("some") / "file.txt"

    @click.command()
    @click.command_tree_option()
    @click.option("--cfg", default=path)
    def cmd(cfg):
        pass

    result = CliRunner().invoke(cmd, ["--dump-command-tree"], prog_name="cmd")
    assert result.exit_code == 0
    data = json.loads(result.output)
    cfg = next(p for p in data["params"] if p["name"] == "cfg")
    assert cfg["default"] == str(path)


def test_dump_includes_deprecated_child_without_warning_output():
    @click.group()
    @click.command_tree_option()
    def app():
        pass

    @app.command(deprecated=True)
    def old():
        """Old one."""

    result = CliRunner().invoke(app, ["--dump-command-tree"], prog_name="app")
    assert result.exit_code == 0
    data = json.loads(result.output)
    assert data["commands"][0]["deprecated"] is True
    assert data["commands"][0]["short_help"] == "Old one. (DEPRECATED)"


def test_dump_matches_export_of_same_tree_roundtrip():
    app = make_dump_app(include_hidden=True)
    result = CliRunner().invoke(app, ["--dump-command-tree"], prog_name="app")
    expected = json.loads(
        json.dumps(
            click.export_command_tree(app, "app", include_hidden=True),
            indent=2,
            default=str,
        )
    )
    assert json.loads(result.output) == expected


# ---------------------------------------------------------------- resources


def test_export_closes_the_contexts_it_creates():
    closed = []

    class Tracked(click.ParamType):
        name = "tracked"

        def convert(self, value, param, ctx):
            if ctx is not None:
                ctx.call_on_close(lambda: closed.append(param.name))
            return value

    @click.group()
    @click.option("--r", type=Tracked(), default="x")
    def app(r):
        pass

    @app.command()
    @click.option("--c", type=Tracked(), default="y")
    def sub(c):
        pass

    tree = click.export_command_tree(app, "app")
    assert names(tree) == ["sub"]
    assert sorted(closed) == ["c", "r"]

    closed.clear()
    result = CliRunner().invoke(
        click.Group("outer", commands={"app": app}), ["app", "sub", "--help"]
    )
    assert result.exit_code == 0
