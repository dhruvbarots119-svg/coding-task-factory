import pytest

import click
from click.testing import CliRunner

MODES = ["invocation", "declaration", "dependency"]


def _logger(log, name):
    def cb(ctx, param, value):
        log.append(name)
        return value

    return cb


def _opt(log, name, **kw):
    return click.Option([f"--{name}"], callback=_logger(log, name), **kw)


def _cmd(params, mode=None, callback=None, name="cli", **kw):
    settings = dict(kw.pop("context_settings", {}))
    if mode is not None:
        settings["param_order"] = mode
    return click.Command(
        name,
        params=params,
        callback=callback or (lambda **k: None),
        context_settings=settings,
        **kw,
    )


# ---------------------------------------------------------------- Context


def test_context_default_param_order_is_invocation():
    ctx = click.Context(_cmd([]))
    assert ctx.param_order == "invocation"
    assert click.Context(_cmd([]), param_order="dependency").param_order == (
        "dependency"
    )


@pytest.mark.parametrize("bad", ["Declaration", "", "dependency ", "random"])
def test_context_invalid_param_order_raises_value_error(bad):
    assert click.Context(_cmd([]), param_order="declaration").param_order == (
        "declaration"
    )
    with pytest.raises(ValueError):
        click.Context(_cmd([]), param_order=bad)


def test_invalid_param_order_in_context_settings_raises_on_invocation():
    good = _cmd([], "declaration")
    assert CliRunner().invoke(good, []).exit_code == 0
    bad = _cmd([], "bogus")
    result = CliRunner().invoke(bad, [])
    assert isinstance(result.exception, ValueError)


def test_context_inherits_parent_param_order_unless_overridden():
    cmd = _cmd([])
    parent = click.Context(cmd, param_order="declaration")
    assert click.Context(cmd, parent=parent).param_order == "declaration"
    child = click.Context(cmd, parent=parent, param_order="dependency")
    assert child.param_order == "dependency"
    assert click.Context(cmd, parent=click.Context(cmd)).param_order == "invocation"


# ---------------------------------------------------------------- Parameter


def test_process_after_default_and_storage():
    assert click.Option(["--x"]).process_after == ()
    assert click.Argument(["x"]).process_after == ()
    assert click.Option(["--x"], process_after=("a", "b")).process_after == (
        "a",
        "b",
    )
    assert click.Argument(["x"], process_after=("a",)).process_after == ("a",)

    @click.command()
    @click.argument("name", required=False, process_after=("user",))
    @click.option("--user")
    def cli(name, user):
        pass

    assert cli.params[0].process_after == ("user",)
    assert cli.params[1].process_after == ()


@pytest.mark.parametrize("bad", ["user", ["user"], {"user"}])
def test_process_after_must_be_a_tuple(bad):
    assert click.Option(["--x"], process_after=("user",)).process_after == ("user",)
    with pytest.raises(TypeError):
        click.Option(["--x"], process_after=bad)
    with pytest.raises(TypeError):
        click.Argument(["x"], process_after=bad)
    with pytest.raises(TypeError):

        @click.command()
        @click.option("--x", process_after=bad)
        def cli(x):
            pass


# ---------------------------------------------------------------- invocation


def test_invocation_mode_keeps_today_order_and_ignores_process_after():
    log = []
    cmd = _cmd(
        [
            _opt(log, "a"),
            _opt(log, "b"),
            _opt(log, "c", process_after=("b",)),
        ],
        "invocation",
    )
    assert CliRunner().invoke(cmd, ["--c", "1", "--a", "1"]).exit_code == 0
    assert log == ["c", "a", "b"]


def test_default_mode_without_setting_ignores_process_after():
    log = []
    cmd = _cmd([_opt(log, "a"), _opt(log, "b", process_after=("a",))])
    assert CliRunner().invoke(cmd, ["--b", "1"]).exit_code == 0
    assert log == ["b", "a"]


# ---------------------------------------------------------------- declaration


