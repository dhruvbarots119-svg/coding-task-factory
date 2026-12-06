import io
import json

import pytest

import click
from click.testing import CliRunner


def _boom(exc, reporter=None, name="cli", **kw):
    settings = {}
    if reporter is not None:
        settings["error_reporter"] = reporter

    @click.command(name, context_settings=settings, **kw)
    def cli():
        raise exc

    return cli


def _path_cli(reporter=None):
    settings = {}
    if reporter is not None:
        settings["error_reporter"] = reporter

    @click.command(context_settings=settings)
    @click.argument("path")
    def cli(path):
        pass

    return cli


def _json_lines(text):
    return [json.loads(line) for line in text.splitlines() if line.strip()]


# ---------------------------------------------------------------- 1. class


def test_constructor_defaults_and_attributes():
    r = click.ErrorReporter()
    assert (r.mode, r.label_fg, r.message_fg) == ("plain", "red", "red")
    r2 = click.ErrorReporter("json", label_fg="green", message_fg="blue")
    assert (r2.mode, r2.label_fg, r2.message_fg) == ("json", "green", "blue")
    assert click.ErrorReporter("styled").mode == "styled"


@pytest.mark.parametrize("bad", ["xml", "", "PLAIN", None])
def test_invalid_mode_message(bad):
    with pytest.raises(ValueError) as ei:
        click.ErrorReporter(bad)
    assert str(ei.value) == (
        f"Invalid mode {bad!r}; expected 'plain', 'styled' or 'json'."
    )


# ---------------------------------------------------------------- 3. map


def test_map_returns_reporter_and_validates_type():
    r = click.ErrorReporter()
    assert r.map(ValueError) is r
    assert r.map(KeyError, lambda e, c: "x", exit_code=3).map(OSError) is r
    for bad in ("ValueError", ValueError("x"), 3, None):
        with pytest.raises(TypeError):
            r.map(bad)


# ---------------------------------------------------------------- example


def test_spec_example_end_to_end():
    reporter = (
        click.ErrorReporter("styled")
        .map(
            FileNotFoundError,
            lambda exc, ctx: f"missing file: {exc.filename}",
            exit_code=66,
        )
        .map(click.UsageError, exit_code=64)
    )

    @click.command(context_settings={"error_reporter": reporter})
    @click.argument("path")
    def cli(path):
        raise FileNotFoundError(2, "No such file", path)

    runner = CliRunner()
    res = runner.invoke(cli, ["data.csv"])
    assert res.exit_code == 66
    assert isinstance(res.exception, SystemExit)
    assert res.stderr == "Error: missing file: data.csv\n"
    assert "Traceback" not in res.output

    res = runner.invoke(cli, [])
    assert res.exit_code == 64
    lines = res.stderr.splitlines()
    assert lines[0] == "Usage: cli [OPTIONS] PATH"
    assert lines[1] == "Try 'cli --help' for help."
    assert lines[-1] == "Error: Missing argument 'PATH'."


# ---------------------------------------------------------------- 2. config


def test_context_setting_default_constructor_and_inheritance():
    cmd = click.Command("c")
    assert click.Context(cmd).error_reporter is None
    r1, r2 = click.ErrorReporter(), click.ErrorReporter("json")
    parent = click.Context(cmd, error_reporter=r1)
    assert parent.error_reporter is r1
    assert click.Context(cmd, parent=parent).error_reporter is r1
    assert click.Context(cmd, parent=parent, error_reporter=r2).error_reporter is r2


def test_main_and_invoke_extra_kwarg(capsys):
    r = click.ErrorReporter().map(ValueError, exit_code=9)
    cli = _boom(ValueError("kw"))
    with pytest.raises(SystemExit) as ei:
        cli.main([], error_reporter=r)
    assert ei.value.code == 9
    assert capsys.readouterr().err == "Error: kw\n"

    res = CliRunner().invoke(cli, [], error_reporter=r)
    assert res.exit_code == 9
    assert res.stderr == "Error: kw\n"


