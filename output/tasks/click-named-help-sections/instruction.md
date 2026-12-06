# Named help sections for options and arguments (`help_section`)

## Use case

A command with many options and arguments wants its help page split into titled sections such as "Network" and "Output", like argparse's `add_argument_group`. A root group should also be able to fix the section order and rename the default sections once for the whole command tree.

```python
@click.group(context_settings={
    "help_section_order": ("Network", "Output"),
    "help_section_titles": {"Options": "General"},
})
def cli(): ...

@cli.command()
@click.option("--host", help_section="Network", help="Server host.")
@click.option("--port", help_section="Network", help="Server port.")
@click.option("--format", help_section="Output", help="Output format.")
@click.option("-v", "--verbose", is_flag=True, help="More output.")
@click.argument("name", help="Target name.")
def run(...): ...
```

Help for `run` shows "Positional arguments", then "General" (the renamed default options section), then "Network", then "Output". It shows no "Options" heading.

## Requirements

1. **`help_section` keyword.** `Parameter`, and so `Option` and `Argument`, accepts `help_section` (`str` or `None`, default `None`).
   - The title is stripped of surrounding whitespace.
   - A non-`str`, non-`None` value (including `bool`) raises `TypeError("'help_section' must be a string.")`.
   - An empty or whitespace-only title raises `ValueError("'help_section' cannot be empty.")`.
   - Both are raised at construction.

2. **Default sections.** A parameter without `help_section` goes in its default section: "Options" for options and "Positional arguments" for arguments. The automatic help option always stays in the default options section, even if that section is renamed.

3. **`Command.get_help_sections(ctx)`.** This new method returns an ordered `list` of `(title, rows)` pairs.
   - Each row is the `(left, description)` tuple from the parameter's `get_help_record(ctx)`.
   - Rows within a section follow `get_params(ctx)` order. An option and an argument sharing a title are interleaved in that order.
   - A parameter whose `get_help_record` returns `None` (hidden) adds no row.
   - A section with no rows is omitted. The exception is the default options section, which always appears because it holds `--help`.
   - Arguments without `help_section` keep today's rule. They produce rows only if at least one of them has help, and then all of them get rows, with empty descriptions where undocumented. Arguments with an explicit `help_section` always get rows, and they do not count towards this rule.

4. **Context settings.** `Context` accepts `help_section_order` (a tuple of titles) and `help_section_titles` (a mapping of title to new title), both default `None`. Both also work through `context_settings`.
   - A child context inherits each setting from its parent unless it supplies its own value.
   - A supplied value replaces the inherited one entirely, with no merging. Each setting is handled on its own.
   - An override applies to that command's own children as well, but not to its siblings or parents.
   - Settings never change the command or leak between contexts.

5. **Validation of `help_section_order`**, at `Context` construction (also when the value comes from `context_settings`).
   - A non-`str` entry raises `TypeError("'help_section_order' entries must be strings.")`.
   - A repeated title raises `ValueError("Duplicate title {title!r} in 'help_section_order'.")`, for example `Duplicate title 'Network' in 'help_section_order'.`
   - Entries are matched exactly against section titles (after stripping of `help_section`, and after renaming). They are not stripped or case-folded.
   - Entries that match no section are ignored.

6. **Renaming.** `help_section_titles` is applied to every section title, including the two defaults, before ordering and merging.
   - Keys that match no section are ignored.
   - If a renamed title equals another section's title, the sections merge into one. Merged rows keep `get_params(ctx)` order.
   - `help_section_order` refers to the renamed titles.
   - The default options section is the one that always appears. If it is renamed or merged into another section, the resulting section still always appears.

7. **Section order.** The returned and rendered order is resolved in this sequence:
   1. Default sections not listed in `help_section_order` come first, in today's page order: "Positional arguments", then "Options".
   2. Sections named in `help_section_order` follow, in the listed order. Default sections that are listed take their listed position here.
   3. All remaining sections follow, in order of first appearance in `get_params(ctx)`.

   Only sections that exist (after omission and merging) take part.

8. **Rendering.** The help page shows the sections from `get_help_sections`, after the help text and before the epilog.
   - Each section has a heading `Title:` and indented rows. Sections are separated by a blank line as today.
   - A `Group`'s "Commands" section still follows all parameter sections.
   - `format_arguments` and `format_options` together render each section from `get_help_sections` exactly once, in the returned order, when called in that order (`format_arguments` first). For example, `format_arguments` writes the sections before the default options section, and `format_options` writes the default options section and everything after it.
   - The first column width is measured once over the rows of all sections on the page, whichever method writes them, and the existing `col_max` cap still applies. Descriptions therefore start at the same column in every section.
   - Description wrapping is unchanged.

   Example for a command with `--host` (section "Network"), `-v/--verbose`, and a documented argument `name`:

   ```
   Usage: run [OPTIONS] NAME

   Positional arguments:
     NAME           Target name.

   Options:
     -v, --verbose  More output.
     --help         Show this message and exit.

   Network:
     --host TEXT    Server host.
   ```

9. **Introspection.** `Parameter.to_info_dict()` gains the key `"help_section"`, holding the stripped title, only when the parameter's `help_section` is not `None`. Otherwise the key is absent. No other key changes.

10. **Unchanged behaviour.**
    - Usage lines, the "Commands" section, shell completion, error messages, exit codes, and how parameter values are resolved are unchanged.
    - A program that never passes `help_section`, `help_section_order` or `help_section_titles` renders byte-identical help, including "Positional arguments" before "Options", and produces the same `to_info_dict` output as today.