def test_declaration_mode_processes_in_declaration_order():
    log = []
    cmd = _cmd([_opt(log, "a"), _opt(log, "b"), _opt(log, "c")], "declaration")
    result = CliRunner().invoke(cmd, ["--c", "1", "--a", "1"])
    assert result.exit_code == 0
    assert log == ["a", "b", "c"]


def test_declaration_mode_ignores_process_after_for_ordering():
    log = []
    cmd = _cmd([_opt(log, "b", process_after=("a",)), _opt(log, "a")], "declaration")
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == ["b", "a"]


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("invocation", ["e", "b", "a"]),
        ("declaration", ["e", "a", "b"]),
        ("dependency", ["e", "a", "b"]),
    ],
)
def test_eager_parameters_first_in_every_mode(mode, expected):
    log = []
    cmd = _cmd(
        [_opt(log, "a"), _opt(log, "b"), _opt(log, "e", is_eager=True)],
        mode,
    )
    result = CliRunner().invoke(cmd, ["--b", "1"])
    assert result.exit_code == 0
    assert log == expected


@pytest.mark.parametrize("mode", ["declaration", "dependency"])
def test_help_option_is_last_in_its_group(mode):
    log = []
    cmd = _cmd([_opt(log, "e1", is_eager=True), _opt(log, "n")], mode)
    result = CliRunner().invoke(cmd, ["--help"])
    assert result.exit_code == 0
    assert "Usage:" in result.output
    # e1 is processed before the help option exits; n is never reached.
    assert log == ["e1"]


# ---------------------------------------------------------------- dependency