def test_child_inherits_and_own_replaces_without_combining():
    parent_r = click.ErrorReporter().map(ValueError, lambda e, c: "parent", exit_code=11)
    child_r = click.ErrorReporter().map(KeyError, lambda e, c: "child-key")
    seen = {}

    @click.group(context_settings={"error_reporter": parent_r})
    def cli():
        pass

    @cli.command()
    @click.pass_context
    def inherits(ctx):
        seen["i"] = ctx.error_reporter
        raise ValueError("a")

    @cli.command(context_settings={"error_reporter": child_r})
    @click.pass_context
    def own(ctx):
        seen["o"] = ctx.error_reporter
        raise ValueError("b")

    runner = CliRunner()
    res = runner.invoke(cli, ["inherits"])
    assert seen["i"] is parent_r
    assert (res.exit_code, res.stderr) == (11, "Error: parent\n")

    res = runner.invoke(cli, ["own"])
    assert seen["o"] is child_r
    # child's reporter fully replaces the parent's: ValueError is unmapped
    assert isinstance(res.exception, ValueError)
    assert res.exit_code == 1


# ---------------------------------------------------------------- merged_with


def test_merged_with_order_attributes_and_no_mutation():
    parent = (
        click.ErrorReporter("styled", label_fg="blue", message_fg="green")
        .map(ValueError, lambda e, c: "parent-v", exit_code=10)
        .map(OSError, lambda e, c: "parent-o", exit_code=11)
    )
    child = click.ErrorReporter("json", label_fg="cyan").map(
        ValueError, lambda e, c: "child-v", exit_code=20
    )
    m = child.merged_with(parent)
    assert m is not child and m is not parent
    assert (m.mode, m.label_fg, m.message_fg) == ("json", "cyan", "red")

    buf = io.StringIO()
    assert m.report(ValueError("x"), file=buf) == 20
    assert json.loads(buf.getvalue())["message"] == "child-v"
    buf = io.StringIO()
    assert m.report(OSError("y"), file=buf) == 11
    assert json.loads(buf.getvalue())["message"] == "parent-o"

    # parent untouched
    buf = io.StringIO()
    assert parent.report(ValueError("x"), file=buf) == 10
    assert parent.mode == "styled"

    # later mutation of the merged reporter does not touch the inputs
    m.map(KeyError)
    for r in (child, parent):
        res = CliRunner().invoke(_boom(KeyError("k"), r), [])
        assert isinstance(res.exception, KeyError)


def test_merged_same_type_own_first_then_fallback_when_none():
    parent = click.ErrorReporter().map(ValueError, lambda e, c: "from parent", exit_code=5)
    child = click.ErrorReporter().map(ValueError, lambda e, c: None, exit_code=6)
    m = child.merged_with(parent)
    res = CliRunner().invoke(_boom(ValueError("v"), m), [])
    assert res.exit_code == 5
    assert res.stderr == "Error: from parent\n"


# ---------------------------------------------------------------- lookup


def test_mro_most_specific_first_regardless_of_registration_order():
    r = (
        click.ErrorReporter()
        .map(Exception, lambda e, c: "generic", exit_code=2)
        .map(ValueError, lambda e, c: "specific", exit_code=3)
    )
    res = CliRunner().invoke(_boom(ValueError("v"), r), [])
    assert (res.exit_code, res.stderr) == (3, "Error: specific\n")
    res = CliRunner().invoke(_boom(KeyError("k"), r), [])
    assert (res.exit_code, res.stderr) == (2, "Error: generic\n")


def test_handler_returning_none_falls_through_with_next_exit_code():
    r = (
        click.ErrorReporter()
        .map(ValueError, lambda e, c: None, exit_code=3)
        .map(Exception, lambda e, c: "caught", exit_code=4)
    )
    res = CliRunner().invoke(_boom(ValueError("v"), r), [])
    assert (res.exit_code, res.stderr) == (4, "Error: caught\n")


def test_all_handlers_none_is_unmapped_and_propagates():
    r = click.ErrorReporter().map(ValueError, lambda e, c: None, exit_code=3)
    res = CliRunner().invoke(_boom(ValueError("v"), r), [])
    assert isinstance(res.exception, ValueError)
    assert res.exit_code == 1
    assert "Error:" not in res.output


