# Configurable parameter processing order (`param_order`, `process_after`)

## Use case

A command with many options can have parameters whose callbacks, prompts or dynamic defaults read earlier values from `ctx.params`. Click processes parameters in the order they appear on the command line, so those values can be missing or unpredictable. Authors need a supported, opt-in way to fix the processing order (issue #730).

## Example

```python
@click.command(context_settings={"param_order": "dependency"})
@click.option("--user", prompt=True)
@click.option("--home", prompt=True, process_after=("user",),
              callback=lambda ctx, p, v: v or f"/home/{ctx.params['user']}")
def cli(user, home): ...
```

`mycmd --home /x` still prompts for `--user` before `--home` is handled.

## Requirements

1. **Context setting.** `Context` accepts a new keyword `param_order`, also accepted through `context_settings`. Allowed values are `"invocation"` (default), `"declaration"` and `"dependency"`.
   - A child context inherits the parent's value unless it passes its own.
   - Any other value raises `ValueError` when the context is created.
   - The value is available as the attribute `ctx.param_order`.

2. **Parameter keyword.** `Parameter` (and so `Option`, `Argument`, and the `@option`/`@argument` decorators) accepts `process_after`: a tuple of parameter names (as in `Parameter.name`) that must be processed before this parameter.
   - It is stored as `param.process_after`, an empty tuple when unset.
   - Any non-tuple value, including a single string, raises `TypeError`.

3. **Invocation mode.** With `"invocation"`, the processing order is exactly today's behaviour. `process_after` does not affect the order, but it is still validated (req. 7).

4. **Eager boundary.** In every mode, eager parameters are processed before non-eager ones. The ordering rules below apply separately within each of the two groups.

5. **Declaration mode.** Within each group, parameters are processed in the order they appear in the command's full parameter list. The automatic help option is last in its group. `process_after` is ignored.

6. **Dependency mode.** Start from the declaration order of req. 5, then apply the `process_after` edges as a stable topological sort. A parameter moves only as far as needed for its dependencies to precede it. Edges to a parameter with `expose_value=False` are allowed and honoured. Edges that point into the other group do not affect the sort, because the eager boundary already orders them.

   Walk the group in declaration order:
   - A parameter whose dependencies are not all placed yet is deferred.
   - Otherwise it is placed.
   - After each placement, deferred parameters whose dependencies are now all placed are released, in declaration order. Each is placed immediately, and its own placement may release further parameters in the same way. Only then does the walk continue.
   - Dependencies are never pulled earlier than their declaration position.

   Example: `[a(after c), b, c, d]` gives `b, c, a, d`.

7. **Validation at command construction.** When a `Command` (or subclass, such as `Group`) is created, each `process_after` is checked, in every mode:
   - A name that matches no parameter of the command raises `TypeError`. The message names the parameter and the unknown name.
   - A non-eager parameter listed in the `process_after` of an eager parameter raises `ValueError`. An eager parameter listed on a non-eager one is permitted.
   - A cycle, including a parameter naming itself, raises `RuntimeError`. Each `x -> y` means that x lists y in its `process_after`. The listing starts at the first member of the cycle in declaration order and ends by repeating the first name. For example, parameters a and b that name each other give exactly `Cycle in 'process_after': a -> b -> a`. A self-cycle gives `Cycle in 'process_after': a -> a`.

8. **Single ordering.** The order is computed once per command in `make_context` and replaces the order that would otherwise be used. It applies to every stage of handling a parameter: command line, environment, default map or default, prompting, type conversion, and callbacks.
   - A callback sees in `ctx.params` exactly the parameters processed before it that expose a value.
   - Prompts appear in processing order.
   - Parameters absent from the command line are processed at their position in the order.
   - Missing-parameter errors are raised for the first failing parameter in processing order.
   - Parsing of the raw command line is unchanged. Only the handling order differs.
   - No state carries over between invocations.

9. **Interplay.**
   - `ctx.get_parameter_source` still reports each parameter's true source.
   - `--help` output is unchanged and keeps declaration order.
   - Shell completion uses the same order to run parameter handling and callbacks, so completion callbacks see only parameters processed earlier. Which positional argument is being completed still follows declaration order in every mode, as with argument matching on the command line.
   - Resilient parsing and chained subcommands apply the order separately for each command, using that command's own context setting.

10. **Introspection.**
    - `Context.to_info_dict` does not gain a `"param_order"` key.
    - `Parameter.to_info_dict` gains a `"process_after"` key (list of names) only when `process_after` is non-empty. Otherwise its output is identical to today.

11. **Unchanged behaviour.** With defaults, ordering, callbacks, errors, help text, usage, and every existing `to_info_dict` output are unchanged. `CliRunner` needs no new API and behaves identically.
