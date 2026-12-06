# Customizable error handling: a reusable `ErrorReporter`

## Use case

A developer wants one global place to control how click usage errors and exceptions raised in command callbacks are shown. Today this means wrapping every callback or overriding `show()` on exception classes. With a reporter they can colorize error output, print exception notes, emit machine-readable errors, and choose exit codes per exception type.

## Example

```python
reporter = (
    click.ErrorReporter("styled")
    .map(FileNotFoundError, lambda exc, ctx: f"missing file: {exc.filename}", exit_code=66)
    .map(click.UsageError, exit_code=64)
)

@click.command(context_settings={"error_reporter": reporter})
@click.argument("path")
def cli(path):
    open(path)
```

Running `cli data.csv` when the file does not exist prints the following (colors only on a color-enabled terminal), shows no traceback, and exits with code 66:

```
Error: missing file: data.csv
```

Running `cli` with no argument exits with code 64 and prints:

```
Usage: cli [OPTIONS] PATH
Try 'cli --help' for help.

Error: Missing argument 'PATH'.
```

## Requirements

1. **Public class.** `click.ErrorReporter(mode="plain", *, label_fg="red", message_fg="red")` is exported from `click`.
   - `mode` must be `"plain"`, `"styled"` or `"json"`. Anything else raises `ValueError("Invalid mode {mode!r}; expected 'plain', 'styled' or 'json'.")`.
   - `label_fg` and `message_fg` are color names accepted by `click.style`. They are used only in styled mode.
   - `mode`, `label_fg` and `message_fg` are readable attributes.

2. **Configuration.** The context setting `error_reporter` (default `None`) is accepted wherever context settings are: the `Context` constructor, `context_settings`, and extra keyword arguments to `main`. It is readable as `ctx.error_reporter`.
   - A child context inherits its parent's reporter unless it sets its own. A child's own reporter fully replaces the parent's. Nothing is combined unless `merged_with` is used.
   - `reporter.merged_with(parent)` returns a new reporter with the same mode and colors as `reporter`. Its mappings are `reporter`'s own, followed by `parent`'s as a fallback. Neither input is modified, and later changes to the result do not affect them.

3. **Mapping.** `map(exc_type, handler=None, exit_code=None)` registers an entry and returns the reporter, so calls chain.
   - `exc_type` must be an exception class, otherwise `TypeError`.
   - `handler(exc, ctx)` returns a message string, or `None` to fall through to the next match.
   - Registering the same type again on the same reporter replaces the earlier entry.
   - An entry without a handler always matches and uses the default message. The default message is `format_message()` for a `ClickException` and `str(exc)` otherwise.

4. **Lookup.** Entries are tried in the order of the exception's MRO, so the most specific registered type comes first.
   - For the same type, the reporter's own entry comes before a fallback entry added by `merged_with`.
   - The first entry that yields a message wins. If every handler returns `None`, the error is unmapped.
   - The winning entry's `exit_code` is the exit code. If it is `None`, the exit code is `exc.exit_code` for a `ClickException` and `1` otherwise. A non-click exception's own `exit_code` attribute is ignored.
   - For an unmapped `ClickException`, the default message and `exc.exit_code` are used.
   - While one error is handled, each matching handler is called at most once, with the exception and the innermost context. A handler that returns a message is never called again for the same error.

5. **Which reporter.** The reporter is the one on the innermost context that was entered when the error was raised. That context is also what handlers receive.
   - A chained subcommand's error uses that subcommand's reporter.
   - An error raised while a group parses its own arguments, or resolves a subcommand, uses the group's reporter.
   - A subcommand context counts while it parses its own arguments.
   - If no context exists, or the context has no reporter, behavior is exactly as today.

6. **Interception rules.**
   - A non-`ClickException` raised during a command run (parsing, callbacks, type conversion) and mapped per requirement 4 is reported, with no traceback. The process exits with the mapped exit code, or `1`. An unmapped one propagates unchanged.
   - `Abort`, `Exit`, `KeyboardInterrupt`, `EOFError` and anything that is not an `Exception` are never intercepted, even if mapped.
   - With `standalone_mode=False`, nothing is printed and the original exception propagates exactly as today, mapped or not.
   - During `resilient_parsing` the reporter is never invoked and behavior is as today.

7. **`report`.** `report(exc, ctx=None, file=None) -> int` writes the report and returns the final exit code. `file` defaults to standard error.
   - In standalone mode it replaces `show()` for every `ClickException`, including `UsageError`, `BadParameter` and `MissingParameter`, and for mapped non-click exceptions. The process exits with the returned code.
   - The exception is not modified, so reporting it again gives the same output.
   - `NoArgsIsHelpError` is excluded. It keeps its current help output and exit code.

8. **Plain mode.** The output is today's output.
   - For a `UsageError` with a context, the usage line, the `Try '<command> --help' for help.` hint and an empty line come first, exactly as today.
   - The message line is `Error: {message}`.
   - `__notes__` entries follow in order, one per line, each indented four spaces.
   - Other exceptions, and a `UsageError` without a context, print only the `Error:` line and notes.

9. **Styled mode.** The layout and text are identical to plain mode once ANSI codes are removed.
   - The `Error:` label is styled with `label_fg` and bold. The message is styled with `message_fg`.
   - The usage line, hint and notes are unstyled.
   - Color follows `ctx.color`, falling back to today's behavior when there is no context. ANSI codes are stripped when the stream is not a terminal.

10. **JSON mode.** One line is written per error, produced by `json.dumps` with default settings, followed by a newline. The keys are in this order:
    - `type`: the exception class name.
    - `message`: the reported message, with no `Error:` prefix.
    - `exit_code`: the final exit code.
    - `param`: the parameter name for a `BadParameter` or `MissingParameter` that has one, otherwise `null`.
    - `command_path`: `ctx.command_path`, or `null` without a context.
    - `notes`: a list of strings, empty if none.

    There is no usage line, no hint, and no styling.

11. **Handler failure.** If a handler raises an `Exception`, lookup stops.
    - The default message is reported. The failed entry's exit code rules still apply.
    - The note `Error handler failed: {handler_exception!r}` is appended after the exception's own notes. It appears in all modes.

12. **Unchanged behavior.** Without a configured reporter, all output, exit codes, exception propagation, `to_info_dict` results, help pages and messages are byte-for-byte identical to today. `show()` on exceptions keeps working when called directly.

13. **Light imports.** Importing `click` must stay light.
    - The `json` module must not be imported when `click` is imported. It may only be imported lazily, when a JSON report is written.
    - Importing `click` must not import any standard-library module that it does not already import today.
