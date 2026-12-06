# Validation evidence

Generated from `run.json` by `python -m taskfactory report`. 5 of 5 tasks accepted.

- Repository: https://github.com/pallets/click.git 8.5.1, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- Existing tests that pass on the untouched commit, three runs out of three: 2434
- Model: claude-sonnet-5-5 through claude-cli, 118 calls, 3,895,243 input and 672,960 output tokens
- Seed: 4

## Validation matrix

| Task | Harbor nop | Harbor oracle | Feature tests | Regression tests | Broken solutions caught | Blind attempt |
|---|---|---|---|---|---|---|
| click-context-resolved-param-types | 0.0 | 1.0 | 71 | 2434 | 40/40 | 71/71 |
| click-named-help-sections | 0.0 | 1.0 | 67 | 2434 | 38/40 | 62/67 |
| click-command-tree-export | 0.0 | 1.0 | 56 | 2434 | 40/40 | 56/56 |
| click-error-reporter | 0.0 | 1.0 | 54 | 2434 | 38/40 | 54/54 |
| click-param-processing-order | 0.0 | 1.0 | 69 | 2434 | 38/39 | 69/69 |

*Blind attempt*: a separate model call that sees only the requirement and the original source, and has one try without running anything. It shows whether the requirement alone is enough; it is not a condition for accepting a task.

## Variation and demand

Every feature answers an open request on the library's issue tracker.