def test_registering_same_type_replaces_entry():
    r = (
        click.ErrorReporter()
        .map(ValueError, lambda e, c: "first", exit_code=3)
        .map(ValueError, lambda e, c: "second")
    )
    res = CliRunner().invoke(_boom(ValueError("v"), r), [])
    assert (res.exit_code, res.stderr) == (1, "Error: second\n")


def test_entry_without_handler_uses_default_message_and_exit_code_one():
    r = click.ErrorReporter().map(KeyError)
    res = CliRunner().invoke(_boom(KeyError("k"), r), [])
    assert res.exit_code == 1
    assert res.stderr == f"Error: {KeyError('k')}\n"


def test_click_exception_hierarchy_exit_codes_and_unmapped_default():
    class MyErr(click.ClickException):
        exit_code = 5

    r = (
        click.ErrorReporter()
        .map(click.UsageError, exit_code=64)
        .map(click.BadParameter, exit_code=65)
    )

    @click.command(context_settings={"error_reporter": r})
    @click.option("--n", type=int)
    @click.option("--flag", is_flag=True)
    @click.argument("a")
    def cli(n, flag, a):
        if flag:
            raise MyErr("boom")

    runner = CliRunner()
    assert runner.invoke(cli, []).exit_code == 65  # MissingParameter
    assert runner.invoke(cli, ["--n", "x", "a"]).exit_code == 65
    assert runner.invoke(cli, ["--zzz", "a"]).exit_code == 64  # NoSuchOption
    res = runner.invoke(cli, ["--flag", "a"])  # unmapped ClickException
    assert (res.exit_code, res.stderr) == (5, "Error: boom\n")


def test_click_exception_mapped_without_exit_code_keeps_exc_exit_code():
    r = click.ErrorReporter().map(click.UsageError, lambda e, c: "custom")
    res = CliRunner().invoke(_path_cli(r), [])
    assert res.exit_code == 2
    assert res.stderr.splitlines()[-1] == "Error: custom"
    assert "Try 'cli --help' for help." in res.stderr


# ---------------------------------------------------------------- plain


def test_plain_mode_unmapped_click_error_identical_to_today():
    runner = CliRunner()
    base = runner.invoke(_path_cli(), [])
    res = runner.invoke(_path_cli(click.ErrorReporter()), [])
    assert res.exit_code == base.exit_code == 2
    assert res.stderr == base.stderr
    assert res.stderr.endswith("Error: Missing argument 'PATH'.\n")


def test_plain_notes_are_indented_after_error_line():
    exc = ValueError("bad")
    exc.__notes__ = ["first note", "second note"]
    r = click.ErrorReporter().map(ValueError)
    res = CliRunner().invoke(_boom(exc, r), [])
    assert res.stderr == "Error: bad\n    first note\n    second note\n"


def test_notes_on_usage_error_come_after_error_line():
    exc = click.UsageError("oops")
    exc.__notes__ = ["see docs"]

    @click.command(context_settings={"error_reporter": click.ErrorReporter()})
    def cli():
        raise exc

    res = CliRunner().invoke(cli, [])
    lines = res.stderr.splitlines()
    assert lines[-2:] == ["Error: oops", "    see docs"]
    assert res.exit_code == 2


# ---------------------------------------------------------------- styled


def test_styled_layout_equals_plain_and_colors_only_label_and_message():
    r_styled = click.ErrorReporter("styled", label_fg="green", message_fg="blue")
    r_plain = click.ErrorReporter("plain")
    runner = CliRunner()
    styled = runner.invoke(_path_cli(r_styled), [], color=True)
    plain = runner.invoke(_path_cli(r_plain), [])
    assert click.unstyle(styled.stderr) == plain.stderr
    assert "\x1b[1m" in styled.stderr  # bold label
    assert "\x1b[32m" in styled.stderr  # label_fg
    assert "\x1b[34m" in styled.stderr  # message_fg
    first = styled.stderr.splitlines()[0]
    assert "\x1b" not in first
    hint = [line for line in styled.stderr.splitlines() if line.startswith("Try")]
    assert hint and "\x1b" not in hint[0]
    assert styled.exit_code == 2


