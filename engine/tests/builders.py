from tutor_engine.models import (
    Citation,
    Concept,
    CoursePlan,
    LineRange,
    Stage,
    Toy,
)

TOY = "store = {}\n\ndef set(key, value):\n    store[key] = value\n\ndef get(key):\n    return store.get(key)\n"


def valid_plan(
    prerequisites: dict[str, list[str]] | None = None,
    stage_order: list[str] | None = None,
    toy_code: str = TOY,
    symbols: dict[str, list[str]] | None = None,
    concepts_in_stage_one: int = 1,
    prefix: str = "",
) -> CoursePlan:
    prerequisites = prerequisites or {"store": [], "commands": ["store"]}
    symbols = symbols or {}
    defaults = {
        "store": (f"{prefix}store.py", [f"{prefix}store.py::Store"]),
        "commands": (f"{prefix}commands.py", [f"{prefix}commands.py::dispatch"]),
    }
    concepts = [
        Concept(
            id=cid,
            name=cid.title(),
            gist=f"What {cid} does.",
            prerequisites=prerequisites.get(cid, []),
            symbols=symbols.get(cid, defaults[cid][1]),
            citations=[Citation(path=defaults[cid][0], lines=LineRange(start=1, end=2))],
        )
        for cid in ("store", "commands")
    ]
    order = stage_order or ["store", "commands"]
    extra = [
        Concept(
            id=f"extra{i}",
            name=f"Extra {i}",
            gist="Filler concept.",
            prerequisites=[],
            symbols=[f"{prefix}store.py::Store"],
            citations=[Citation(path=f"{prefix}store.py", lines=LineRange(start=1, end=2))],
        )
        for i in range(concepts_in_stage_one - 1)
    ]
    stages = [
        Stage(index=0, title="Why it exists", goal="See the problem.", concepts=[], complication=None),
        Stage(
            index=1,
            title="First idea",
            goal="Hold the first idea.",
            concepts=[order[0]] + [c.id for c in extra],
            complication="Values need a home.",
        ),
        Stage(
            index=2,
            title="Second idea",
            goal="Hold the second idea.",
            concepts=[order[1]],
            complication="Clients send text, not calls.",
        ),
    ]
    return CoursePlan(
        problem="Many programs need one shared place to keep small values.",
        toy=Toy(language="python", code=toy_code, explanation="A dict with two functions."),
        glossary={"key": "The name a value is stored under."},
        concepts=concepts + extra,
        stages=stages,
        external_prerequisites=[],
    )
