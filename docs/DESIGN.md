# Design: feature-task factory for pallets/click (Track 1)

**Intent.** Submit an automated pipeline that reads a real click release and produces
new-feature task packages that Harbor 0.25.x grades as nop = 0.0 and oracle = 1.0.

**Decisions**
- Repository `pallets/click`, release 8.5.1, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.
  The checkout is never modified; a feature must not exist anywhere upstream.
- A model writes the content, the pipeline decides what is accepted. Requirement,
  solution and tests come from separate calls, and the solution and test authors never see
  each other's work. If they agree, the requirement was clear.
- Model access: the Claude Code CLI by default, or an API key. Every reply is
  recorded, so a run can be replayed exactly without any model access.
- Variety comes from a seeded plan (area of click x kind of change), not from rewording.

**A task is accepted only if**
1. it is new: its API names appear on no upstream branch;
2. every feature test fails on the untouched repo and passes with the solution;
3. every existing test that passed still passes;
4. the tests catch deliberately broken versions of the solution (mutation testing);
5. Harbor itself returns 0.0 for `nop` and 1.0 for `oracle`.

**Approaches considered**
- *Remove existing code and ask for it back* (the old version): not allowed by the rules.
- *Hand-written tasks*: the rules ask for a pipeline.
- *Model-written features behind mechanical checks*: chosen.

**Not doing:** bug-fix tasks, other repositories, tasks needing network access.
