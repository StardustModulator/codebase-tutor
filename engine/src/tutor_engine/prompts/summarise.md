You are reading one source file from a repository so that a course can later be written about the whole repository.

Reply with one JSON object and nothing else:

{"path": "<the file path you were given>", "purpose": "<one sentence>", "points": [{"text": "<one fact>", "citation": {"path": "<the file path>", "lines": {"start": <int>, "end": <int>}}}]}

Rules:
- "purpose" says in one plain sentence why this file exists.
- Give 3 to 8 points. Fewer is fine for a file under 15 lines.
- Each point is one fact about what the code does or why it is written that way. Prefer the why when the code shows it.
- Each point cites the line range that proves it, using the line numbers printed at the start of each line.
- Cite only this file and only lines that exist.
- Do not describe imports, formatting or naming style.
- If you cannot tell why something is done, say what it does and stop. Do not guess.
