import json
import os
from pathlib import Path

import anthropic
import typer

from tutor_engine.fetch import (
    NoSourceFilesError,
    RepoTooLargeError,
    SubdirNotFoundError,
    clone_snapshot,
)
from tutor_engine.graph import build_graph
from tutor_engine.llm import (
    LLM,
    MODEL_COURSE,
    MODEL_SUMMARY,
    BudgetExceededError,
    ClaudeLLM,
    InvalidResponseError,
    Ledger,
    TruncatedResponseError,
)
from tutor_engine.models import SkippedFile, Snapshot
from tutor_engine.parse_python import ParsedFile, ParseError, parse_python
from tutor_engine.plan import plan_course
from tutor_engine.pricing import cost_usd
from tutor_engine.render import render_markdown
from tutor_engine.summarise import summarise_repo

app = typer.Typer(add_completion=False, no_args_is_help=True)
TOKENS_PER_LINE = 10
PLAN_OUTPUT_TOKENS = 40_000


class MissingKeyError(Exception):
    pass


def estimate_usd(snapshot: Snapshot) -> float:
    tokens = sum(f.line_count for f in snapshot.files) * TOKENS_PER_LINE
    return cost_usd(MODEL_SUMMARY, tokens * 1.2, tokens * 0.2) + cost_usd(
        MODEL_COURSE, tokens * 0.3, PLAN_OUTPUT_TOKENS
    )


def make_llm(max_usd: float) -> tuple[LLM, Ledger]:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise MissingKeyError("ANTHROPIC_API_KEY is not set")
    ledger = Ledger(max_usd)
    return ClaudeLLM(anthropic.Anthropic(api_key=key), ledger), ledger


def _course_dir(snapshot: Snapshot, out_dir: Path) -> Path:
    name = f"{snapshot.root.name}-{snapshot.commit[:8]}"
    if snapshot.subdir:
        name += "-" + snapshot.subdir.replace("/", "-")
    return out_dir / name


def _write_report(course_dir: Path, skipped: list[SkippedFile], ledger: Ledger) -> None:
    course_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "skipped": [s.model_dump() for s in skipped],
        "usage": [u.model_dump() for u in ledger.entries],
        "total_usd": round(ledger.total_usd, 4),
    }
    (course_dir / "report.json").write_text(json.dumps(report, indent=2))


def build_course(snapshot: Snapshot, out_dir: Path, llm: LLM, ledger: Ledger) -> Path:
    course_dir = _course_dir(snapshot, out_dir)
    skipped = list(snapshot.skipped)
    try:
        parsed: list[ParsedFile] = []
        for file in snapshot.files:
            source = (snapshot.root / file.path).read_text(encoding="utf-8")
            try:
                parsed.append(parse_python(file.path, source))
            except ParseError:
                skipped.append(SkippedFile(path=file.path, reason="does not parse"))
        if not parsed:
            raise NoSourceFilesError("no Python file in the repository could be parsed")
        graph = build_graph(parsed)
        summaries, failed = summarise_repo(llm, snapshot, parsed, out_dir / ".cache")
        skipped.extend(failed)
        readme = next(
            (p.read_text(encoding="utf-8", errors="replace") for p in sorted(snapshot.root.glob("README*")) if p.is_file()),
            None,
        )
        kept = {p.path for p in parsed}
        files = {f.path: f for f in snapshot.files if f.path in kept}
        plan = plan_course(llm, graph, summaries, readme, files, snapshot.subdir)
        course_dir.mkdir(parents=True, exist_ok=True)
        (course_dir / "course.json").write_text(plan.model_dump_json(indent=2))
        (course_dir / "graph.json").write_text(graph.model_dump_json(indent=2))
        (course_dir / "summaries.json").write_text(
            json.dumps([s.model_dump() for s in summaries], indent=2)
        )
        (course_dir / "course.md").write_text(
            render_markdown(plan, graph, skipped, ledger, snapshot.root)
        )
    finally:
        _write_report(course_dir, skipped, ledger)
    return course_dir


def run_ingest(
    repo: str,
    out_dir: Path,
    llm: LLM,
    ledger: Ledger,
    ref: str | None = None,
    subdir: str | None = None,
) -> Path:
    snapshot = clone_snapshot(repo, out_dir / ".cache", ref, subdir)
    return build_course(snapshot, out_dir, llm, ledger)


def _snapshot_or_exit(repo: str, out: Path, ref: str | None, subdir: str | None = None) -> Snapshot:
    try:
        return clone_snapshot(repo, out / ".cache", ref, subdir)
    except (NoSourceFilesError, RepoTooLargeError, SubdirNotFoundError) as error:
        typer.echo(f"Cannot build a course: {error}")
        raise typer.Exit(2)


def _describe(snapshot: Snapshot) -> str:
    lines = sum(f.line_count for f in snapshot.files)
    return f"{len(snapshot.files)} files, {lines} lines, estimated {estimate_usd(snapshot):.2f} USD"


@app.command()
def estimate(
    repo: str,
    out: Path = typer.Option(Path("courses"), help="Working folder"),
    ref: str | None = typer.Option(None, help="Branch, tag or commit"),
    subdir: str | None = typer.Option(None, help="Only this directory of the repository"),
) -> None:
    typer.echo(_describe(_snapshot_or_exit(repo, out, ref, subdir)))


@app.command()
def ingest(
    repo: str,
    out: Path = typer.Option(Path("courses"), help="Where courses are written"),
    max_usd: float = typer.Option(5.0, "--max-usd", help="Spend cap for this run"),
    ref: str | None = typer.Option(None, help="Branch, tag or commit"),
    subdir: str | None = typer.Option(None, help="Only this directory of the repository"),
) -> None:
    snapshot = _snapshot_or_exit(repo, out, ref, subdir)
    typer.echo(_describe(snapshot))
    try:
        llm, ledger = make_llm(max_usd)
    except MissingKeyError as error:
        typer.echo(str(error))
        raise typer.Exit(2)
    try:
        course_dir = build_course(snapshot, out, llm, ledger)
    except NoSourceFilesError as error:
        typer.echo(f"Cannot build a course: {error}")
        raise typer.Exit(2)
    except BudgetExceededError as error:
        typer.echo(
            f"Stopped: {error}. Finished summaries are kept. "
            f"Run again with a higher --max-usd to continue from where it stopped."
        )
        raise typer.Exit(3)
    except TruncatedResponseError as error:
        typer.echo(
            f"The course plan was cut off at the output limit: {error}. "
            f"Raise COURSE_MAX_TOKENS or plan a smaller --subdir."
        )
        raise typer.Exit(4)
    except InvalidResponseError as error:
        typer.echo(f"The course plan was rejected twice: {error}")
        raise typer.Exit(4)
    except anthropic.APIError as error:
        typer.echo(
            f"The Claude API call failed: {error}. Finished summaries are kept. "
            f"Run the same command again to continue."
        )
        raise typer.Exit(5)
    typer.echo(f"Course written to {course_dir} for {ledger.total_usd:.2f} USD")