def test_dependency_moves_only_the_dependent_parameter():
    log = []
    cmd = _cmd(
        [
            _opt(log, "a", process_after=("c",)),
            _opt(log, "b"),
            _opt(log, "c"),
            _opt(log, "d"),
        ],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == ["b", "c", "a", "d"]


def test_dependency_chain_is_reversed():
    log = []
    cmd = _cmd(
        [
            _opt(log, "a", process_after=("b",)),
            _opt(log, "b", process_after=("c",)),
            _opt(log, "c"),
        ],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == ["c", "b", "a"]


def test_dependency_with_multiple_dependencies():
    log = []
    cmd = _cmd(
        [
            _opt(log, "d"),
            _opt(log, "c", process_after=("a", "b")),
            _opt(log, "a"),
            _opt(log, "b"),
        ],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == ["d", "a", "b", "c"]


def test_dependency_sort_applies_inside_eager_group_and_keeps_boundary():
    log = []
    cmd = _cmd(
        [
            _opt(log, "n1"),
            _opt(log, "e1", is_eager=True, process_after=("e2",)),
            _opt(log, "e2", is_eager=True),
        ],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == ["e2", "e1", "n1"]


def test_non_eager_may_depend_on_eager_parameter():
    log = []
    cmd = _cmd(
        [
            _opt(log, "n", process_after=("e",)),
            _opt(log, "e", is_eager=True),
        ],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == ["e", "n"]


def test_expose_value_false_dependency_is_honoured():
    log = []
    seen = {}

    def cb_b(ctx, param, value):
        log.append("b")
        seen["b"] = tuple(ctx.params)
        return value

    cmd = _cmd(
        [
            click.Option(["--b"], callback=cb_b, process_after=("a",)),
            _opt(log, "a", expose_value=False),
        ],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == ["a", "b"]
    assert seen["b"] == ()


def test_argument_can_depend_on_option():
    log = []
    cmd = _cmd(
        [
            click.Argument(["val"], callback=_logger(log, "val"), process_after=("opt",)),
            _opt(log, "opt"),
        ],
        "dependency",
    )
    result = CliRunner().invoke(cmd, ["v", "--opt", "1"])
    assert result.exit_code == 0
    assert log == ["opt", "val"]


# Each case: list of (name, deps) in declaration order, expected order.
_SORT_CASES = [
    ([("a", ("d",)), ("b", ("d",)), ("c", ()), ("d", ())], ["c", "d", "a", "b"]),
    (
        [("b", ("a",)), ("a", ("d",)), ("c", ("a",)), ("d", ())],
        ["d", "a", "b", "c"],
    ),
    (
        [("x", ("z",)), ("y", ("z",)), ("p", ("y",)), ("z", ())],
        ["z", "x", "y", "p"],
    ),
    (
        [("p", ("y",)), ("q", ()), ("y", ("z",)), ("r", ()), ("z", ())],
        ["q", "r", "z", "y", "p"],
    ),
    (
        [("a", ("b", "c")), ("b", ("c",)), ("c", ()), ("d", ())],
        ["c", "b", "a", "d"],
    ),
    (
        [("m", ()), ("a", ("c",)), ("b", ("a",)), ("c", ()), ("d", ())],
        ["m", "c", "a", "b", "d"],
    ),
    (
        [("a", ("c",)), ("b", ("a",)), ("c", ()), ("d", ())],
        ["c", "a", "b", "d"],
    ),
    (
        [("a", ("d",)), ("b", ()), ("c", ("a",)), ("e", ()), ("d", ())],
        ["b", "e", "d", "a", "c"],
    ),
]


@pytest.mark.parametrize(("spec", "expected"), _SORT_CASES)
def test_dependency_stable_topological_sort_cases(spec, expected):
    log = []
    cmd = _cmd(
        [_opt(log, n, process_after=deps) for n, deps in spec],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == expected


def test_dependency_sort_released_group_in_eager_group():
    log = []
    cmd = _cmd(
        [
            _opt(log, "n"),
            _opt(log, "e1", is_eager=True, process_after=("e3",)),
            _opt(log, "e2", is_eager=True, process_after=("e1",)),
            _opt(log, "e3", is_eager=True),
        ],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert log == ["e3", "e1", "e2", "n"]


def test_dependency_sort_callbacks_see_params_in_order():
    seen = {}

    def mk(name):
        def cb(ctx, param, value):
            seen[name] = tuple(ctx.params)
            return value

        return cb

    cmd = _cmd(
        [
            click.Option(["--a"], callback=mk("a"), process_after=("c",)),
            click.Option(["--b"], callback=mk("b"), process_after=("a",)),
            click.Option(["--c"], callback=mk("c")),
        ],
        "dependency",
    )
    assert CliRunner().invoke(cmd, []).exit_code == 0
    assert seen == {"c": (), "a": ("c",), "b": ("c", "a")}


# ---------------------------------------------------------------- validation


@pytest.mark.parametrize("mode", MODES)
def test_unknown_process_after_name_raises_type_error(mode):
    opt = click.Option(["--home"], process_after=("nope",))
    with pytest.raises(TypeError) as ei:
        _cmd([opt, click.Option(["--user"])], mode)
    assert "home" in str(ei.value)
    assert "nope" in str(ei.value)


def test_validation_happens_at_command_construction_for_subclasses():
    opt = click.Option(["--a"], process_after=("zzz",))
    assert opt.process_after == ("zzz",)
    with pytest.raises(TypeError):
        click.Group("g", params=[opt])
    with pytest.raises(TypeError):
        click.Command("c", params=[opt])


def test_eager_parameter_cannot_depend_on_non_eager():
    with pytest.raises(ValueError):
        _cmd(
            [
                click.Option(["--n"]),
                click.Option(["--e"], is_eager=True, process_after=("n",)),
            ],
            "dependency",
        )


def test_two_parameter_cycle_message():
    a = click.Option(["--a"], process_after=("b",))
    b = click.Option(["--b"], process_after=("a",))
    with pytest.raises(RuntimeError) as ei:
        click.Command("cli", params=[a, b])
    assert str(ei.value) == "Cycle in 'process_after': a -> b -> a"


def test_self_cycle_is_reported():
    a = click.Option(["--a"], process_after=("a",))
    with pytest.raises(RuntimeError) as ei:
        click.Command("cli", params=[a])
    assert "Cycle in 'process_after'" in str(ei.value)
    assert "a -> a" in str(ei.value)


def test_three_parameter_cycle_names_all_members():
    a = click.Option(["--a"], process_after=("b",))
    b = click.Option(["--b"], process_after=("c",))
    c = click.Option(["--c"], process_after=("a",))
    with pytest.raises(RuntimeError) as ei:
        click.Command("cli", params=[a, b, c])
    msg = str(ei.value)
    assert msg.startswith("Cycle in 'process_after': ")
    assert msg.count("->") == 3
    for n in "abc":
        assert n in msg.split(": ", 1)[1]


@pytest.mark.parametrize("mode", MODES)
def test_cycle_detected_in_every_mode(mode):
    a = click.Option(["--a"], process_after=("b",))
    b = click.Option(["--b"], process_after=("a",))
    with pytest.raises(RuntimeError):
        _cmd([a, b], mode)


def test_cycle_behind_acyclic_parameters_is_detected():
    ok = click.Option(["--ok"])
    a = click.Option(["--a"], process_after=("ok", "b"))
    b = click.Option(["--b"], process_after=("a",))
    with pytest.raises(RuntimeError) as ei:
        click.Command("cli", params=[ok, a, b])
    assert str(ei.value).startswith("Cycle in 'process_after': ")
    assert "a" in str(ei.value) and "b" in str(ei.value)


# ---------------------------------------------------------------- single ordering


def test_callbacks_see_only_parameters_processed_before():
    seen = {}

    def mk(name):
        def cb(ctx, param, value):
            seen[name] = tuple(ctx.params)
            return value

        return cb

    cmd = _cmd(
        [
            click.Option(["--a"], callback=mk("a")),
            click.Option(["--b"], callback=mk("b")),
            click.Option(["--c"], callback=mk("c")),
        ],
        "declaration",
    )
    assert CliRunner().invoke(cmd, ["--c", "3"]).exit_code == 0
    assert seen == {"a": (), "b": ("a",), "c": ("a", "b")}


def test_prompts_and_callbacks_follow_dependency_order():
    @click.command(context_settings={"param_order": "dependency"})
    @click.option(
        "--home",
        prompt=True,
        default="",
        process_after=("user",),
        callback=lambda ctx, p, v: v or f"/home/{ctx.params['user']}",
    )
    @click.option("--user", prompt=True)
    def cli(user, home):
        click.echo(f"{user}|{home}")

    result = CliRunner().invoke(cli, [], input="alice\n\n")
    assert result.exit_code == 0
    assert result.output.index("User") < result.output.index("Home")
    assert result.output.rstrip().endswith("alice|/home/alice")


def test_issue_example_with_value_on_command_line():
    @click.command(context_settings={"param_order": "dependency"})
    @click.option("--user", prompt=True)
    @click.option(
        "--home",
        prompt=True,
        process_after=("user",),
        callback=lambda ctx, p, v: v or f"/home/{ctx.params['user']}",
    )
    def cli(user, home):
        click.echo(f"{user}|{home}")

    result = CliRunner().invoke(cli, ["--home", "/x"], input="bob\n")
    assert result.exit_code == 0
    assert "User" in result.output
    assert result.output.rstrip().endswith("bob|/x")


def test_three_prompts_in_dependency_order():
    @click.command(context_settings={"param_order": "dependency"})
    @click.option("--a", prompt=True)
    @click.option("--b", prompt=True, process_after=("c",))
    @click.option("--c", prompt=True)
    def cli(a, b, c):
        click.echo(f"{a},{b},{c}")

    result = CliRunner().invoke(cli, [], input="1\n2\n3\n")
    assert result.exit_code == 0
    assert result.output.rstrip().endswith("1,3,2")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("commandline", click.ParameterSource.COMMANDLINE),
        ("environment", click.ParameterSource.ENVIRONMENT),
        ("default_map", click.ParameterSource.DEFAULT_MAP),
        ("default", click.ParameterSource.DEFAULT),
    ],
)
def test_every_value_source_is_processed_at_its_position(source, expected):
    seen = {}
    captured = {}

    def cb_b(ctx, param, value):
        seen["params"] = tuple(ctx.params)
        return value

    settings = {}
    if source == "default_map":
        settings["default_map"] = {"b": "dm"}
    b = click.Option(
        ["--b"],
        envvar="PARAM_ORDER_TEST_B",
        default="dflt",
        callback=cb_b,
        process_after=("a",),
    )
    a = click.Option(["--a"], default="x")

    def run(**kw):
        captured["src"] = click.get_current_context().get_parameter_source("b")

    cmd = _cmd([b, a], "dependency", callback=run, context_settings=settings)
    args = ["--b", "cl"] if source == "commandline" else []
    env = {"PARAM_ORDER_TEST_B": "env"} if source == "environment" else None
    result = CliRunner().invoke(cmd, args, env=env)
    assert result.exit_code == 0
    assert seen["params"] == ("a",)
    assert captured["src"] == expected


def test_no_state_leaks_between_invocations():
    log = []
    cmd = _cmd(
        [
            _opt(log, "home", process_after=("user",)),
            _opt(log, "user"),
        ],
        "dependency",
    )
    runner = CliRunner()
    assert runner.invoke(cmd, []).exit_code == 0
    assert log == ["user", "home"]
    log.clear()
    assert runner.invoke(cmd, [], param_order="declaration").exit_code == 0
    assert log == ["home", "user"]
    log.clear()
    assert runner.invoke(cmd, []).exit_code == 0
    assert log == ["user", "home"]


def test_missing_required_error_follows_processing_order():
    cmd = _cmd(
        [
            click.Option(["--a"], required=True, process_after=("b",)),
            click.Option(["--b"], required=True),
        ],
        "dependency",
    )
    result = CliRunner().invoke(cmd, [])
    assert result.exit_code == 2
    assert "Missing option '--b'" in result.output
    assert "'--a'" not in result.output


# ---------------------------------------------------------------- subcommands


def test_subcommand_inherits_or_overrides_parent_setting():
    log = []
    s1 = _cmd([_opt(log, "x"), _opt(log, "y")], name="s1")
    s2 = _cmd(
        [_opt(log, "x"), _opt(log, "y")],
        "invocation",
        name="s2",
    )
    root = click.Group(
        "root",
        commands={"s1": s1, "s2": s2},
        context_settings={"param_order": "declaration"},
    )
    runner = CliRunner()
    assert runner.invoke(root, ["s1", "--y", "1", "--x", "1"]).exit_code == 0
    assert log == ["x", "y"]
    log.clear()
    assert runner.invoke(root, ["s2", "--y", "1", "--x", "1"]).exit_code == 0
    assert log == ["y", "x"]


def test_chained_commands_apply_order_per_command():
    log = []
    c1 = _cmd([_opt(log, "x"), _opt(log, "y")], "declaration", name="c1")
    c2 = _cmd([_opt(log, "p"), _opt(log, "q")], name="c2")
    root = click.Group("root", chain=True, commands={"c1": c1, "c2": c2})
    result = CliRunner().invoke(
        root, ["c1", "--y", "1", "--x", "1", "c2", "--q", "1", "--p", "1"]
    )
    assert result.exit_code == 0
    assert log == ["x", "y", "q", "p"]


# ---------------------------------------------------------------- resilient / completion


def test_resilient_parsing_uses_the_order():
    log = []
    cmd = _cmd(
        [_opt(log, "b", process_after=("a",)), _opt(log, "a")],
        "dependency",
    )
    ctx = cmd.make_context("cli", ["--b", "1"], resilient_parsing=True)
    assert ctx.param_order == "dependency"
    assert log == ["a", "b"]


def test_shell_completion_runs_callbacks_in_dependency_order():
    log = []

    def mk(name):
        def cb(ctx, param, value):
            log.append((name, tuple(ctx.params)))
            return value

        return cb

    cmd = _cmd(
        [
            click.Option(["--b"], callback=mk("b"), process_after=("a",)),
            click.Option(["--a"], callback=mk("a")),
        ],
        "dependency",
    )
    result = CliRunner().invoke(
        cmd,
        [],
        env={
            "_CLI_COMPLETE": "bash_complete",
            "COMP_WORDS": "cli --a 1 ",
            "COMP_CWORD": "3",
        },
    )
    assert result.exit_code == 0
    assert log[:2] == [("a", ()), ("b", ("a",))]


@pytest.mark.parametrize("mode", MODES)
def test_shell_completion_completes_arguments_in_declaration_position(mode):
    # Positional arguments are matched by declaration order, so the first
    # argument is the one being completed whatever the processing order is.
    a = click.Argument(
        ["a"],
        process_after=("b",),
        shell_complete=lambda ctx, param, incomplete: ["from-a"],
    )
    b = click.Argument(
        ["b"],
        shell_complete=lambda ctx, param, incomplete: ["from-b"],
    )
    cmd = _cmd([a, b], mode)
    result = CliRunner().invoke(
        cmd,
        [],
        env={
            "_CLI_COMPLETE": "bash_complete",
            "COMP_WORDS": "cli ",
            "COMP_CWORD": "1",
        },
    )
    assert result.exit_code == 0
    assert "from-a" in result.output
    assert "from-b" not in result.output


# ---------------------------------------------------------------- unchanged surfaces


def test_help_output_keeps_declaration_order_and_is_unchanged():
    dep = _cmd(
        [
            click.Option(["--home"], help="h", process_after=("user",)),
            click.Option(["--user"], help="u"),
        ],
        "dependency",
    )
    plain = _cmd(
        [click.Option(["--home"], help="h"), click.Option(["--user"], help="u")]
    )
    r_dep = CliRunner().invoke(dep, ["--help"])
    r_plain = CliRunner().invoke(plain, ["--help"])
    assert r_dep.exit_code == 0
    assert r_dep.output.index("--home") < r_dep.output.index("--user")
    assert r_dep.output == r_plain.output


def test_context_to_info_dict_keeps_original_keys():
    cmd = _cmd([click.Option(["--x"])])
    original_keys = {
        "command",
        "info_name",
        "allow_extra_args",
        "allow_interspersed_args",
        "ignore_unknown_options",
        "auto_envvar_prefix",
    }
    ctx = click.Context(cmd, param_order="declaration")
    assert ctx.param_order == "declaration"
    assert set(ctx.to_info_dict()) == original_keys
    assert "param_order" not in ctx.to_info_dict()

    default_ctx = click.Context(cmd)
    assert default_ctx.param_order == "invocation"
    assert set(default_ctx.to_info_dict()) == original_keys


def test_parameter_to_info_dict_process_after_only_when_non_empty():
    plain = click.Option(["--x"]).to_info_dict()
    assert "process_after" not in plain
    with_edges = click.Option(["--x"], process_after=("y", "z")).to_info_dict()
    assert with_edges.pop("process_after") == ["y", "z"]
    assert with_edges == plain

    arg_plain = click.Argument(["x"]).to_info_dict()
    arg_edges = click.Argument(["x"], process_after=("y",)).to_info_dict()
    assert arg_edges.pop("process_after") == ["y"]
    assert arg_edges == arg_plain

    cmd = _cmd(
        [click.Option(["--home"], process_after=("user",)), click.Option(["--user"])],
        "dependency",
    )
    ctx = click.Context(cmd, param_order="dependency")
    params = ctx.to_info_dict()["command"]["params"]
    assert params[0]["process_after"] == ["user"]
    assert "process_after" not in params[1]
