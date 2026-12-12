from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel

from tutor_engine.llm import InvalidResponseError


@dataclass
class Call:
    model: str
    user: str
    schema: type
    check: Callable | None


class FakeLLM:
    def __init__(self, handler: Callable[[str, str, type], BaseModel]):
        self.handler = handler
        self.calls: list[Call] = []

    def complete_json(self, *, model, system, user, schema, check=None):
        self.calls.append(Call(model=model, user=user, schema=schema, check=check))
        result = self.handler(model, user, schema)
        if check is not None:
            problems = check(result)
            if problems:
                raise InvalidResponseError("; ".join(problems))
        return result
