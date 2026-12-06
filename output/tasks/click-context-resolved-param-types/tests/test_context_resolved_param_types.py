import threading

import click
import pytest
from click.testing import CliRunner

TAGS = {"a": ["x1", "x2"], "b": ["y1"]}


class Boom(Exception):
    pass


def tag_type(ctx):
    return click.Choice(TAGS[ctx.params["foo"]])


def make_cli(**tag_kwargs):
    @click.command()
    @click.option("--foo", type=click.Choice(["a", "b"]))
    @click.option(
        "--tag",
        type_from_context=tag_type,
        type_depends_on=("foo",),
        **tag_kwargs,
    )
    def cli(foo, tag):
        click.echo(f"{foo}:{tag}")

    return cli


def simple(resolver, **kw):
    @click.command()
    @click.option("--foo", default="a")
    @click.option("--v", type_from_context=resolver, type_depends_on=("foo",), **kw)
    def cli(foo, v):
        click.echo(repr(v))

    return cli


def build(params):
    return click.Command("cli", params=params, callback=lambda **kw: None)


def rec(log, name):
    def cb(ctx, param, value):
        log.append(name)
        return value

    return cb


def complete(cmd, words, cword):
    r = CliRunner().invoke(
        cmd,
        [],
        prog_name="cli",
        env={
            "_CLI_COMPLETE": "bash_complete",
            "COMP_WORDS": words,
            "COMP_CWORD": str(cword),
        },
    )
    assert r.exit_code == 0, r.output
    return r.output.splitlines()


def comp_cli(resolver, **kw):
    @click.command()
    @click.option("--foo", type=click.Choice(["a", "b"]))
    @click.option(
        "--tag",
        type=click.Choice(["s1", "s2"]),
        type_from_context=resolver,
        type_depends_on=("foo",),
        **kw,
    )
    def cli(foo, tag):
        pass

    return cli


# ---------------------------------------------------------------- basics


def test_choice_depends_on_parsed_value():
    cli = make_cli()
    r = CliRunner().invoke(cli, ["--foo", "a", "--tag", "x1"])
    assert r.exit_code == 0, r.output
    assert r.output == "a:x1\n"
    r = CliRunner().invoke(cli, ["--foo", "b", "--tag", "y1"])
    assert r.exit_code == 0, r.output
    assert r.output == "b:y1\n"


def test_invalid_value_is_bad_parameter_with_existing_message():
    r = CliRunner().invoke(make_cli(), ["--foo", "a", "--tag", "y1"])
    assert r.exit_code == 2
    assert "Invalid value for '--tag'" in r.output
    assert "'y1' is not one of 'x1', 'x2'." in r.output


def test_attributes_are_stored_and_default_to_none():
    opt = click.Option(["--tag"], type_from_context=tag_type, type_depends_on=("foo",))
    assert opt.type_from_context is tag_type
    assert opt.type_depends_on == ("foo",)
    arg = click.Argument(["x"], type_from_context=tag_type, type_depends_on=("foo",))
    assert arg.type_from_context is tag_type
    assert arg.type_depends_on == ("foo",)
    plain = click.Option(["--p"])
    assert plain.type_from_context is None
    assert plain.type_depends_on is None


# ------------------------------------------------------------ validation


@pytest.mark.parametrize("deps", [None, ()])
def test_type_from_context_requires_dependencies(deps):
    # Construction must not raise; the check happens at parse time.
    opt = click.Option(
        ["--tag"],
        type_from_context=lambda ctx: click.Choice(["a"]),
        type_depends_on=deps,
    )
    cmd = build([opt])
    with pytest.raises(RuntimeError):
        cmd.make_context("cli", ["--tag", "a"])
    r = CliRunner().invoke(cmd, ["--tag", "a"])
    assert isinstance(r.exception, RuntimeError)


@pytest.mark.parametrize(
    "deps",
    [
        ("nope",),
        ("--foo",),
        ("tag",),
        ("_click_default_help",),
        ("foo", "nope"),
    ],
)
def test_invalid_dependency_names_raise(deps):
    cmd = build(
        [
            click.Option(["--foo"]),
            click.Option(
                ["--tag"],
                type_from_context=lambda ctx: click.Choice(["a"]),
                type_depends_on=deps,
            ),
        ]
    )
    with pytest.raises(RuntimeError):
        cmd.make_context("cli", ["--foo", "1", "--tag", "a"])


