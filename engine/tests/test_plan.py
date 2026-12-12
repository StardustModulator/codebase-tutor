from builders import valid_plan
from fakes import FakeLLM
from tutor_engine.plan import plan_course, plan_problems


def test_valid_plan_has_no_problems(tiny_graph, tiny_files):
    assert plan_problems(valid_plan(), tiny_graph, tiny_files) == []


def test_cycle_is_reported(tiny_graph, tiny_files):
    plan = valid_plan(prerequisites={"store": ["commands"], "commands": ["store"]})
    assert any("cycle" in p for p in plan_problems(plan, tiny_graph, tiny_files))


def test_prerequisite_after_use_is_reported(tiny_graph, tiny_files):
    plan = valid_plan(stage_order=["commands", "store"])
    assert any("before its prerequisite" in p for p in plan_problems(plan, tiny_graph, tiny_files))


def test_unknown_prerequisite_is_reported(tiny_graph, tiny_files):
    plan = valid_plan(prerequisites={"store": ["ghost"], "commands": ["store"]})
    assert any("ghost" in p for p in plan_problems(plan, tiny_graph, tiny_files))


def test_long_toy_is_reported(tiny_graph, tiny_files):
    plan = valid_plan(toy_code="x = 1\n" * 41)
    assert any("toy" in p for p in plan_problems(plan, tiny_graph, tiny_files))


def test_toy_that_does_not_parse_is_reported(tiny_graph, tiny_files):
    plan = valid_plan(toy_code="def broken(:\n")
    assert any("toy" in p for p in plan_problems(plan, tiny_graph, tiny_files))


def test_unknown_symbol_is_reported(tiny_graph, tiny_files):
    plan = valid_plan(symbols={"store": ["store.py::Nope"]})
    assert any("store.py::Nope" in p for p in plan_problems(plan, tiny_graph, tiny_files))


def test_crowded_stage_is_reported(tiny_graph, tiny_files):
    plan = valid_plan(concepts_in_stage_one=4)
    assert any("more than 3" in p for p in plan_problems(plan, tiny_graph, tiny_files))


def test_concept_missing_from_stages_is_reported(tiny_graph, tiny_files):
    plan = valid_plan()
    plan.stages[2].concepts = []
    assert any("commands" in p and "no stage" in p for p in plan_problems(plan, tiny_graph, tiny_files))


def test_stage_zero_with_complication_is_reported(tiny_graph, tiny_files):
    plan = valid_plan()
    plan.stages[0].complication = "Something."
    assert any("stage 0" in p.lower() for p in plan_problems(plan, tiny_graph, tiny_files))


def test_plan_course_uses_sonnet_and_checks(tiny_graph, tiny_files):
    llm = FakeLLM(lambda model, user, schema: valid_plan())
    plan_course(llm, tiny_graph, [], None, tiny_files)
    assert llm.calls[0].model == "claude-sonnet-5-5" and llm.calls[0].check is not None


def test_plan_prompt_carries_graph_and_readme(tiny_graph, tiny_files):
    llm = FakeLLM(lambda model, user, schema: valid_plan())
    plan_course(llm, tiny_graph, [], "A tiny store.", tiny_files)
    user = llm.calls[0].user
    assert "store.py::Store.get" in user and "A tiny store." in user and "calls" in user
