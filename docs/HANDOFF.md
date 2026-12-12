# Handoff

Written 2026-12-12 at the end of the chat session that designed the product and built plan 1, tasks 1 to 7.

## Where things stand

- Design approved: `docs/design.md`.
- Plan 1 (course engine) tasks 1 to 7 are built in `engine/` with 80 passing tests.
- `--subdir` is built on `tutor estimate` and `tutor ingest` (second session, 2026-12-12).
- Plan 1 task 8, the quality gate on real repos, has not been run. It needs the real Claude key.
- Plans 2 to 6 are not written. See `docs/roadmap.md`.
- No independent code review has been done. The author reviewed its own work.

## What the engine does today

`tutor ingest <repo>` clones a repo, keeps its Python files, parses them into symbols and a call graph, has Haiku summarise each file with line citations, then has Sonnet at xhigh effort write the course plan: the problem, a toy of at most 40 lines, concepts with prerequisites, and ordered stages. A validator rejects plans with cycles, forward references, crowded stages, bad citations or unknown symbols, and sends the faults back for one retry. Output goes to `courses/<repo>-<commit>/`.

It does not yet write lessons or cards, mine history, handle languages other than Python, or store anything in a database.

## Not yet proven against the live API

- The request shape for effort, `output_config={"effort": "xhigh"}`, and the streaming call `client.messages.stream(...)` come from the documentation. The first real run is the test. If it fails, the fix is in `request_params` and `ClaudeLLM._send` in `engine/src/tutor_engine/llm.py`.
- Prices in `engine/src/tutor_engine/pricing.py` were read from the pricing page on 2026-12-12.
- `max_tokens` is 32000 for Sonnet. Thinking at xhigh effort counts toward it. If plans come back cut off, raise it.

## First test repo: ultralytics

Stellar chose https://github.com/ultralytics/ultralytics. `tutor estimate` on 2026-12-12 reported 258 files, 90,732 lines, estimated 1.94 USD. Three cautions:

1. The estimate does not count thinking tokens at xhigh effort. Expect several times more. Run with `--max-usd 15`.
2. The engine was sized for repos of 2,000 to 15,000 lines. For ultralytics the single planning call carries every file summary and every symbol and edge, and must return a plan with dozens of concepts. It may exceed the output limit or produce a shallow plan.
3. So do these in order:
   - Run once on a small repo first (2,000 to 15,000 lines) to prove the live API calls work for a few cents.
   - Done: `--subdir` limits the scan to one directory. Paths stay relative to the repo root, so citations, imports and the summary cache match a whole-repo run. The course goes to `courses/<repo>-<commit>-<subdir with dashes>/`. The planner is told the scope through `prompts/scope.md`.
   - Run on one ultralytics package, for example `ultralytics/engine` or `ultralytics/nn`, and score it with the rubric.
   - Then try the whole repo. If the plan is weak or cut off, the next step is planning in two levels: a plan per package, then one call that orders the packages and links their concepts.

## How to run the quality gate

```
cd engine
uv sync
export ANTHROPIC_API_KEY=...        # in your own shell, never pasted into a chat
uv run tutor ingest https://github.com/psf/requests --subdir src/requests --max-usd 3
uv run tutor ingest https://github.com/ultralytics/ultralytics --subdir ultralytics/engine --max-usd 5
uv run tutor ingest https://github.com/ultralytics/ultralytics --subdir ultralytics/nn --max-usd 5
uv run tutor ingest https://github.com/ultralytics/ultralytics --max-usd 15
```

Measured with `tutor estimate` on 2026-12-12, no key needed: requests `src/requests` 19 files, 6,394 lines; `ultralytics/engine` 8 files, 8,515 lines, 284 symbols; `ultralytics/nn` 33 files, 12,090 lines, 637 symbols; whole repo 258 files, 90,732 lines, 3,815 symbols. The graph alone is about 270,000 tokens of planning input for the whole repo, against about 18,000 for `ultralytics/engine`.

Watch on the first live run: Haiku 5.5 thinks by default and `SUMMARY_MAX_TOKENS` is 4000, and Sonnet at xhigh thinks inside `COURSE_MAX_TOKENS` of 32000. `ClaudeLLM._send` does not read `stop_reason`, so a reply cut off at the limit shows up as "summary failed" in `report.json` or as exit code 4. If either appears, raise the limit in `engine/src/tutor_engine/llm.py` before changing a prompt.

Read `courses/ultralytics-<commit>/course.md`, score it with `engine/docs/quality-rubric.md`, and record the run in `engine/docs/quality-notes.md`. Exit code 3 (spend cap) or 5 (API failure) keeps finished summaries; run the same command again to continue.

## Decisions made while building

- Python 3.13 was installed; the package accepts 3.12 or later.
- With `--ref`, the clone is full, not shallow, so any commit can be checked out.
- Calls like `module.func()` through an imported repo module count as exact edges.
- `ParsedFile` has a `bases` field for base classes, which the plan did not list.
- `render_markdown` takes the repo path so `course.md` can show the cited code.
- `run_ingest` is split into `clone_snapshot` and `build_course` so the estimate prints before any Claude call.
- Exit codes: 0 done; 2 nothing to build or no key; 3 spend cap; 4 plan rejected twice; 5 Claude API failure.
- Claude calls are streamed, because long non-streamed replies can time out.
- The summary cache key includes a hash of the summarise prompt, so editing the prompt rebuilds summaries.
- Fourteen tests were added beyond the written plan, for rules the plan stated but did not test.

## Known gaps, left on purpose

- Summaries run one file at a time. 258 files will take a while.
- No automatic backoff on rate limits; rerunning continues from the cache.
- The plan step is not cached. A rerun after a plan failure pays for planning again.
- Thinking settings other than effort are left at API defaults.

## Other places

- Design doc (Claude Doc): https://claude.ai/artifact/RLRfjvHmj2uvS56LGPnNGX
- Plan 1 with every task's tests (Claude Doc): https://claude.ai/artifact/F7hycxNoNcBVF5dGEkrDNg
- Screen designs (Claude Design canvas): https://claude.ai/artifact/4cidaZLSztRmNa5qRjzdeP

## Prompt to start the next session

> Read CLAUDE.md, docs/HANDOFF.md, docs/context.md, docs/design.md and docs/roadmap.md. Run the engine tests to confirm they pass. Then do the first steps under "First test repo: ultralytics" in the handoff, test first: add the --subdir option, and tell me the exact commands to run the quality gate with my own key. Do not write plan 2 until I have scored a course.
