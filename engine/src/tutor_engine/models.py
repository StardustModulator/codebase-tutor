from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class LineRange(BaseModel):
    start: int = Field(ge=1)
    end: int

    @model_validator(mode="after")
    def _ordered(self) -> "LineRange":
        if self.end < self.start:
            raise ValueError("end is before start")
        return self


class Citation(BaseModel):
    path: str
    lines: LineRange


class SourceFile(BaseModel):
    path: str
    language: Literal["python"]
    line_count: int
    sha256: str


class SkippedFile(BaseModel):
    path: str
    reason: str


class Snapshot(BaseModel):
    repo: str
    commit: str
    root: Path
    files: list[SourceFile]
    skipped: list[SkippedFile]
    subdir: str | None = None


class Symbol(BaseModel):
    kind: Literal["module", "class", "function", "method"]
    name: str
    qualname: str
    path: str
    lines: LineRange
    docstring: str | None

    @property
    def id(self) -> str:
        return f"{self.path}::{self.qualname}"


class Edge(BaseModel):
    source: str
    target: str
    kind: Literal["calls", "imports", "inherits"]
    certainty: Literal["exact", "inferred"]


class CodeGraph(BaseModel):
    symbols: list[Symbol]
    edges: list[Edge]


class SummaryPoint(BaseModel):
    text: str
    citation: Citation


class FileSummary(BaseModel):
    path: str
    purpose: str
    points: list[SummaryPoint]


class Concept(BaseModel):
    id: str
    name: str
    gist: str
    prerequisites: list[str]
    symbols: list[str]
    citations: list[Citation]


class Toy(BaseModel):
    language: str
    code: str
    explanation: str


class Stage(BaseModel):
    index: int
    title: str
    goal: str
    concepts: list[str]
    complication: str | None


class ExternalPrerequisite(BaseModel):
    name: str
    why: str


class CoursePlan(BaseModel):
    problem: str
    toy: Toy
    glossary: dict[str, str]
    concepts: list[Concept]
    stages: list[Stage]
    external_prerequisites: list[ExternalPrerequisite]


class Usage(BaseModel):
    model: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cost_usd: float