def test_styled_notes_unstyled_and_stripped_when_not_tty():
    exc = ValueError("bad")
    exc.__notes__ = ["note"]
    r = click.ErrorReporter("styled").map(ValueError)
    runner = CliRunner()
    res = runner.invoke(_boom(exc, r), [], color=True)
    assert click.unstyle(res.stderr) == "Error: bad\n    note\n"
    assert res.stderr.splitlines()[-1] == "    note"
    res = runner.invoke(_boom(exc, r), [])
    assert res.stderr == "Error: bad\n    note\n"


def test_styled_follows_ctx_color_false_over_runner_color():
    r = click.ErrorReporter("styled").map(ValueError)
    cli = _boom(ValueError("bad"), r)

    @click.command(context_settings={"error_reporter": r, "color": False})
    def cli2():
        raise ValueError("bad")

    res = CliRunner().invoke(cli2, [], color=True)
    assert res.stderr == "Error: bad\n"
    res = CliRunner().invoke(cli, [], color=True)
    assert "\x1b[" in res.stderr
    assert click.unstyle(res.stderr) == "Error: bad\n"


# ---------------------------------------------------------------- json


def test_json_mode_missing_argument_exact_format():
    r = click.ErrorReporter("json")
    res = CliRunner().invoke(_path_cli(r), [])
    assert res.exit_code == 2
    expected = {
        "type": "MissingParameter",
        "message": "Missing argument 'PATH'.",
        "exit_code": 2,
        "param": "path",
        "command_path": "cli",
        "notes": [],
    }
    assert res.stderr == json.dumps(expected) + "\n"
    assert list(json.loads(res.stderr)) == list(expected)
    assert "Usage" not in res.stderr and "Try" not in res.stderr


def test_json_mode_mapped_non_click_with_notes_and_final_exit_code():
    exc = ValueError("v")
    exc.__notes__ = ["n1", "n2"]
    r = click.ErrorReporter("json").map(ValueError, lambda e, c: "café", exit_code=5)
    res = CliRunner().invoke(_boom(exc, r), [], color=True)
    assert res.exit_code == 5
    expected = {
        "type": "ValueError",
        "message": "café",
        "exit_code": 5,
        "param": None,
        "command_path": "cli",
        "notes": ["n1", "n2"],
    }
    assert res.stderr == json.dumps(expected) + "\n"
    assert "\\u00e9" in res.stderr
    assert "\x1b" not in res.stderr


def test_json_mode_bad_parameter_from_envvar_and_command_path():
    r = click.ErrorReporter("json")

    @click.group(context_settings={"error_reporter": r})
    def cli():
        pass

    @cli.command()
    @click.option("--n", type=int, envvar="N_VAL")
    def sub(n):
        pass

    res = CliRunner().invoke(cli, ["sub"], env={"N_VAL": "abc"})
    (d,) = _json_lines(res.stderr)
    assert d["type"] == "BadParameter"
    assert d["param"] == "n"
    assert d["command_path"] == "cli sub"
    assert d["exit_code"] == 2 == res.exit_code
    assert "is not a valid integer" in d["message"]


# ---------------------------------------------------------------- handler failure


def test_handler_failure_reports_default_message_note_and_stops_lookup():
    def bad(exc, ctx):
        raise RuntimeError("bad")

    r = (
        click.ErrorReporter()
        .map(ValueError, bad, exit_code=7)
        .map(Exception, lambda e, c: "fallback", exit_code=8)
    )
    exc = ValueError("orig")
    exc.__notes__ = ["n1"]
    res = CliRunner().invoke(_boom(exc, r), [])
    assert res.exit_code == 7
    assert res.stderr == (
        "Error: orig\n    n1\n    Error handler failed: RuntimeError('bad')\n"
    )