def test_dependency_on_parent_command_parameter_raises():
    @click.group()
    @click.option("--foo")
    def cli(foo):
        pass

    @cli.command()
    @click.option(
        "--tag",
        type_from_context=lambda ctx: click.Choice(["x"]),
        type_depends_on=("foo",),
    )
    def sub(tag):
        pass

    r = CliRunner().invoke(cli, ["--foo", "a", "sub", "--tag", "x"])
    assert isinstance(r.exception, RuntimeError)


def test_validation_happens_before_help_is_processed():
    cmd = build(
        [
            click.Option(
                ["--tag"],
                type_from_context=lambda ctx: click.Choice(["a"]),
                type_depends_on=("nope",),
            )
        ]
    )
    r = CliRunner().invoke(cmd, ["--help"])
    assert isinstance(r.exception, RuntimeError)


# ------------------------------------------------------- processing order


def test_dependency_processed_before_dependent():
    log = []
    cmd = build(
        [
            click.Option(["--a"], callback=rec(log, "a")),
            click.Option(
                ["--tag"],
                type_from_context=lambda ctx: click.Choice(["t"]),
                type_depends_on=("z",),
                callback=rec(log, "tag"),
            ),
            click.Option(["--b"], callback=rec(log, "b")),
            click.Option(["--z"], callback=rec(log, "z")),
        ]
    )
    r = CliRunner().invoke(cmd, ["--tag", "t", "--z", "1"])
    assert r.exit_code == 0, r.output
    assert sorted(log) == ["a", "b", "tag", "z"]
    assert log.index("z") < log.index("tag")
    assert log.index("a") < log.index("b")


def test_order_unchanged_for_commands_not_using_the_feature():
    glog, slog = [], []

    @click.group()
    @click.option("--a", callback=rec(glog, "a"))
    @click.option("--b", callback=rec(glog, "b"))
    def cli(a, b):
        pass

    @cli.command()
    @click.option(
        "--tag",
        type_from_context=lambda ctx: click.Choice(["t"]),
        type_depends_on=("z",),
        callback=rec(slog, "tag"),
    )
    @click.option("--z", callback=rec(slog, "z"))
    def sub(tag, z):
        pass

    r = CliRunner().invoke(cli, ["--b", "1", "--a", "2", "sub", "--tag", "t", "--z", "1"])
    assert r.exit_code == 0, r.output
    assert glog == ["b", "a"]
    assert slog == ["z", "tag"]


def test_eager_parameter_depending_on_non_eager_raises():
    cmd = build(
        [
            click.Option(["--n"]),
            click.Option(
                ["--e"],
                is_eager=True,
                type_from_context=lambda ctx: None,
                type_depends_on=("n",),
            ),
        ]
    )
    with pytest.raises(RuntimeError):
        cmd.make_context("cli", ["--n", "1", "--e", "2"])


def test_non_eager_may_depend_on_eager_and_eagerness_is_honoured():
    log = []
    cmd = build(
        [
            click.Option(
                ["--n"],
                type_from_context=lambda ctx: None,
                type_depends_on=("e",),
                callback=rec(log, "n"),
            ),
            click.Option(
                ["--e"],
                is_eager=True,
                type_from_context=lambda ctx: None,
                type_depends_on=("d",),
                callback=rec(log, "e"),
            ),
            click.Option(["--d"], is_eager=True, callback=rec(log, "d")),
        ]
    )
    r = CliRunner().invoke(cmd, ["--n", "1", "--e", "2", "--d", "3"])
    assert r.exit_code == 0, r.output
    assert log == ["d", "e", "n"]


@pytest.mark.parametrize("names", [("alpha", "beta"), ("alpha", "beta", "gamma")])
def test_dependency_cycle_raises_naming_parameters(names):
    params = [
        click.Option(
            [f"--{n}"],
            type_from_context=lambda ctx: None,
            type_depends_on=(names[(i + 1) % len(names)],),
        )
        for i, n in enumerate(names)
    ]
    cmd = build(params)
    with pytest.raises(RuntimeError) as exc:
        cmd.make_context("cli", [])
    for n in names:
        assert n in str(exc.value)


