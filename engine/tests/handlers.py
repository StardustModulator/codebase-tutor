import re

from builders import valid_plan
from tutor_engine.llm import BudgetExceededError, InvalidResponseError
from tutor_engine.models import Citation, CoursePlan, FileSummary, LineRange, SummaryPoint


def _path(user: str) -> str:
    return re.search(r"^File: (.+)$", user, re.MULTILINE).group(1)


def good_handler(model, user, schema):
    if schema is CoursePlan:
        return valid_plan()
    path = _path(user)
    point = SummaryPoint(text="Does one thing.", citation=Citation(path=path, lines=LineRange(start=1, end=2)))
    return FileSummary(path=path, purpose=f"Purpose of {path}.", points=[point])


def plans_under(prefix):
    def handler(model, user, schema):
        if schema is CoursePlan:
            return valid_plan(prefix=prefix)
        return good_handler(model, user, schema)

    return handler


def fails_for(bad_path):
    def handler(model, user, schema):
        if schema is FileSummary and _path(user) == bad_path:
            raise InvalidResponseError("bad reply")
        return good_handler(model, user, schema)

    return handler


def budget_out_after(n):
    count = {"calls": 0}

    def handler(model, user, schema):
        if count["calls"] >= n:
            raise BudgetExceededError("cap reached")
        count["calls"] += 1
        return good_handler(model, user, schema)

    return handler