def test_handler_failure_on_click_exception_and_json_note():
    def bad(exc, ctx):
        raise KeyError("k")

    r = click.ErrorReporter("json").map(click.UsageError, bad)
    res = CliRunner().invoke(_path_cli(r), [])
    (d,) = _json_lines(res.stderr)
    assert res.exit_code == 2 == d["exit_code"]
    assert d["message"] == "Missing argument 'PATH'."
    assert d["notes"] == ["Error handler failed: KeyError('k')"]


def test_report_twice_does_not_leak_state_into_exception():
    def bad(exc, ctx):
        raise RuntimeError("bad")

    r = click.ErrorReporter().map(ValueError, bad, exit_code=7)
    exc = ValueError("orig")
    outs = []
    for _ in range(2):
        buf = io.StringIO()
        assert r.report(exc, file=buf) == 7
        outs.append(buf.getvalue())
    assert outs[0] == outs[1]
    assert getattr(exc, "__notes__", []) == []
    assert str(exc) == "orig"


# ---------------------------------------------------------------- report()


def test_report_direct_without_context_returns_exit_code():
    r = click.ErrorReporter().map(click.UsageError, exit_code=64)
    buf = io.StringIO()
    exc = click.UsageError("bad")
    assert r.report(exc, file=buf) == 64
    assert buf.getvalue() == "Error: bad\n"
    assert exc.exit_code == 2 and exc.message == "bad"

    buf = io.StringIO()
    assert r.report(click.ClickException("boom"), file=buf) == 1
    assert buf.getvalue() == "Error: boom\n"


def test_report_defaults_to_stderr(capsys):
    r = click.ErrorReporter().map(ValueError)
    assert r.report(ValueError("v")) == 1
    cap = capsys.readouterr()
    assert cap.out == "" and cap.err == "Error: v\n"


def test_report_with_context_shows_usage_and_hint_then_error():
    cmd = click.Command("cli", params=[click.Argument(["x"])])
    ctx = click.Context(cmd, info_name="cli")
    r = click.ErrorReporter().map(click.UsageError, exit_code=64)
    buf = io.StringIO()
    assert r.report(click.UsageError("bad", ctx), ctx, file=buf) == 64
    lines = buf.getvalue().splitlines()
    assert lines[0] == "Usage: cli [OPTIONS] X"
    assert lines[1] == "Try 'cli --help' for help."
    assert lines[-1] == "Error: bad"


def test_report_json_without_context_has_null_command_path():
    r = click.ErrorReporter("json").map(ValueError, exit_code=4)
    buf = io.StringIO()
    assert r.report(ValueError("v"), file=buf) == 4
    assert json.loads(buf.getvalue()) == {
        "type": "ValueError",
        "message": "v",
        "exit_code": 4,
        "param": None,
        "command_path": None,
        "notes": [],
    }
    assert buf.getvalue().count("\n") == 1


def test_report_with_context_non_usage_exceptions_have_no_usage_header():
    cmd = click.Command("cli", params=[click.Argument(["x"])])
    ctx = click.Context(cmd, info_name="cli")
    r = click.ErrorReporter().map(ValueError, exit_code=3)

    buf = io.StringIO()
    assert r.report(ValueError("v"), ctx, file=buf) == 3
    assert buf.getvalue() == "Error: v\n"

    buf = io.StringIO()
    assert r.report(click.ClickException("boom"), ctx, file=buf) == 1
    assert buf.getvalue() == "Error: boom\n"

    jr = click.ErrorReporter("json")
    buf = io.StringIO()
    assert jr.report(click.ClickException("boom"), ctx, file=buf) == 1
    assert json.loads(buf.getvalue())["command_path"] == "cli"
    assert buf.getvalue().count("\n") == 1


