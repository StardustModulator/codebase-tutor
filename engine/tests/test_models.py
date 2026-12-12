import pytest
from pydantic import ValidationError

from builders import valid_plan
from tutor_engine.models import CoursePlan, LineRange, Symbol


def test_line_range_rejects_reversed():
    with pytest.raises(ValidationError):
        LineRange(start=5, end=4)


def test_line_range_rejects_zero():
    with pytest.raises(ValidationError):
        LineRange(start=0, end=3)


def test_symbol_id():
    s = Symbol(
        kind="method",
        name="get",
        qualname="Store.get",
        path="store.py",
        lines=LineRange(start=10, end=14),
        docstring=None,
    )
    assert s.id == "store.py::Store.get"


def test_course_plan_round_trips_json():
    plan = valid_plan()
    assert CoursePlan.model_validate_json(plan.model_dump_json()) == plan
