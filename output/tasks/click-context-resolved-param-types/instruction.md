# Parameter types resolved from already-parsed parameters (`type_from_context`)

## Use case

A user wants `--tag` to be a `Choice` whose values depend on the parsed values of `--foo` and `--bar`. A static `type` cannot express this, and people currently work around it with callbacks. With this feature, the type is built per invocation from the parsed values. Conversion, error messages, prompts and shell completion then all validate against the right choices.

## Example

```python
TAGS = {"a": ["x1", "x2"], "b": ["y1"]}

def tag_type(ctx):
    return click.Choice(TAGS[ctx.params["foo"]])

@click.command()
@click.option("--foo", type=click.Choice(["a", "b"]))
@click.option("--tag", type_from_context=tag_type, type_depends_on=("foo",))
def cli(foo, tag): ...
```

`cli --foo a --tag x1` succeeds. `cli --foo a --tag y1` fails:

```
Usage: cli [OPTIONS]
Try 'cli --help' for help.

Error: Invalid value for '--tag': 'y1' is not one of 'x1', 'x2'.
```

## Requirements

1. **New arguments.** `Parameter` (and so `Option` and `Argument`) accepts two keyword arguments, both defaulting to `None`:
   - `type_from_context`: a callable that takes the `Context` and returns a `ParamType`, anything `convert_type` accepts, or `None`.
   - `type_depends_on`: a tuple of parameter names.

   Both are stored as attributes of the same name. Calls that do not pass them behave exactly as before.

2. **Validation.** `Command.make_context` validates before any parameter is processed, so even `--help` is affected. It raises `RuntimeError` when:
   - `type_from_context` is set and `type_depends_on` is empty or `None`;
   - a name in `type_depends_on` is not the name of a parameter of the same command (parameters of a parent command do not count);
   - a name in `type_depends_on` is the parameter's own name.

   The help option's reserved name does not count as a declared parameter. Names are parameter names (such as `foo_bar`), not flags (such as `--foo-bar`). Constructing a parameter never raises for these problems. Only parsing does.

3. **Processing order.** The order from `iter_params_for_processing` is adjusted with a stable topological sort:
   - Each dependency is processed before its dependents.
   - Eagerness is still honoured.
   - Parameters the sort does not need to move keep exactly their current relative order.
   - If no parameter uses the feature, the order is identical to today's.

4. **Eagerness.** An eager parameter that depends on a non-eager parameter raises `RuntimeError`. A non-eager parameter may depend on an eager one.

5. **Cycles.** A dependency cycle raises `RuntimeError`. The message names the parameters in the cycle by their parameter names.

6. **Resolution point.** The new public method `Parameter.resolve_type(ctx)` returns the type to use. `Parameter.process_value` calls it after the value has been obtained (from the command line, an environment variable, `default_map`, a default or a prompt) and before type conversion. Without `type_from_context` it returns the static `type`.
   - **Only when a value exists.** In `Parameter.process_value`, `resolve_type` is called only when a value was actually obtained (command line, environment variable, `default_map`, default or prompt). If the parameter has no value (missing/`UNSET` and no default), the callable is not invoked and no conversion with a resolved type happens. This holds under `resilient_parsing` and during shell completion, so an exception such as a custom one raised by the callable does not escape from parsing in that case.
   - **What the callable sees.** `ctx.params` holds exactly what click has stored so far for the parameters already processed. The values are the raw stored ones, not the values later passed to the command callback.
     - A dependency that was provided, or has a default, appears with its stored (converted or default) value.
     - A dependency that is missing, unset, or reset after a failure under `resilient_parsing`, and has no default, appears as click's internal `UNSET` marker. This is not necessarily `None`. Click converts it to `None` only when the command callback is invoked, so callables must not rely on `None`.
     - A parameter with `expose_value=False` is not present.
   - **Resilient parsing.** A parameter whose value failed and was reset to missing (with no default) is still a key in `ctx.params` while later parameters are processed, holding `UNSET`. Once `make_context` returns, such a parameter appears in `ctx.params` as `None`. The same holds for a later parameter whose value was reset to missing, for example because its callable raised `ValueError` or `LookupError`.
   - **Return values.** If the callable returns `None`, the static `type` is used. Any other return value is passed through `convert_type`, so a plain Python type such as `int` works.
   - **Scope.** The resolved type is used for every value source: command line, environment, `default_map`, defaults and prompts. For `multiple` and `nargs`, a scalar type is applied to each element as usual.

7. **Caching and immutability.** The resolved type is cached per context, so the callable runs at most once per parameter per context. `resolve_type` called again on the same context returns the same object. A different context resolves independently. The parameter's own `type` attribute is never modified. The same command object can be invoked repeatedly or concurrently with different values, and each invocation resolves independently. This includes nested commands and repeated invocations of one command in a chain.

8. **Callable errors.** A `ValueError` or `LookupError` (including `KeyError` and `IndexError`) raised by the callable becomes a `BadParameter` for that parameter. Its message is the exception's message, or `str()` of the exception if the message is empty. Any other exception propagates unchanged. Under `resilient_parsing` this `BadParameter` gets no special treatment. The normal rule for failed values applies and resets the value to missing.

9. **Prompts.** `Option.prompt_for_value` validates re-prompted input against the resolved type. Retries do not call the callable again. The prompt text, including any choices suffix, the default display and the metavar, is built from the static `type` exactly as before. Only the validation or conversion of the entered text uses the resolved type.

10. **Shell completion.** `Parameter.shell_complete` uses the resolved type's `shell_complete`, so suggestions reflect the dependencies already typed. Completion falls back to the static `type`, and swallows the exception, in these cases:
    - a dependency is not in `ctx.params`;
    - the callable raises any exception.

    A custom `shell_complete` function passed to the parameter still takes precedence.

11. **Introspection.** `Parameter.to_info_dict` adds a `type_depends_on` key, a list of the declared names, only when `type_depends_on` is non-empty. Otherwise the key is omitted and the output is unchanged. The `type` entry keeps describing the static type.

12. **Unchanged behaviour.**
    - `--help` is eager and processed first. Help pages, usage lines and metavars come from the static `type`, exactly as today.
    - `get_parameter_source` results are unaffected by resolution.
    - Parameters that do not use the feature behave and render exactly as before.
    - Existing error messages are unchanged.