def test_non_click_exit_code_attribute_is_ignored():
    class WithCode(Exception):
        exit_code = 7

    # mapped without an exit code -> 1, not the attribute
    r = click.ErrorReporter().map(WithCode)
    res = CliRunner().invoke(_boom(WithCode("w"), r), [])
    assert (res.exit_code, res.stderr) == (1, "Error: w\n")
    buf = io.StringIO()
    assert r.report(WithCode("w"), file=buf) == 1

    # unmapped (handler yields None) -> propagates unchanged
    r2 = click.ErrorReporter().map(WithCode, lambda e, c: None)
    res = CliRunner().invoke(_boom(WithCode("w"), r2), [])
    assert isinstance(res.exception, WithCode)
    assert res.exit_code == 1
    assert "Error:" not in res.output

    # reporter present but other type mapped
    r3 = click.ErrorReporter().map(KeyError, exit_code=9)
    res = CliRunner().invoke(_boom(WithCode("w"), r3), [])
    assert isinstance(res.exception, WithCode)
    assert res.exit_code == 1


# ---------------------------------------------------------------- interception


@pytest.mark.parametrize(
    "exc, code, text",
    [
        (click.Abort(), 1, "Aborted!"),
        (KeyboardInterrupt(), 1, "Aborted!"),
        (EOFError(), 1, "Aborted!"),
        (click.exceptions.Exit(3), 3, None),
    ],
)
def test_never_intercepted_even_with_catch_all_mapping(exc, code, text):
    r = click.ErrorReporter().map(Exception, lambda e, c: "caught", exit_code=9)
    res = CliRunner().invoke(_boom(exc, r), [])
    assert res.exit_code == code
    assert "caught" not in res.output
    if text:
        assert text in res.stderr
    else:
        assert res.stderr == ""
    # sanity: the catch-all does intercept an ordinary exception
    res = CliRunner().invoke(_boom(ValueError("v"), r), [])
    assert (res.exit_code, res.stderr) == (9, "Error: caught\n")


def test_explicitly_mapped_abort_and_eof_not_intercepted():
    r = click.ErrorReporter().map(click.Abort, exit_code=9).map(EOFError, exit_code=9)
    for exc in (click.Abort(), EOFError()):
        res = CliRunner().invoke(_boom(exc, r), [])
        assert res.exit_code == 1
        assert "Aborted!" in res.stderr


def test_standalone_false_prints_nothing_and_propagates(capsys):
    r = click.ErrorReporter("json").map(ValueError, exit_code=9).map(click.UsageError)
    with pytest.raises(ValueError):
        _boom(ValueError("v"), r).main([], standalone_mode=False)
    with pytest.raises(click.UsageError):
        _path_cli(r).main([], standalone_mode=False)
    cap = capsys.readouterr()
    assert cap.out == "" and cap.err == ""


def test_resilient_parsing_never_invokes_reporter():
    calls = []
    r = click.ErrorReporter().map(
        click.UsageError, lambda e, c: calls.append(e) or "x"
    )

    @click.command(context_settings={"error_reporter": r})
    @click.argument("n", type=int)
    def cli(n):
        pass

    ctx = cli.make_context("cli", ["abc"], resilient_parsing=True)
    assert ctx.error_reporter is r
    assert calls == []
    # but a normal run does invoke it
    res = CliRunner().invoke(cli, ["abc"])
    assert len(calls) == 1
    assert res.stderr.splitlines()[-1] == "Error: x"


def test_error_during_type_conversion_non_click_exception_is_reported():
    def conv(value):
        raise RuntimeError("conv " + value)

    r = click.ErrorReporter().map(RuntimeError, exit_code=12)

    @click.command(context_settings={"error_reporter": r})
    @click.argument("a", type=conv)
    def cli(a):
        pass

    res = CliRunner().invoke(cli, ["q"])
    assert (res.exit_code, res.stderr) == (12, "Error: conv q\n")


def test_callback_order_first_processed_failure_is_reported():
    def cb(ctx, param, value):
        raise ValueError(param.name)

    r = click.ErrorReporter().map(ValueError)

    @click.command(context_settings={"error_reporter": r})
    @click.option("--a", callback=cb)
    @click.option("--b", callback=cb)
    def cli(a, b):
        pass

    res = CliRunner().invoke(cli, ["--b", "1", "--a", "1"])
    assert res.stderr == "Error: b\n"
    res = CliRunner().invoke(cli, ["--a", "1", "--b", "1"])
    assert res.stderr == "Error: a\n"


