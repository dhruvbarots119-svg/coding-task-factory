# Export a group's whole command tree, with usage, as one structure

## Use case

A maintainer generating user-facing documentation from `to_info_dict()` gets no usage line. They have to walk the groups themselves and call `get_usage()` on every command. click should walk the tree and return one structure in which every command carries its real usage string, full command path and help.

## Example

```python
@click.group()
def app(): ...

@app.group()
def db(): ...

@db.command()
def migrate():
    """Run migrations."""

tree = click.export_command_tree(app, "app")
tree["commands"][0]["commands"][0]["path"]   # "app db migrate"
tree["commands"][0]["commands"][0]["usage"]  # "Usage: app db migrate [OPTIONS]"
```

```
$ app --dump-command-tree     # JSON on stdout, exit code 0
```

## Requirements

1. **API.** `click.export_command_tree(command, info_name=None, *, include_hidden=False, max_depth=None, fields=("path", "usage", "help", "short_help"))` and `click.command_tree_option` are importable from `click`. `export_command_tree` returns a nested `dict`.

2. **Node contents.** Every node has these keys in this order: `name`, the requested `fields` (in the order given), `deprecated`, `hidden`, `chain`, `params`.
   - `name`: for the root, `info_name`, or the command's own name if `info_name` is `None`. For children, the name returned by `list_commands`, not `command.name`.
   - `path`: the command path of the node, including all ancestors. For a child of a group that has arguments, it includes the parent's usage pieces, for example `g MUST sub`.
   - `usage`: the full usage string, including the `Usage:` prefix.
   - `help`: the command's `help` value as stored, or `None`.
   - `short_help`: the command's short help string, with the default length limit.
   - `deprecated` and `hidden`: the command's own values (`deprecated` stays `bool` or `str`).
   - `chain`: the group's `chain` value; `False` for non-groups.
   - `params`: a list of each parameter's `to_info_dict()` output, in the order of the command's full parameter list, including the automatic help option.

3. **Groups.** Group nodes also have `commands`, a list of child nodes (empty if none), placed after `params`. Children are found only through `list_commands` and `get_command`, and the listing order is preserved. Names for which `get_command` returns `None` are skipped. Non-group nodes never have `commands`.

4. **Contexts.** Each node is built from its own context, created by calling `make_context(name, [], parent=parent_ctx, resilient_parsing=True)` on the command. The root has no parent. Exporting causes no prompts, required-argument errors, no-args-is-help errors, or help/version output or exit. Custom parameter callbacks may be invoked with default values during context creation. Every context created is closed (its `call_on_close` callbacks run) before `export_command_tree` returns, including when a child becomes an error node.

5. **Validation.** Both checks run before any traversal.
   - `fields` may contain only `path`, `usage`, `help` and `short_help`; it may be empty. Otherwise `ValueError("Unknown field 'X'. Valid fields: path, usage, help, short_help.")` is raised, naming the first offending entry.
   - A negative `max_depth` raises `ValueError("max_depth must be non-negative.")`.

6. **Depth.** The root is at depth 0. A group at depth `max_depth` gets `truncated: True` and no `commands`. Groups at lower depth have no `truncated` key. `max_depth=None` means unlimited.

7. **Hidden commands.** A hidden child is omitted along with its whole subtree, unless `include_hidden=True`, in which case it is exported with `hidden: True`. The root is always exported, whatever its own `hidden` value.

8. **Cycles.** A child whose command object (by identity) is already one of its ancestors, the root included, is emitted once with its normal fields plus `cycle: True` and no `commands`. The same command appearing in separate branches or as siblings is exported in full each time. The hidden check comes before the cycle check.

9. **Error isolation.**
   - If `get_command`, context creation or building a child's node raises an `Exception`, that child becomes `{"name": <listed name>, "error": "<ExceptionClassName>: <message>"}`. Its siblings are still exported.
   - If `list_commands` fails on a group, that group's node becomes an error node in the same way.
   - Exceptions at the root propagate unchanged.
   - `BaseException`s that are not `Exception`s (such as `KeyboardInterrupt` and `SystemExit`) always propagate.

10. **`command_tree_option(*param_decls, include_hidden=False, max_depth=None, **kwargs)`.** A decorator, like `option()`, that adds an option named `--dump-command-tree` by default. It is a flag that is eager, hidden from help, and not passed to the command callback. Its help text is "Print the command tree as JSON and exit." Extra `kwargs` are passed to `option()` and may override these defaults (for example `hidden=False`). Explicit `param_decls` replace the default name.

11. **Dump behaviour.** When the flag is given (and parsing is not resilient), the command carrying the option is exported using its info name, the option's `include_hidden` and `max_depth`, and the default `fields`. The result is written once with `echo` as `json.dumps(tree, indent=2, default=str)`, then the process exits with code 0. Because the option is eager, this works even when required arguments or options are missing, and no other parameter's callback or prompt runs.

12. **Unchanged behaviour.** For any command that uses neither new name, `to_info_dict()` output (for contexts, commands and parameters), help pages, usage lines, error messages and exit codes are identical to before. Nothing else in `click`'s public surface changes. Importing `click` must not import any new top-level module such as `json`; `json` is imported only when the dump runs.
