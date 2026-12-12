import hashlib
from pathlib import Path

from tutor_engine.llm import LLM, MODEL_SUMMARY, InvalidResponseError
from tutor_engine.models import Citation, FileSummary, SkippedFile, Snapshot, SourceFile, Symbol
from tutor_engine.parse_python import ParsedFile

PROMPT = (Path(__file__).parent / "prompts" / "summarise.md").read_text()


def citation_problems(citations: list[Citation], files: dict[str, SourceFile]) -> list[str]:
    problems = []
    for c in citations:
        file = files.get(c.path)
        if file is None:
            problems.append(f"{c.path} is not a file in this repository")
        elif c.lines.end > file.line_count:
            problems.append(
                f"{c.path} lines {c.lines.start}-{c.lines.end} do not exist; the file has {file.line_count} lines"
            )
    return problems


def numbered(source: str) -> str:
    return "\n".join(f"{i:4d} | {line}" for i, line in enumerate(source.splitlines(), start=1))


def summarise_file(llm: LLM, file: SourceFile, source: str, symbols: list[Symbol]) -> FileSummary:
    listing = "\n".join(
        f"- {s.kind} {s.qualname} (lines {s.lines.start}-{s.lines.end})"
        for s in symbols
        if s.kind != "module"
    )
    user = f"File: {file.path}\n\nSymbols:\n{listing or '- none'}\n\nSource:\n{numbered(source)}"

    def check(summary: FileSummary) -> list[str]:
        problems = citation_problems([p.citation for p in summary.points], {file.path: file})
        if summary.path != file.path:
            problems.append(f"path must be {file.path}")
        return problems

    return llm.complete_json(model=MODEL_SUMMARY, system=PROMPT, user=user, schema=FileSummary, check=check)


def summarise_repo(
    llm: LLM, snapshot: Snapshot, parsed: list[ParsedFile], cache_dir: Path
) -> tuple[list[FileSummary], list[SkippedFile]]:
    store = cache_dir / "summaries"
    store.mkdir(parents=True, exist_ok=True)
    symbols = {p.path: p.symbols for p in parsed}
    prompt_key = hashlib.sha256(PROMPT.encode("utf-8")).hexdigest()[:8]
    summaries: list[FileSummary] = []
    skipped: list[SkippedFile] = []
    for file in snapshot.files:
        if file.path not in symbols:
            continue
        cached = store / f"{file.sha256}-{prompt_key}.json"
        if cached.exists():
            summary = FileSummary.model_validate_json(cached.read_text())
            if summary.path == file.path:
                summaries.append(summary)
                continue
        source = (snapshot.root / file.path).read_text(encoding="utf-8")
        try:
            summary = summarise_file(llm, file, source, symbols[file.path])
        except InvalidResponseError:
            skipped.append(SkippedFile(path=file.path, reason="summary failed"))
            continue
        cached.write_text(summary.model_dump_json())
        summaries.append(summary)
    return summaries, skipped