def test_transitive_dependencies_declared_in_reverse():
    @click.command()
    @click.option(
        "--c",
        type_from_context=lambda ctx: click.Choice(["c" + ctx.params["b"]]),
        type_depends_on=("b",),
    )
    @click.option(
        "--b",
        type_from_context=lambda ctx: click.Choice(["b" + ctx.params["a"]]),
        type_depends_on=("a",),
    )
    @click.option("--a")
    def cli(a, b, c):
        click.echo(f"{a} {b} {c}")

    r = CliRunner().invoke(cli, ["--c", "cb1", "--b", "b1", "--a", "1"])
    assert r.exit_code == 0, r.output
    assert r.output == "1 b1 cb1\n"
    r = CliRunner().invoke(cli, ["--c", "c1", "--b", "b1", "--a", "1"])
    assert r.exit_code == 2


# ------------------------------------------------------------ resolution


def test_callable_sees_only_already_processed_parameters():
    seen = {}

    def res(ctx):
        seen["snap"] = dict(ctx.params)
        return None

    @click.command()
    @click.option("--foo", default="a")
    @click.option("--tag", type_from_context=res, type_depends_on=("foo",))
    @click.option("--bar", default="late")
    def cli(foo, tag, bar):
        click.echo(f"{foo}|{tag}|{bar}")

    r = CliRunner().invoke(cli, ["--tag", "x"])
    assert r.exit_code == 0, r.output
    assert r.output == "a|x|late\n"
    assert seen["snap"]["foo"] == "a"
    assert "bar" not in seen["snap"]
    assert "tag" not in seen["snap"]


def test_missing_dependency_is_not_a_real_value_and_none_falls_back_to_static_type():
    seen = []

    def res(ctx):
        seen.append(ctx.params.get("foo"))
        return None

    @click.command()
    @click.option("--foo")
    @click.option("--n", type=int, type_from_context=res, type_depends_on=("foo",))
    def cli(foo, n):
        click.echo(repr(n))

    r = CliRunner().invoke(cli, ["--n", "5"])
    assert r.exit_code == 0, r.output
    # The callable ran exactly once.
    assert len(seen) == 1
    # The missing dependency is not a real value (it may be the internal
    # unset marker rather than None).
    assert not isinstance(seen[0], str)
    # The static int type was used for conversion.
    assert r.output == "5\n"


@pytest.mark.parametrize(
    "returned,raw,expected",
    [
        (int, "7", "7"),
        (float, "1.5", "1.5"),
        (click.INT, "3", "3"),
        (str, "abc", "'abc'"),
        (click.Choice(["q"]), "q", "'q'"),
    ],
)
def test_returned_value_goes_through_convert_type(returned, raw, expected):
    r = CliRunner().invoke(simple(lambda ctx: returned), ["--v", raw])
    assert r.exit_code == 0, r.output
    assert r.output == expected + "\n"


def test_returned_type_rejects_bad_input():
    r = CliRunner().invoke(simple(lambda ctx: int), ["--v", "abc"])
    assert r.exit_code == 2
    assert "Invalid value for '--v'" in r.output
    assert "'abc' is not a valid integer." in r.output


def _num_type(ctx):
    return int if ctx.params["foo"] == "a" else float


@pytest.mark.parametrize("foo,expected", [("a", "5"), ("b", "5.0")])
@pytest.mark.parametrize("source", ["cmdline", "env", "default", "default_map"])
def test_resolved_type_applies_to_every_value_source(source, foo, expected):
    kw = {}
    inv = {}
    args = ["--foo", foo]
    if source == "cmdline":
        args += ["--v", "5"]
    elif source == "env":
        kw["envvar"] = "V_ENV"
        inv["env"] = {"V_ENV": "5"}
    elif source == "default":
        kw["default"] = "5"
    else:
        inv["default_map"] = {"v": "5"}
    r = CliRunner().invoke(simple(_num_type, **kw), args, **inv)
    assert r.exit_code == 0, r.output
    assert r.output == expected + "\n"


