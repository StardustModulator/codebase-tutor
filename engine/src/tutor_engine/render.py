from pathlib import Path

from tutor_engine.llm import Ledger
from tutor_engine.models import Citation, CodeGraph, CoursePlan, SkippedFile

MAX_EXCERPT_LINES = 30


def _excerpt(root: Path, citation: Citation) -> str:
    path = root / citation.path
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8").splitlines()
    chosen = lines[citation.lines.start - 1 : citation.lines.end][:MAX_EXCERPT_LINES]
    return "\n".join(chosen)


def render_markdown(
    plan: CoursePlan, graph: CodeGraph, skipped: list[SkippedFile], ledger: Ledger, root: Path
) -> str:
    concepts = {c.id: c for c in plan.concepts}
    out = ["# Course plan", "", "## The problem", "", plan.problem, ""]
    out += ["## The toy", "", f"```{plan.toy.language}", plan.toy.code.rstrip("\n"), "```", "", plan.toy.explanation, ""]
    if plan.external_prerequisites:
        out += ["## Outside knowledge this repo assumes", ""]
        out += [f"- {p.name}: {p.why}" for p in plan.external_prerequisites]
        out.append("")
    for stage in plan.stages:
        out += [f"## Stage {stage.index}: {stage.title}", "", f"Goal: {stage.goal}", ""]
        if stage.complication:
            out += [f"Complication: {stage.complication}", ""]
        for cid in stage.concepts:
            concept = concepts.get(cid)
            if concept is None:
                continue
            out += [f"### {concept.name}", "", concept.gist, ""]
            if concept.prerequisites:
                out += ["Needs: " + ", ".join(concept.prerequisites), ""]
            for citation in concept.citations:
                out += [
                    f"{citation.path} lines {citation.lines.start}-{citation.lines.end}",
                    "",
                    "```",
                    _excerpt(root, citation),
                    "```",
                    "",
                ]
    if plan.glossary:
        out += ["## Glossary", ""]
        out += [f"- {term}: {meaning}" for term, meaning in plan.glossary.items()]
        out.append("")
    out += ["## Report", "", f"Symbols: {len(graph.symbols)}, edges: {len(graph.edges)}", ""]
    out += ["Skipped files:", ""]
    out += [f"- {s.path}: {s.reason}" for s in skipped] or ["- none"]
    out += ["", f"Spend: {ledger.total_usd:.2f} USD over {len(ledger.entries)} calls", ""]
    return "\n".join(out)