# ---------------------------------------------------------------- which reporter


def test_chained_subcommand_uses_its_own_reporter_and_inherits_otherwise():
    g = click.ErrorReporter().map(ValueError, lambda e, c: "G", exit_code=21)
    a = click.ErrorReporter().map(ValueError, lambda e, c: "A", exit_code=22)

    @click.group(chain=True, context_settings={"error_reporter": g})
    def cli():
        pass

    @cli.command(context_settings={"error_reporter": a})
    def one():
        raise ValueError("x")

    @cli.command()
    def two():
        raise ValueError("y")

    runner = CliRunner()
    res = runner.invoke(cli, ["one"])
    assert (res.exit_code, res.stderr) == (22, "Error: A\n")
    res = runner.invoke(cli, ["two"])
    assert (res.exit_code, res.stderr) == (21, "Error: G\n")


def test_group_parse_errors_use_group_reporter_subcommand_parse_uses_its_own():
    g = click.ErrorReporter().map(click.UsageError, exit_code=64)
    s = click.ErrorReporter().map(click.UsageError, exit_code=65)

    @click.group(context_settings={"error_reporter": g})
    @click.option("--token", required=True)
    def cli(token):
        pass

    @cli.command(context_settings={"error_reporter": s})
    @click.argument("x")
    def sub(x):
        pass

    runner = CliRunner()
    assert runner.invoke(cli, ["sub"]).exit_code == 64  # group's own option missing
    assert runner.invoke(cli, ["--token", "t", "nope"]).exit_code == 64  # resolve
    res = runner.invoke(cli, ["--token", "t", "sub"])  # sub parses its own args
    assert res.exit_code == 65
    assert res.stderr.splitlines()[-1] == "Error: Missing argument 'X'."


def test_handler_receives_innermost_context():
    captured = []
    r = click.ErrorReporter().map(
        ValueError, lambda e, c: captured.append(c) or "m"
    )

    @click.group(context_settings={"error_reporter": r})
    def cli():
        pass

    @cli.command()
    def sub():
        raise ValueError("x")

    res = CliRunner().invoke(cli, ["sub"])
    assert res.stderr == "Error: m\n"
    assert len(captured) == 1
    assert captured[0].info_name == "sub"
    assert captured[0].command_path == "cli sub"


def test_context_without_reporter_behaves_as_today_next_to_one_with_reporter():
    r = click.ErrorReporter().map(ValueError, exit_code=3)

    @click.group()
    def cli():
        pass

    @cli.command("with_r", context_settings={"error_reporter": r})
    def with_r():
        raise ValueError("x")

    @cli.command()
    def without():
        raise ValueError("y")

    runner = CliRunner()
    res = runner.invoke(cli, ["with_r"])
    assert (res.exit_code, res.stderr) == (3, "Error: x\n")
    res = runner.invoke(cli, ["without"])
    assert isinstance(res.exception, ValueError)
    assert res.exit_code == 1


# ---------------------------------------------------------------- exclusions


@pytest.mark.parametrize("mode", ["plain", "styled", "json"])
def test_no_args_is_help_keeps_help_output_and_exit_code(mode):
    r = click.ErrorReporter(mode).map(click.UsageError, exit_code=64)

    @click.group(context_settings={"error_reporter": r})
    def cli():
        pass

    @cli.command()
    def sub():
        pass

    base_cli = click.Group("cli", commands={"sub": click.Command("sub")})
    base = CliRunner().invoke(base_cli, [])
    res = CliRunner().invoke(cli, [])
    assert res.exit_code == base.exit_code == 2
    assert res.output == base.output
    assert "Usage: cli" in res.output
    assert "Error:" not in res.output and '"type"' not in res.output


def test_show_still_works_directly_when_reporter_configured():
    r = click.ErrorReporter("json").map(click.UsageError, exit_code=64)
    exc = click.UsageError("direct")
    buf = io.StringIO()
    exc.show(file=buf)
    assert buf.getvalue() == "Error: direct\n"
    assert r.report(exc, file=io.StringIO()) == 64
    assert exc.exit_code == 2