def test_envvar_value_is_validated_against_resolved_type():
    cli = make_cli(envvar="TAG_ENV")
    r = CliRunner().invoke(cli, ["--foo", "a"], env={"TAG_ENV": "x2"})
    assert r.exit_code == 0, r.output
    assert r.output == "a:x2\n"
    r = CliRunner().invoke(cli, ["--foo", "a"], env={"TAG_ENV": "zz"})
    assert r.exit_code == 2
    assert "'zz' is not one of 'x1', 'x2'." in r.output


@pytest.mark.parametrize(
    "kw,args,expected",
    [
        ({"multiple": True}, ["--v", "1", "--v", "2"], "(1, 2)"),
        ({"nargs": 2}, ["--v", "1", "2"], "(1, 2)"),
        (
            {"multiple": True, "nargs": 2},
            ["--v", "1", "2", "--v", "3", "4"],
            "((1, 2), (3, 4))",
        ),
    ],
)
def test_scalar_type_applies_per_element(kw, args, expected):
    r = CliRunner().invoke(simple(lambda ctx: int, **kw), args)
    assert r.exit_code == 0, r.output
    assert r.output == expected + "\n"


def test_callable_runs_once_per_parameter_per_context():
    calls = []

    def res(ctx):
        calls.append(1)
        return int

    r = CliRunner().invoke(
        simple(res, multiple=True), ["--v", "1", "--v", "2", "--v", "3"]
    )
    assert r.exit_code == 0, r.output
    assert r.output == "(1, 2, 3)\n"
    assert len(calls) == 1


def test_no_state_leaks_between_invocations_and_static_type_untouched():
    cli = make_cli()
    tag_param = cli.params[1]
    original = tag_param.type
    runner = CliRunner()
    assert runner.invoke(cli, ["--foo", "a", "--tag", "x1"]).exit_code == 0
    r = runner.invoke(cli, ["--foo", "b", "--tag", "x1"])
    assert r.exit_code == 2
    assert "'x1' is not 'y1'." in r.output
    r = runner.invoke(cli, ["--foo", "b", "--tag", "y1"])
    assert r.output == "b:y1\n"
    r = runner.invoke(cli, ["--foo", "a", "--tag", "y1"])
    assert r.exit_code == 2
    assert tag_param.type is original


def test_concurrent_parses_resolve_independently():
    barrier = threading.Barrier(2, timeout=10)

    def res(ctx):
        foo = ctx.params["foo"]
        barrier.wait()
        return click.Choice(TAGS[foo])

    cmd = build(
        [
            click.Option(["--foo"]),
            click.Option(["--tag"], type_from_context=res, type_depends_on=("foo",)),
        ]
    )
    results = {}
    errors = []

    def run(foo, tag):
        try:
            ctx = cmd.make_context("cli", ["--foo", foo, "--tag", tag])
            results[foo] = ctx.params["tag"]
        except BaseException as e:  # noqa: BLE001
            errors.append(e)

    threads = [
        threading.Thread(target=run, args=("a", "x1")),
        threading.Thread(target=run, args=("b", "y1")),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=20)
    assert not errors
    assert results == {"a": "x1", "b": "y1"}


# ---------------------------------------------------------- callable errors


@pytest.mark.parametrize("exc", [ValueError("vv"), LookupError("ll"), IndexError("ii")])
def test_value_and_lookup_errors_become_bad_parameter(exc):
    def res(ctx):
        raise exc

    r = CliRunner().invoke(simple(res), ["--v", "1"])
    assert r.exit_code == 2
    assert f"Invalid value for '--v': {exc.args[0]}" in r.output


def test_key_error_in_callable_is_bad_parameter():
    r = CliRunner().invoke(make_cli(), ["--tag", "x1"])
    assert r.exit_code == 2
    assert "Invalid value for '--tag'" in r.output


@pytest.mark.parametrize("exc_type", [Boom, TypeError])
def test_other_exceptions_propagate_unchanged(exc_type):
    def res(ctx):
        raise exc_type("boom")

    r = CliRunner().invoke(simple(res), ["--v", "1"])
    assert type(r.exception) is exc_type
    assert str(r.exception) == "boom"


