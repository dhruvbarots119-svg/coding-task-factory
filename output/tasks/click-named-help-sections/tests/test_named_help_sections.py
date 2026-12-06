import re

import click
import pytest
from click.testing import CliRunner


def opt(*decls, **kw):
    return click.Option(list(decls), **kw)


def arg(name, **kw):
    return click.Argument([name], **kw)


def cmd(*params, **kw):
    return click.Command("run", params=list(params), callback=lambda **k: None, **kw)


def make_ctx(command, **ctx_kw):
    return click.Context(command, info_name="run", **ctx_kw)


def sections(command, **ctx_kw):
    ctx = make_ctx(command, **ctx_kw)
    return [(t, [r[0] for r in rows]) for t, rows in command.get_help_sections(ctx)]


def titles(command, **ctx_kw):
    return [t for t, _ in sections(command, **ctx_kw)]


def headings(text):
    return [
        line[:-1]
        for line in text.splitlines()
        if line and not line.startswith(" ") and line.endswith(":")
        and not line.startswith("Usage")
    ]


def col(text, needle):
    for line in text.splitlines():
        if needle in line:
            return line.index(needle)
    raise AssertionError(f"{needle!r} not found in help")


# ---------------------------------------------------------------- 1. keyword


@pytest.mark.parametrize("make", [
    lambda **kw: opt("--a", **kw),
    lambda **kw: arg("a", **kw),
])
def test_help_section_stripped_and_in_info_dict(make):
    assert make(help_section="  Network \t").to_info_dict()["help_section"] == "Network"
    assert "help_section" not in make().to_info_dict()


@pytest.mark.parametrize("make", [
    lambda **kw: opt("--a", **kw),
    lambda **kw: arg("a", **kw),
])
@pytest.mark.parametrize("bad", [5, ["x"], b"x", True])
def test_help_section_non_string_raises_type_error(make, bad):
    with pytest.raises(TypeError) as exc:
        make(help_section=bad)
    assert str(exc.value) == "'help_section' must be a string."


@pytest.mark.parametrize("make", [
    lambda **kw: opt("--a", **kw),
    lambda **kw: arg("a", **kw),
])
@pytest.mark.parametrize("bad", ["", "   ", "\t\n"])
def test_help_section_empty_raises_value_error(make, bad):
    with pytest.raises(ValueError) as exc:
        make(help_section=bad)
    assert str(exc.value) == "'help_section' cannot be empty."


def test_info_dict_only_adds_help_section_key():
    plain = opt("--a", help="x").to_info_dict()
    sectioned = opt("--a", help="x", help_section="S").to_info_dict()
    assert "help_section" not in plain
    assert sectioned == {**plain, "help_section": "S"}


def test_command_info_dict_contains_key_only_for_sectioned_params():
    c = cmd(opt("--a", help_section="S"), arg("n"))
    info = make_ctx(c).to_info_dict()
    params = {p["name"]: p for p in info["command"]["params"]}
    assert params["a"]["help_section"] == "S"
    assert "help_section" not in params["n"]
    assert [name for name, p in params.items() if "help_section" in p] == ["a"]


# ----------------------------------------------------- 2/3. default sections


def test_default_sections_and_row_content():
    a = opt("-v", "--verbose", is_flag=True, help="More.")
    n = arg("name", help="Target.")
    c = cmd(a, n, opt("--host", help_section="Net", help="H."))
    ctx = make_ctx(c)
    result = c.get_help_sections(ctx)
    assert isinstance(result, list)
    assert [t for t, _ in result] == ["Positional arguments", "Options", "Net"]
    d = dict(result)
    assert d["Positional arguments"] == [n.get_help_record(ctx)]
    assert d["Options"] == [a.get_help_record(ctx), c.get_help_option(ctx).get_help_record(ctx)]
    assert d["Net"] == [c.params[2].get_help_record(ctx)]