| Task | Area | Kind of change | Asked for by users |
|---|---|---|---|
| click-context-resolved-param-types | parameter types and value conversion | an opt-in change to an existing lookup, ordering or fallback behaviour | [#928](https://github.com/pallets/click/issues/928) dynamic choice options (8 upvotes, 2 comments) |
| click-named-help-sections | help and usage output | a behaviour that changes how two existing features interact | [#373](https://github.com/pallets/click/issues/373) Equivalent of argparse's add_argument_group, help sections (0 upvotes, 28 comments) |
| click-command-tree-export | command groups and command lookup | a new way to present or export information click already has | [#2992](https://github.com/pallets/click/issues/2992) Add output of get_usage() to get_info_dict() (0 upvotes, 0 comments) |
| click-error-reporter | usage errors and error reporting | a new reusable public class or function with several modes | [#531](https://github.com/pallets/click/issues/531) customizable augment_usage_errors (3 upvotes, 0 comments) |
| click-param-processing-order | context, defaults and environment variables | a lifecycle or state-tracking feature with well-defined ordering | [#730](https://github.com/pallets/click/issues/730) [Feature] Allow client to specify declaration order for parameter-handling precedence (1 upvotes, 2 comments) |

Word overlap between requirements (0 = nothing shared, 1 = identical): highest 0.27 (`click-context-resolved-param-types` and `click-param-processing-order`), average 0.23.

## How AI models score

Each model worked on each task once, through Harbor, seeing only the requirement and the repository. 1.00 = every hidden test passes.

| Task | claude-haiku-5-5 |
|---|---|
| click-context-resolved-param-types | 1.00 |
| click-named-help-sections | 1.00 |
| click-command-tree-export | 1.00 |
| click-error-reporter | 1.00 |
| click-param-processing-order | 1.00 |

## What went wrong on the way

Every rejection and correction below was handled by the pipeline.

### Slot 1: click-context-resolved-param-types

- idea: Parameter types resolved from already-parsed parameters (dynamic choice options)
- round 1: 65 feature tests work, 2 fail, 0 pass without the feature, 7 existing tests break
- review: corrected requirement, solution, tests
- round 2: 66 feature tests work, 1 fail, 0 pass without the feature, 0 existing tests break
- review: corrected requirement, solution, tests
- round 3: 67 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- audit: 2 unstated expectations
- mutation: 36/40 caught
- round 4: 71 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- claude-haiku-5-5 attempt 1: reward 0.99
- final mutation score: 40/40
- feature tests passed 5 more times
- blind attempt: 0/71 feature tests, 0 existing tests broken
- audit after blind attempt: 2 gaps
- second blind attempt: 71/71 feature tests, 0 existing tests broken
- harbor rewards: {'nop': 0.0, 'oracle': 1.0}

### Slot 2: click-named-help-sections

- idea: Named help styles that cascade through nested contexts
- round 1: 53 feature tests work, 0 fail, 1 pass without the feature, 4 existing tests break
- review: corrected requirement, solution, tests
- round 2: 53 feature tests work, 0 fail, 1 pass without the feature, 0 existing tests break
- round 3: 54 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- audit: 1 unstated expectations
- mutation: 32/32 caught
- claude-haiku-5-5 attempt 1: reward 1.00
- round 1: 55 feature tests work, 0 fail, 4 pass without the feature, 0 existing tests break
- round 2: 31 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- sharper tests dropped existing ones, so they were not used
- claude-haiku-5-5 attempt 2: reward 1.00
- rejected: too easy: claude-haiku-5-5 solved it every time
- idea: Equivalent of argparse's add_argument_group, help sections
- solution edits did not apply
- round 1: 61 feature tests work, 0 fail, 0 pass without the feature, 7 existing tests break
- review: corrected requirement, solution, tests
- round 2: 61 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- audit: 1 unstated expectations
- mutation: 39/40 caught
- round 3: 65 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- claude-haiku-5-5 attempt 1: reward 1.00
- claude-haiku-5-5 attempt 2: reward 1.00
- round 1: 67 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- sharper tests: 2 of 67 now catch it
- final mutation score: 38/40
- feature tests passed 5 more times
- blind attempt: 62/67 feature tests, 0 existing tests broken
- audit after blind attempt: 0 gaps
- harbor rewards: {'nop': 0.0, 'oracle': 1.0}

### Slot 3: click-command-tree-export

- idea: Export a group's whole command tree, with usage, as one structure
- round 1: 53 feature tests work, 2 fail, 0 pass without the feature, 1 existing tests break
- review: corrected requirement, solution, tests
- round 2: 55 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- audit: 0 unstated expectations
- mutation: 40/40 caught
- claude-haiku-5-5 attempt 1: reward 1.00
- round 1: 56 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- sharper tests: 1 of 56 now catch it
- final mutation score: 40/40
- feature tests passed 5 more times
- blind attempt: 56/56 feature tests, 0 existing tests broken
- harbor rewards: {'nop': 0.0, 'oracle': 1.0}

### Slot 4: click-error-reporter

- idea: Customizable error handling: a reusable ErrorReporter for usage errors and callback exceptions
- round 1: 50 feature tests work, 2 fail, 0 pass without the feature, 1 existing tests break
- review: corrected requirement, solution, tests
- round 2: 52 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- audit: 1 unstated expectations
- mutation: 38/40 caught
- round 3: 54 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- claude-haiku-5-5 attempt 1: reward 0.93
- final mutation score: 38/40
- feature tests passed 5 more times
- blind attempt: 54/54 feature tests, 0 existing tests broken
- harbor rewards: {'nop': 0.0, 'oracle': 1.0}

### Slot 5: click-param-processing-order

- idea: Support FORCE_COLOR and NO_COLOR environment variables
- round 1: 61 feature tests work, 2 fail, 0 pass without the feature, 0 existing tests break
- review: corrected requirement, solution, tests
- correction did not apply
- correction did not apply
- correction did not apply
- rejected: corrections never applied
- idea: Allow client to specify declaration order for parameter-handling precedence
- round 1: 54 feature tests work, 1 fail, 0 pass without the feature, 1 existing tests break
- review: corrected requirement, solution, tests
- round 2: 55 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- audit: 0 unstated expectations
- mutation: 37/39 caught
- round 3: 66 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- claude-haiku-5-5 attempt 1: reward 1.00
- round 1: 69 feature tests work, 0 fail, 0 pass without the feature, 0 existing tests break
- sharper tests: 1 of 69 now catch it
- final mutation score: 38/39
- feature tests passed 5 more times
- blind attempt: 69/69 feature tests, 0 existing tests broken
- harbor rewards: {'nop': 0.0, 'oracle': 1.0}

## Broken solutions the tests did not catch

- `click-named-help-sections` src/click/core.py:1368 (is not -> is): `if self.get_help_option(ctx) is not None:`
- `click-named-help-sections` src/click/core.py:1411 (in -> not in): `start = titles.index(default_opts) if default_opts in titles else len(titles)`
- `click-error-reporter` src/click/exceptions.py:115 (and -> or): `if self.ctx is not None and header is not None:`
- `click-error-reporter` src/click/exceptions.py:530 (return None): `return exc.exit_code`
- `click-param-processing-order` src/click/core.py:224 (remove break): `break`