def test_resilient_parsing_resets_failed_values_to_missing():
    seen = []

    def res(ctx):
        seen.append("foo" in ctx.params)
        return click.Choice(["q"])

    cmd = build(
        [
            click.Option(["--foo"], type=int),
            click.Option(["--tag"], type_from_context=res, type_depends_on=("foo",)),
        ]
    )
    ctx = cmd.make_context(
        "cli", ["--foo", "zz", "--tag", "q"], resilient_parsing=True
    )
    assert seen == [True]
    assert ctx.params["foo"] is None
    assert ctx.params["tag"] == "q"

    def bad(ctx):
        raise ValueError("nope")

    cmd2 = build(
        [
            click.Option(["--foo"]),
            click.Option(["--tag"], type_from_context=bad, type_depends_on=("foo",)),
        ]
    )
    ctx = cmd2.make_context("cli", ["--foo", "1", "--tag", "q"], resilient_parsing=True)
    assert ctx.params["tag"] is None


# ------------------------------------------------------------------ prompts


def test_prompt_revalidates_against_resolved_type():
    r = CliRunner().invoke(
        make_cli(prompt=True), ["--foo", "a"], input="bad\nx2\n"
    )
    assert r.exit_code == 0, r.output
    assert "Tag: " in r.output
    assert "'bad' is not one of 'x1', 'x2'." in r.output
    assert r.output.endswith("a:x2\n")


def test_prompt_retries_do_not_rerun_callable():
    calls = []

    def res(ctx):
        calls.append(1)
        return click.Choice(TAGS[ctx.params["foo"]])

    @click.command()
    @click.option("--foo")
    @click.option("--tag", prompt=True, type_from_context=res, type_depends_on=("foo",))
    def cli(foo, tag):
        click.echo(f"{foo}:{tag}")

    r = CliRunner().invoke(cli, ["--foo", "a"], input="bad\nworse\nx1\n")
    assert r.exit_code == 0, r.output
    assert r.output.endswith("a:x1\n")
    assert len(calls) == 1


# --------------------------------------------------------- shell completion


def test_completion_uses_resolved_type():
    cli = comp_cli(tag_type)
    assert complete(cli, "cli --foo a --tag ", 4) == ["plain,x1", "plain,x2"]
    assert complete(cli, "cli --foo b --tag y", 4) == ["plain,y1"]


def test_completion_falls_back_when_dependency_missing():
    cli = comp_cli(tag_type)
    assert complete(cli, "cli --tag ", 2) == ["plain,s1", "plain,s2"]


@pytest.mark.parametrize("exc_type", [Boom, KeyError, ValueError])
def test_completion_swallows_callable_errors(exc_type):
    def res(ctx):
        raise exc_type("x")

    cli = comp_cli(res)
    assert complete(cli, "cli --foo a --tag ", 4) == ["plain,s1", "plain,s2"]


def test_custom_shell_complete_takes_precedence():
    cli = comp_cli(tag_type, shell_complete=lambda ctx, param, inc: ["custom"])
    assert complete(cli, "cli --foo a --tag ", 4) == ["plain,custom"]


# ------------------------------------------------- introspection and help


def test_to_info_dict_reports_dependencies_and_static_type():
    opt = click.Option(
        ["--tag"],
        type=click.Choice(["s1", "s2"]),
        type_from_context=tag_type,
        type_depends_on=("foo",),
    )
    info = opt.to_info_dict()
    assert info["type_depends_on"] == ["foo"]
    assert isinstance(info["type_depends_on"], list)
    assert info["type"]["name"] == "choice"
    assert info["type"]["choices"] == ("s1", "s2")
    assert "type_depends_on" not in click.Option(["--foo"]).to_info_dict()
    arg = click.Argument(["x"], type_from_context=tag_type, type_depends_on=("foo",))
    assert arg.to_info_dict()["type_depends_on"] == ["foo"]


def test_help_uses_static_type():
    cli = comp_cli(lambda ctx: click.Choice(["dynchoice"]))
    r = CliRunner().invoke(cli, ["--foo", "a", "--help"])
    assert r.exit_code == 0, r.output
    assert "[s1|s2]" in r.output
    assert "dynchoice" not in r.output