def test_options_section_always_present_with_only_help_option():
    c = cmd(opt("--host", help_section="Net"))
    s = sections(c)
    assert [t for t, _ in s] == ["Options", "Net"]
    assert dict(s)["Options"] == ["--help"]
    assert titles(cmd(arg("x", help_section="Files"))) == ["Options", "Files"]


def test_help_option_stays_in_renamed_default_section():
    c = cmd(opt("--host", help_section="Net"))
    s = sections(c, help_section_titles={"Options": "General"})
    assert [t for t, _ in s] == ["General", "Net"]
    assert dict(s)["General"] == ["--help"]


def test_hidden_option_adds_no_row_and_empty_section_omitted():
    c = cmd(
        opt("--secret", hidden=True, help_section="Hidden"),
        opt("--shown", help_section="Shown"),
        opt("--secret2", hidden=True),
    )
    s = dict(sections(c))
    assert "Hidden" not in s
    assert s["Shown"] == ["--shown TEXT"]
    assert s["Options"] == ["--help"]


def test_interleaved_option_and_argument_share_a_title():
    c = cmd(
        opt("--a", help_section="S"),
        arg("x", help_section="S"),
        opt("--b", help_section="S"),
    )
    assert dict(sections(c))["S"] == ["--a TEXT", "X", "--b TEXT"]


def test_arguments_without_section_all_get_rows_if_any_has_help():
    c = cmd(arg("a", help="Doc."), arg("b"))
    ctx = make_ctx(c)
    rows = dict(c.get_help_sections(ctx))["Positional arguments"]
    assert [r[0] for r in rows] == ["A", "B"]
    assert [r[1] for r in rows] == ["Doc.", ""]
    # but with a new feature in the same command, nothing else changes
    c2 = cmd(arg("a"), arg("b"), opt("--h", help_section="S"))
    assert titles(c2) == ["Options", "S"]


def test_default_argument_rule_ignores_explicit_section_arguments():
    c = cmd(arg("a"), arg("b", help="Doc.", help_section="Files"))
    s = dict(sections(c))
    assert "Positional arguments" not in s
    assert s["Files"] == ["B"]
    c2 = cmd(arg("a"), arg("b", help_section="Files"))
    s2 = dict(sections(c2))
    assert s2["Files"] == ["B"]
    assert "Positional arguments" not in s2


def test_explicit_section_argument_without_help_still_has_row():
    c = cmd(arg("x", help_section="Files"))
    ctx = make_ctx(c)
    rows = dict(c.get_help_sections(ctx))["Files"]
    assert rows == [("X", "")]


# ------------------------------------------------------------ 4. settings


def test_context_settings_inherited_by_child_context():
    c = cmd(opt("--a", help_section="A"), opt("--b", help_section="B"))
    parent = click.Context(click.Group("root"), info_name="root",
                           help_section_order=("B", "A"),
                           help_section_titles={"Options": "General"})
    child = click.Context(c, info_name="run", parent=parent)
    got = [t for t, _ in c.get_help_sections(child)]
    assert got == ["General", "B", "A"]


def test_child_value_replaces_parent_without_merging():
    c = cmd(opt("--a", help_section="A"), opt("--b", help_section="B"))
    parent = click.Context(click.Group("root"), info_name="root",
                           help_section_order=("B", "A"),
                           help_section_titles={"Options": "General"})
    child = click.Context(c, info_name="run", parent=parent,
                          help_section_titles={"A": "Alpha"})
    got = [t for t, _ in c.get_help_sections(child)]
    # titles replaced (no "General"), order still inherited ("B", "A" -> B, Alpha absent)
    assert got == ["Options", "B", "Alpha"]


def test_nested_override_applies_to_own_children_only():
    @click.group(context_settings={"help_section_order": ("B", "A")})
    def root():
        pass

    @root.group(context_settings={"help_section_order": ("A", "B")})
    def sub():
        pass

    def add(group, name):
        @group.command(name)
        @click.option("--a", help_section="A")
        @click.option("--b", help_section="B")
        def _f(a, b):
            pass

    add(sub, "leaf")
    add(root, "sib")
    r = CliRunner()
    assert headings(r.invoke(root, ["sub", "leaf", "--help"]).output) == ["Options", "A", "B"]
    assert headings(r.invoke(root, ["sib", "--help"]).output) == ["Options", "B", "A"]


