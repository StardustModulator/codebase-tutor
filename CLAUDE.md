# codebase-tutor

A personal app for Stellar that turns any GitHub repo into a stepwise course, so one learner can understand a whole codebase from first principles and reach the mastery of the person who wrote it. Motto: gain in-depth understanding interactively and easily.

Read these before doing anything:

- `docs/HANDOFF.md`: where the work stands and what to do next.
- `docs/design.md`: the approved design. It is the authority when anything conflicts.
- `docs/roadmap.md`: the six build plans.
- `docs/context.md`: what the design conversation settled, who decided what, and how Stellar likes to work.

## Rules for this repo

- Every Claude Sonnet call sends `output_config={"effort": "xhigh"}`. Stellar asked for this explicitly. A test enforces it; do not lower it.
- Models: `claude-haiku-5-5` for summaries and grading, `claude-sonnet-5-5` for planning, writing, verifying and Ask.
- The Claude key is read from `ANTHROPIC_API_KEY`. Never write it to disk, logs or chat.
- Tests never call the real Claude API. Use `FakeLLM` in `engine/tests/fakes.py`.
- Test first: write the failing test, watch it fail, then write the code.
- No emojis in code or output. No comments that restate the code.
- Frontend code (from plan 2 on): TypeScript, functional components, Expo with the web target first, Zustand, TanStack Query.
- Every explanation, summary, concept and card must cite file paths and line ranges that exist in the snapshot.
- One new idea at a time for the learner: this rule decides product questions.

## Commands

```
cd engine
uv sync
uv run pytest
uv run tutor estimate <repo-url-or-path>
uv run tutor ingest <repo-url-or-path> --max-usd 5
```

## Layout

- `engine/`: Python package `tutor_engine`, the course engine and its `tutor` command.
- `design/screens/`: the three approved phone screens as Claude Design artboard files, for visual reference.
- `docs/`: design, roadmap, handoff.