def test_parameter_source_is_unaffected():
    @click.command()
    @click.option("--foo", default="a")
    @click.option(
        "--tag",
        default="x1",
        envvar="TAG_ENV",
        type_from_context=tag_type,
        type_depends_on=("foo",),
    )
    @click.pass_context
    def cli(ctx, foo, tag):
        click.echo(f"{tag} {ctx.get_parameter_source('tag').name}")

    runner = CliRunner()
    assert runner.invoke(cli, ["--tag", "x2"]).output == "x2 COMMANDLINE\n"
    assert runner.invoke(cli, [], env={"TAG_ENV": "x2"}).output == "x2 ENVIRONMENT\n"
    assert runner.invoke(cli, []).output == "x1 DEFAULT\n"


# ------------------------------------------- interactions with other features


def test_nested_commands_resolve_independently():
    @click.group()
    @click.option("--foo")
    @click.option(
        "--tag",
        type_from_context=lambda ctx: click.Choice(["g-" + ctx.params["foo"]]),
        type_depends_on=("foo",),
    )
    def cli(foo, tag):
        click.echo(f"group {foo} {tag}")

    @cli.command()
    @click.option("--foo")
    @click.option(
        "--tag",
        type_from_context=lambda ctx: click.Choice(["s-" + ctx.params["foo"]]),
        type_depends_on=("foo",),
    )
    def sub(foo, tag):
        click.echo(f"sub {foo} {tag}")

    runner = CliRunner()
    r = runner.invoke(
        cli, ["--foo", "1", "--tag", "g-1", "sub", "--foo", "2", "--tag", "s-2"]
    )
    assert r.exit_code == 0, r.output
    assert r.output == "group 1 g-1\nsub 2 s-2\n"
    r = runner.invoke(
        cli, ["--foo", "1", "--tag", "g-1", "sub", "--foo", "2", "--tag", "g-2"]
    )
    assert r.exit_code == 2
    assert "'g-2' is not 's-2'" in r.output


def test_chained_invocations_of_same_command_do_not_share_resolution():
    @click.group(chain=True)
    def cli():
        pass

    cli.add_command(make_cli(), "sub")
    runner = CliRunner()
    r = runner.invoke(
        cli, ["sub", "--foo", "a", "--tag", "x1", "sub", "--foo", "b", "--tag", "y1"]
    )
    assert r.exit_code == 0, r.output
    assert r.output == "a:x1\nb:y1\n"
    r = runner.invoke(
        cli, ["sub", "--foo", "a", "--tag", "x1", "sub", "--foo", "b", "--tag", "x1"]
    )
    assert r.exit_code == 2


def test_arguments_can_use_resolved_types():
    @click.command()
    @click.argument(
        "vals",
        nargs=-1,
        type_from_context=lambda ctx: int if ctx.params["foo"] == "a" else str,
        type_depends_on=("foo",),
    )
    @click.option("--foo")
    def cli(vals, foo):
        click.echo(repr(vals))

    runner = CliRunner()
    assert runner.invoke(cli, ["1", "2", "--foo", "a"]).output == "(1, 2)\n"
    assert runner.invoke(cli, ["1", "2", "--foo", "b"]).output == "('1', '2')\n"

    @click.command()
    @click.argument("tag", type_from_context=tag_type, type_depends_on=("foo",))
    @click.option("--foo")
    def cli2(tag, foo):
        click.echo(f"{foo}:{tag}")

    r = runner.invoke(cli2, ["x1", "--foo", "a"])
    assert r.exit_code == 0, r.output
    assert r.output == "a:x1\n"
    r = runner.invoke(cli2, ["zz", "--foo", "a"])
    assert r.exit_code == 2
    assert "'zz' is not one of 'x1', 'x2'." in r.output