def test_root_settings_apply_to_whole_tree_and_root_help():
    @click.group(context_settings={
        "help_section_order": ("Network", "Output"),
        "help_section_titles": {"Options": "General"},
    })
    def cli():
        pass

    @cli.command()
    @click.option("--host", help_section="Network", help="Server host.")
    @click.option("--port", help_section="Network", help="Server port.")
    @click.option("--format", help_section="Output", help="Output format.")
    @click.option("-v", "--verbose", is_flag=True, help="More output.")
    @click.argument("name", help="Target name.")
    def run(host, port, format, verbose, name):
        pass

    r = CliRunner()
    out = r.invoke(cli, ["run", "--help"]).output
    assert headings(out) == ["Positional arguments", "General", "Network", "Output"]
    assert "Options:" not in out
    root_out = r.invoke(cli, ["--help"]).output
    assert headings(root_out) == ["General", "Commands"]


def test_chained_group_subcommand_sees_root_settings():
    @click.group(chain=True, context_settings={"help_section_titles": {"Options": "General"}})
    def cli():
        pass

    @cli.command()
    @click.option("--x", help_section="X")
    def a(x):
        pass

    out = CliRunner().invoke(cli, ["a", "--help"]).output
    assert headings(out) == ["General", "X"]


# ------------------------------------------------------- 5. validation


def test_order_non_string_entry_raises():
    c = cmd()
    with pytest.raises(TypeError) as exc:
        make_ctx(c, help_section_order=("Network", 5))
    assert str(exc.value) == "'help_section_order' entries must be strings."


def test_order_duplicate_entry_raises():
    with pytest.raises(ValueError) as exc:
        make_ctx(cmd(), help_section_order=("Network", "Output", "Network"))
    assert str(exc.value) == "Duplicate title 'Network' in 'help_section_order'."


def test_validation_also_through_context_settings():
    c = cmd(context_settings={"help_section_order": ("A", "A")})
    with pytest.raises(ValueError) as exc:
        c.make_context("run", [])
    assert str(exc.value) == "Duplicate title 'A' in 'help_section_order'."


@pytest.mark.parametrize("order,expected", [
    (("Network",), ["Options", "Network", "Alpha"]),
    ((" Network",), ["Options", "Alpha", "Network"]),
    (("network",), ["Options", "Alpha", "Network"]),
    (("Nope", "Network"), ["Options", "Network", "Alpha"]),
])
def test_order_entries_matched_exactly_unmatched_ignored(order, expected):
    c = cmd(opt("--a", help_section="Alpha"), opt("--n", help_section="Network"))
    assert titles(c, help_section_order=order) == expected


def test_help_section_whitespace_stripped_before_matching_order():
    c = cmd(opt("--a", help_section="Alpha"), opt("--n", help_section="  Network  "))
    assert titles(c, help_section_order=("Network",)) == ["Options", "Network", "Alpha"]


# ----------------------------------------------------- 6. renaming


def test_rename_defaults_and_ignore_unmatched_keys():
    c = cmd(arg("x", help="d"), opt("--a", help_section="A"))
    got = titles(c, help_section_titles={
        "Positional arguments": "Inputs", "Options": "General", "Missing": "Zed"})
    assert got == ["Inputs", "General", "A"]


def test_rename_to_existing_title_merges_in_param_order():
    c = cmd(
        opt("--h", help_section="Network"),
        opt("--f", help_section="Output"),
        opt("--p", help_section="Network"),
    )
    s = sections(c, help_section_titles={"Network": "Output"})
    assert s == [("Options", ["--help"]), ("Output", ["--h TEXT", "--f TEXT", "--p TEXT"])]


def test_merge_into_default_options_section_keeps_param_order():
    c = cmd(opt("--h", help_section="Network"), opt("-v", is_flag=True))
    s = sections(c, help_section_titles={"Network": "Options"})
    assert s == [("Options", ["--h TEXT", "-v", "--help"])]


