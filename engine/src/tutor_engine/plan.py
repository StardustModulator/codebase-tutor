import ast
from pathlib import Path

from tutor_engine.llm import LLM, MODEL_COURSE
from tutor_engine.models import CodeGraph, CoursePlan, FileSummary, SourceFile
from tutor_engine.summarise import citation_problems

MAX_TOY_LINES = 40
MAX_CONCEPTS_PER_STAGE = 3
PROMPT = (Path(__file__).parent / "prompts" / "plan.md").read_text()
SCOPE_NOTE = (Path(__file__).parent / "prompts" / "scope.md").read_text().strip()


def _has_cycle(prerequisites: dict[str, list[str]]) -> bool:
    state: dict[str, int] = {}

    def visit(node: str) -> bool:
        if state.get(node) == 1:
            return True
        if state.get(node) == 2:
            return False
        state[node] = 1
        for nxt in prerequisites.get(node, []):
            if nxt in prerequisites and visit(nxt):
                return True
        state[node] = 2
        return False

    return any(visit(node) for node in prerequisites)


def plan_problems(plan: CoursePlan, graph: CodeGraph, files: dict[str, SourceFile]) -> list[str]:
    problems: list[str] = []
    if not plan.problem.strip():
        problems.append("problem is empty")

    ids = [c.id for c in plan.concepts]
    for cid in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"concept id {cid} is used more than once")
    known = set(ids)
    for c in plan.concepts:
        for p in c.prerequisites:
            if p not in known:
                problems.append(f"concept {c.id} names a prerequisite that does not exist: {p}")
    if _has_cycle({c.id: c.prerequisites for c in plan.concepts}):
        problems.append("the concept prerequisites contain a cycle")

    stage_of: dict[str, int] = {}
    for stage in plan.stages:
        for cid in stage.concepts:
            if cid not in known:
                problems.append(f"stage {stage.index} lists a concept that does not exist: {cid}")
            elif cid in stage_of:
                problems.append(f"concept {cid} is in more than one stage")
            else:
                stage_of[cid] = stage.index
    for cid in ids:
        if cid not in stage_of:
            problems.append(f"concept {cid} is in no stage")
    for c in plan.concepts:
        for p in c.prerequisites:
            if c.id in stage_of and p in stage_of and stage_of[c.id] < stage_of[p]:
                problems.append(
                    f"concept {c.id} is taught in stage {stage_of[c.id]} before its prerequisite {p} in stage {stage_of[p]}"
                )

    if [s.index for s in plan.stages] != list(range(len(plan.stages))):
        problems.append("stage indexes must run 0, 1, 2 in order")
    if not plan.stages:
        problems.append("there are no stages")
    for stage in plan.stages:
        if stage.index == 0 and stage.complication:
            problems.append("stage 0 must not have a complication")
        if stage.index > 0 and not (stage.complication or "").strip():
            problems.append(f"stage {stage.index} needs a complication")
        if len(stage.concepts) > MAX_CONCEPTS_PER_STAGE:
            problems.append(
                f"stage {stage.index} holds {len(stage.concepts)} concepts, more than {MAX_CONCEPTS_PER_STAGE}"
            )

    toy_lines = len(plan.toy.code.splitlines())
    if toy_lines > MAX_TOY_LINES:
        problems.append(f"the toy has {toy_lines} lines, more than {MAX_TOY_LINES}")
    if not plan.toy.code.strip():
        problems.append("the toy is empty")
    elif plan.toy.language.lower() == "python":
        try:
            ast.parse(plan.toy.code)
        except SyntaxError as error:
            problems.append(f"the toy is not valid Python: {error.msg} on line {error.lineno}")

    symbol_ids = {s.id for s in graph.symbols}
    for c in plan.concepts:
        if not c.citations:
            problems.append(f"concept {c.id} has no citation")
        problems.extend(f"concept {c.id}: {p}" for p in citation_problems(c.citations, files))
        for sid in c.symbols:
            if sid not in symbol_ids:
                problems.append(f"concept {c.id} lists a symbol that does not exist: {sid}")
    return problems


def _graph_text(graph: CodeGraph) -> str:
    symbols = "\n".join(
        f"- {s.id} [{s.kind}] lines {s.lines.start}-{s.lines.end}"
        + (f": {s.docstring.splitlines()[0]}" if s.docstring else "")
        for s in graph.symbols
    )
    edges = "\n".join(f"- {e.source} {e.kind} {e.target} ({e.certainty})" for e in graph.edges)
    return f"Symbols:\n{symbols}\n\nEdges:\n{edges or '- none'}"


def _summaries_text(summaries: list[FileSummary]) -> str:
    blocks = []
    for s in summaries:
        points = "\n".join(
            f"  - {p.text} (lines {p.citation.lines.start}-{p.citation.lines.end})" for p in s.points
        )
        blocks.append(f"{s.path}: {s.purpose}\n{points}")
    return "\n\n".join(blocks) or "none"


def plan_course(
    llm: LLM,
    graph: CodeGraph,
    summaries: list[FileSummary],
    readme: str | None,
    files: dict[str, SourceFile],
    subdir: str | None = None,
) -> CoursePlan:
    line_counts = "\n".join(f"- {f.path}: {f.line_count} lines" for f in files.values())
    user = (
        f"README:\n{readme or 'none'}\n\nFiles:\n{line_counts}\n\n"
        f"File summaries:\n{_summaries_text(summaries)}\n\n{_graph_text(graph)}"
    )
    if subdir:
        user = SCOPE_NOTE.format(subdir=subdir) + "\n\n" + user
    return llm.complete_json(
        model=MODEL_COURSE,
        system=PROMPT,
        user=user,
        schema=CoursePlan,
        check=lambda plan: plan_problems(plan, graph, files),
    )
