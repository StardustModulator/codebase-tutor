# codebase-tutor

Turns a code repository into a stepwise course built around prediction. Design and build plan live in Claude Docs; this repository holds the code.

## engine

A command-line engine that reads a Python repository and writes a course plan: the problem it solves, a toy version, the concepts in dependency order, and the stages that grow the toy into the real code.

```
cd engine
uv sync
export ANTHROPIC_API_KEY=...
uv run tutor estimate https://github.com/owner/repo
uv run tutor ingest https://github.com/owner/repo --max-usd 5
```

Output lands in `courses/<repo>-<commit>/`: `course.md` to read, `course.json`, `graph.json`, `summaries.json` and `report.json` (skipped files and spend).

Exit codes: 0 done; 2 nothing to build or no API key; 3 spend cap reached; 4 course plan rejected twice; 5 Claude API failure. After 3 or 5, run the same command again and it continues from the finished summaries.

Tests: `uv run pytest`.