def test_merge_positional_into_options():
    c = cmd(opt("--o"), arg("name", help="d"))
    s = sections(c, help_section_titles={"Positional arguments": "Options"})
    assert s == [("Options", ["--o TEXT", "NAME", "--help"])]


def test_renamed_options_section_merged_away_still_rendered():
    c = cmd(opt("--h", help_section="Network"))
    s = sections(c, help_section_titles={"Options": "Network"})
    assert s == [("Network", ["--h TEXT", "--help"])]
    c2 = cmd()
    assert sections(c2, help_section_titles={"Options": "General"}) == [("General", ["--help"])]


def test_order_refers_to_renamed_titles():
    c = cmd(opt("--a", help_section="Alpha"), opt("--n", help_section="Network"))
    got = titles(c, help_section_titles={"Network": "Net2"}, help_section_order=("Net2",))
    assert got == ["Options", "Net2", "Alpha"]
    got = titles(c, help_section_titles={"Network": "Net2"}, help_section_order=("Network",))
    assert got == ["Options", "Alpha", "Net2"]


# ----------------------------------------------------- 7. ordering


def test_default_sections_first_then_listed_then_appearance():
    c = cmd(
        arg("x", help="d"),
        opt("--z", help_section="Zeta"),
        opt("--a", help_section="Alpha"),
        opt("--m", help_section="Mid"),
    )
    assert titles(c) == ["Positional arguments", "Options", "Zeta", "Alpha", "Mid"]
    assert titles(c, help_section_order=("Mid",)) == [
        "Positional arguments", "Options", "Mid", "Zeta", "Alpha"]


def test_listed_default_section_takes_listed_position():
    c = cmd(
        arg("x", help="d"),
        opt("--z", help_section="Zeta"),
        opt("--a", help_section="Alpha"),
    )
    assert titles(c, help_section_order=("Zeta", "Options")) == [
        "Positional arguments", "Zeta", "Options", "Alpha"]
    assert titles(c, help_section_order=("Zeta", "Positional arguments")) == [
        "Options", "Zeta", "Positional arguments", "Alpha"]


# ----------------------------------------------------- 8. rendering


def test_exact_rendering_with_sections():
    c = cmd(
        opt("--host", help_section="Network", help="Server host."),
        opt("-v", "--verbose", is_flag=True, help="More output."),
        arg("name", help="Target name."),
    )
    out = CliRunner().invoke(c, ["--help"]).output
    expected = (
        "Usage: run [OPTIONS] NAME\n"
        "\n"
        "Positional arguments:\n"
        "  NAME           Target name.\n"
        "\n"
        "Options:\n"
        "  -v, --verbose  More output.\n"
        "  --help         Show this message and exit.\n"
        "\n"
        "Network:\n"
        "  --host TEXT    Server host.\n"
    )
    assert out == expected


def test_sections_between_help_text_and_epilog_and_before_commands():
    @click.group(help="Top help.", epilog="The epilog.")
    @click.option("--x", help_section="Net", help="X opt.")
    def cli():
        pass

    @cli.command()
    def sub():
        pass

    out = CliRunner().invoke(cli, ["--help"]).output
    assert headings(out) == ["Options", "Net", "Commands"]
    assert out.index("Top help.") < out.index("Net:")
    assert out.index("Commands:") > out.index("Net:")
    assert out.index("The epilog.") > out.index("Commands:")


def test_epilog_follows_sections_on_plain_command():
    c = cmd(opt("--x", help_section="Net", help="X."), help="Intro.", epilog="Bye.")
    out = CliRunner().invoke(c, ["--help"]).output
    assert out.index("Intro.") < out.index("Net:") < out.index("Bye.")


def test_description_column_shared_across_sections():
    c = cmd(
        opt("--a", help_section="Network", help="Alpha text."),
        opt("--longer-option-name", help_section="Output", help="Beta text."),
    )
    out = CliRunner().invoke(c, ["--help"]).output
    cols = {col(out, "Alpha text."), col(out, "Beta text."),
            col(out, "Show this message and exit.")}
    assert len(cols) == 1


