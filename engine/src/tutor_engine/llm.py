import json
import re
from typing import Callable, Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from tutor_engine.models import Usage
from tutor_engine.pricing import cost_usd

MODEL_SUMMARY = "claude-haiku-5-5"
MODEL_COURSE = "claude-sonnet-5-5"
COURSE_EFFORT = "xhigh"
COURSE_MAX_TOKENS = 128000
SUMMARY_MAX_TOKENS = 16000

T = TypeVar("T", bound=BaseModel)
_FENCE = re.compile(r"```(?:json)?\s*\n(.*?)```", re.DOTALL)


class BudgetExceededError(Exception):
    pass


class InvalidResponseError(Exception):
    pass


class TruncatedResponseError(InvalidResponseError):
    pass


class Ledger:
    def __init__(self, max_usd: float):
        self.max_usd = max_usd
        self.entries: list[Usage] = []

    @property
    def total_usd(self) -> float:
        return sum(e.cost_usd for e in self.entries)

    def record(self, usage: Usage) -> None:
        self.entries.append(usage)

    def check(self) -> None:
        if self.total_usd >= self.max_usd:
            raise BudgetExceededError(
                f"spent {self.total_usd:.2f} USD of the {self.max_usd:.2f} USD cap"
            )


class LLM(Protocol):
    def complete_json(
        self,
        *,
        model: str,
        system: str,
        user: str,
        schema: type[T],
        check: Callable[[T], list[str]] | None = None,
    ) -> T: ...


def request_params(model: str, system: str, user: str) -> dict:
    params: dict = {
        "model": model,
        "max_tokens": COURSE_MAX_TOKENS if model == MODEL_COURSE else SUMMARY_MAX_TOKENS,
        "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": user}],
    }
    if model == MODEL_COURSE:
        params["output_config"] = {"effort": COURSE_EFFORT}
    return params


def _extract_json(text: str) -> str:
    fenced = _FENCE.search(text)
    if fenced:
        return fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


class ClaudeLLM:
    def __init__(self, client, ledger: Ledger):
        self.client = client
        self.ledger = ledger

    def _send(self, params: dict) -> str:
        self.ledger.check()
        with self.client.messages.stream(**params) as stream:
            reply = stream.get_final_message()
        usage = reply.usage
        cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
        fresh = usage.input_tokens + (getattr(usage, "cache_creation_input_tokens", 0) or 0)
        self.ledger.record(
            Usage(
                model=params["model"],
                input_tokens=fresh,
                output_tokens=usage.output_tokens,
                cache_read_tokens=cache_read,
                cost_usd=cost_usd(params["model"], fresh, usage.output_tokens, cache_read),
            )
        )
        if getattr(reply, "stop_reason", None) == "max_tokens":
            raise TruncatedResponseError(
                f"the reply used all {params['max_tokens']} output tokens, thinking included"
            )
        return "".join(b.text for b in reply.content if b.type == "text")

    def complete_json(self, *, model, system, user, schema, check=None):
        params = request_params(model, system, user)
        problem = ""
        for attempt in range(2):
            text = self._send(params)
            try:
                result = schema.model_validate(json.loads(_extract_json(text)))
                problems = check(result) if check is not None else []
            except (json.JSONDecodeError, ValidationError) as error:
                problems = [str(error)]
            if not problems:
                return result
            problem = "; ".join(problems)
            params["messages"] = params["messages"] + [
                {"role": "assistant", "content": text},
                {
                    "role": "user",
                    "content": "That reply was rejected: "
                    + problem
                    + "\nSend the corrected JSON only.",
                },
            ]
        raise InvalidResponseError(problem)