def test_callbacks_run_dependency_first_and_receive_resolved_value():
    log = []

    def cb_foo(ctx, param, value):
        log.append(("foo", value))
        return value

    def cb_tag(ctx, param, value):
        log.append(("tag", value))
        return value

    @click.command()
    @click.option(
        "--tag",
        type_from_context=lambda ctx: int,
        type_depends_on=("foo",),
        callback=cb_tag,
    )
    @click.option("--foo", callback=cb_foo)
    def cli(tag, foo):
        pass

    r = CliRunner().invoke(cli, ["--tag", "5", "--foo", "a"])
    assert r.exit_code == 0, r.output
    assert log == [("foo", "a"), ("tag", 5)]


def test_dependency_value_is_already_converted():
    @click.command()
    @click.option("--n", type=int)
    @click.option(
        "--limit",
        type_from_context=lambda ctx: click.IntRange(0, ctx.params["n"]),
        type_depends_on=("n",),
    )
    def cli(n, limit):
        click.echo(f"{n}:{limit}")

    runner = CliRunner()
    r = runner.invoke(cli, ["--n", "5", "--limit", "3"])
    assert r.exit_code == 0, r.output
    assert r.output == "5:3\n"
    r = runner.invoke(cli, ["--n", "5", "--limit", "9"])
    assert r.exit_code == 2
    assert "9 is not in the range 0<=x<=5." in r.output


def test_required_option_still_reports_missing():
    r = CliRunner().invoke(make_cli(required=True), ["--foo", "a"])
    assert r.exit_code == 2
    assert "Missing option '--tag'" in r.output


def test_dependency_names_are_parameter_names_not_flags():
    @click.command()
    @click.option("--foo-bar")
    @click.option(
        "--tag",
        type_from_context=lambda ctx: click.Choice([ctx.params["foo_bar"]]),
        type_depends_on=("foo_bar",),
    )
    def cli(foo_bar, tag):
        click.echo(f"{foo_bar}:{tag}")

    r = CliRunner().invoke(cli, ["--tag", "k", "--foo-bar", "k"])
    assert r.exit_code == 0, r.output
    assert r.output == "k:k\n"


# ------------------------------------------------ resolve_type (public API)


def test_resolve_type_without_callable_returns_static_type():
    opt = click.Option(["--p"], type=int)
    other = click.Option(["--q"])
    cmd = build([opt, other])
    ctx = cmd.make_context("cli", ["--p", "3"])
    assert opt.resolve_type(ctx) is opt.type
    assert other.resolve_type(ctx) is other.type


def test_resolve_type_callable_returning_none_returns_static_type_and_caches():
    calls = []

    def res(ctx):
        calls.append(1)
        return None

    foo = click.Option(["--foo"])
    tag = click.Option(
        ["--tag"], type=click.Choice(["s1", "s2"]), type_from_context=res,
        type_depends_on=("foo",),
    )
    cmd = build([foo, tag])
    ctx = cmd.make_context("cli", ["--foo", "a", "--tag", "s1"])
    assert len(calls) == 1
    assert tag.resolve_type(ctx) is tag.type
    assert tag.resolve_type(ctx) is tag.type
    assert len(calls) == 1


def test_resolve_type_returns_cached_resolved_type_per_context():
    calls = []

    def res(ctx):
        calls.append(1)
        return click.Choice(TAGS[ctx.params["foo"]])

    foo = click.Option(["--foo"])
    tag = click.Option(["--tag"], type_from_context=res, type_depends_on=("foo",))
    cmd = build([foo, tag])
    ctx = cmd.make_context("cli", ["--foo", "a", "--tag", "x1"])
    first = tag.resolve_type(ctx)
    second = tag.resolve_type(ctx)
    assert isinstance(first, click.Choice)
    assert list(first.choices) == ["x1", "x2"]
    assert second is first
    assert len(calls) == 1
    # A different context resolves independently.
    ctx2 = cmd.make_context("cli", ["--foo", "b", "--tag", "y1"])
    other = tag.resolve_type(ctx2)
    assert list(other.choices) == ["y1"]
    assert len(calls) == 2
    assert tag.resolve_type(ctx) is first


def test_empty_exception_message_falls_back_to_str_of_exception():
    class Custom(ValueError):
        def __str__(self):
            return "custom text"

    def res(ctx):
        raise Custom()

    r = CliRunner().invoke(simple(res), ["--v", "1"])
    assert r.exit_code == 2
    assert "Invalid value for '--v': custom text" in r.output