def test_description_column_cap_applies_across_sections():
    c = cmd(
        opt("--a", help_section="Network", help="Alpha text."),
        opt("--" + "x" * 40, help_section="Output", help="Beta text."),
    )
    out = CliRunner().invoke(c, ["--help"]).output
    assert col(out, "Alpha text.") == col(out, "Show this message and exit.")
    assert col(out, "Alpha text.") <= 34


def test_usage_line_unchanged_with_sectioned_params():
    c = cmd(opt("--a", help_section="S"), arg("name", help_section="Files", help="d"))
    out = CliRunner().invoke(c, ["--help"]).output
    assert out.startswith("Usage: run [OPTIONS] NAME\n")
    assert headings(out) == ["Options", "S", "Files"]


def test_format_options_and_arguments_render_from_sections():
    c = cmd(opt("--a", help_section="S", help="Aa."), arg("n", help="Nn."))
    ctx = make_ctx(c)
    f = ctx.make_formatter()
    c.format_arguments(ctx, f)
    c.format_options(ctx, f)
    out = f.getvalue()
    assert headings(out) == ["Positional arguments", "Options", "S"]


def test_wrapping_of_long_description_unchanged():
    long = "word " * 40
    c = cmd(opt("--a", help_section="S", help=long.strip()))
    out = CliRunner().invoke(c, ["--help"], terminal_width=60).output
    desc_lines = [l for l in out.splitlines() if "word" in l]
    assert len(desc_lines) > 1
    assert all(len(l) <= 60 for l in desc_lines)


# ------------------------- split rendering with sections before the options one


def _split_render(c, **ctx_kw):
    ctx = make_ctx(c, **ctx_kw)
    f = ctx.make_formatter()
    c.format_arguments(ctx, f)
    c.format_options(ctx, f)
    return f.getvalue()


def test_split_format_calls_render_each_section_once_in_order_listed_before_options():
    c = cmd(
        arg("x", help="Xx."),
        opt("--a", help_section="Net", help="Aa."),
        opt("--b", help_section="Out", help="Bb."),
    )
    out = _split_render(c, help_section_order=("Net", "Options", "Out"))
    assert headings(out) == ["Positional arguments", "Net", "Options", "Out"]
    assert out.count("Aa.") == 1
    assert out.count("Bb.") == 1
    assert out.count("Xx.") == 1
    assert out.count("--help") == 1


def test_split_render_shares_column_across_sections_before_and_after_options():
    c = cmd(
        opt("--a-rather-long-name", help_section="Net", help="Aa text."),
        opt("--b", help_section="Out", help="Bb text."),
    )
    out = _split_render(c, help_section_order=("Net", "Options", "Out"))
    assert headings(out) == ["Net", "Options", "Out"]
    cols = {col(out, "Aa text."), col(out, "Bb text."),
            col(out, "Show this message and exit.")}
    assert len(cols) == 1


def test_full_help_with_options_section_listed_after_custom_section_and_commands_last():
    @click.group(context_settings={
        "help_section_order": ("Net", "General"),
        "help_section_titles": {"Options": "General"},
    })
    @click.option("--a-rather-long-name", help_section="Net", help="Net text.")
    @click.option("--v", help_section="Out", help="Out text.")
    def cli():
        pass

    @cli.command()
    def sub():
        """Sub help."""

    out = CliRunner().invoke(cli, ["--help"]).output
    assert headings(out) == ["Net", "General", "Out", "Commands"]
    assert "Options:" not in out
    assert out.count("Net text.") == 1
    assert out.count("Show this message and exit.") == 1
    assert col(out, "Net text.") == col(out, "Out text.") == col(
        out, "Show this message and exit.")


def test_positional_listed_after_custom_section_renders_in_returned_order():
    c = cmd(
        arg("x", help="Xx."),
        opt("--z", help_section="Zeta", help="Zz."),
    )
    out = CliRunner().invoke(
        c, ["--help"]).output
    assert headings(out) == ["Positional arguments", "Options", "Zeta"]
    ctx = make_ctx(c, help_section_order=("Zeta", "Positional arguments"))
    f = ctx.make_formatter()
    c.format_arguments(ctx, f)
    c.format_options(ctx, f)
    assert headings(f.getvalue()) == ["Options", "Zeta", "Positional arguments"]


@pytest.mark.parametrize("settings", [
    {"help_section_titles": {"Options": "General"}},
    {"help_section_order": ("Options", "Positional arguments")},
])
def test_column_shared_when_only_context_settings_are_used(settings):
    c = cmd(
        opt("--longer-option-name", help="Beta text."),
        arg("n", help="Alpha text."),
        context_settings=settings,
    )
    out = CliRunner().invoke(c, ["--help"]).output
    cols = {col(out, "Alpha text."), col(out, "Beta text."),
            col(out, "Show this message and exit.")}
    assert len(cols) == 1


# ----------------------------------------- interaction with other features


def test_values_from_every_source_unaffected_by_help_section():
    @click.command(context_settings={"default_map": {"port": "9"}})
    @click.option("--host", envvar="HELP_SEC_HOST", help_section="Net", default="dflt")
    @click.option("--port", help_section="Net")
    @click.argument("name", help_section="Files")
    def run(host, port, name):
        click.echo(f"{host}|{port}|{name}")

    r = CliRunner()
    assert r.invoke(run, ["n"]).output == "dflt|9|n\n"
    assert r.invoke(run, ["n"], env={"HELP_SEC_HOST": "envh"}).output == "envh|9|n\n"
    assert r.invoke(run, ["--host", "cli", "--port", "1", "n"]).output == "cli|1|n\n"
    # nothing leaked from the previous invocation
    assert r.invoke(run, ["n"]).output == "dflt|9|n\n"


def test_missing_required_argument_error_unchanged():
    c = cmd(arg("name", help_section="Files"))
    res = CliRunner().invoke(c, [])
    assert res.exit_code == 2
    assert "Missing argument 'NAME'." in res.output


def test_required_and_default_extras_come_from_help_record():
    c = cmd(
        opt("--r", required=True, help_section="S", help="Req."),
        opt("--d", default=3, show_default=True, help_section="S", help="Dee."),
    )
    out = CliRunner().invoke(c, ["--help"]).output
    assert "Req.  [required]" in out
    assert "Dee.  [default: 3]" in out
    ctx = make_ctx(c)
    assert dict(c.get_help_sections(ctx))["S"] == [
        p.get_help_record(ctx) for p in c.params]


def test_get_help_sections_resilient_parsing_and_repeatable():
    c = cmd(arg("x", help_section="Files", required=True), opt("--a", help_section="S"))
    ctx = make_ctx(c, resilient_parsing=True,
                   help_section_order=("S",))
    first = c.get_help_sections(ctx)
    second = c.get_help_sections(ctx)
    assert first == second
    assert [t for t, _ in first] == ["Options", "S", "Files"]


def test_settings_do_not_leak_between_contexts_or_mutate_command():
    c = cmd(opt("--a", help_section="A"), opt("--b", help_section="B"))
    ordered = titles(c, help_section_order=("B", "A"),
                     help_section_titles={"Options": "General"})
    assert ordered == ["General", "B", "A"]
    assert titles(c) == ["Options", "A", "B"]
    assert [p.to_info_dict()["help_section"] for p in c.params] == ["A", "B"]


def test_deprecated_option_in_section_and_no_args_is_help_group():
    @click.group(context_settings={"help_section_titles": {"Options": "General"}})
    @click.option("--old", deprecated=True, help_section="Legacy", help="Old.")
    def cli():
        pass

    @cli.command()
    def sub():
        pass

    out = CliRunner().invoke(cli, []).output  # no_args_is_help
    assert headings(out) == ["General", "Legacy", "Commands"]
    assert "(DEPRECATED)" in out
