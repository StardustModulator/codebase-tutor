import pytest

from tutor_engine.llm import (
    MODEL_COURSE,
    MODEL_SUMMARY,
    BudgetExceededError,
    ClaudeLLM,
    InvalidResponseError,
    Ledger,
    request_params,
)
from tutor_engine.models import FileSummary, Usage

GOOD = '{"path": "a.py", "purpose": "p", "points": []}'


def test_sonnet_request_uses_xhigh_effort():
    assert request_params(MODEL_COURSE, "s", "u")["output_config"] == {"effort": "xhigh"}


def test_haiku_request_sends_no_effort():
    assert "output_config" not in request_params(MODEL_SUMMARY, "s", "u")


def test_retries_once_on_invalid_json(stub_client):
    stub_client.replies = ["not json", GOOD]
    out = ClaudeLLM(stub_client, Ledger(5)).complete_json(
        model=MODEL_SUMMARY, system="s", user="u", schema=FileSummary)
    assert out.path == "a.py" and len(stub_client.requests) == 2


def test_second_failure_raises(stub_client):
    stub_client.replies = ["not json", "still not json"]
    with pytest.raises(InvalidResponseError):
        ClaudeLLM(stub_client, Ledger(5)).complete_json(
            model=MODEL_SUMMARY, system="s", user="u", schema=FileSummary)


def test_check_failure_is_sent_back(stub_client):
    stub_client.replies = [GOOD, GOOD]
    seen = iter([["line 99 does not exist"], []])
    ClaudeLLM(stub_client, Ledger(5)).complete_json(
        model=MODEL_SUMMARY, system="s", user="u", schema=FileSummary, check=lambda _: next(seen))
    assert "line 99 does not exist" in str(stub_client.requests[1]["messages"])


def test_budget_blocks_the_call(stub_client):
    ledger = Ledger(0.01)
    ledger.record(Usage(model=MODEL_COURSE, input_tokens=0, output_tokens=0,
                        cache_read_tokens=0, cost_usd=0.02))
    with pytest.raises(BudgetExceededError):
        ClaudeLLM(stub_client, ledger).complete_json(
            model=MODEL_COURSE, system="s", user="u", schema=FileSummary)
    assert stub_client.requests == []


def test_json_inside_a_code_fence_is_accepted(stub_client):
    stub_client.replies = ["Here it is:\n```json\n" + GOOD + "\n```"]
    out = ClaudeLLM(stub_client, Ledger(5)).complete_json(
        model=MODEL_SUMMARY, system="s", user="u", schema=FileSummary)
    assert out.purpose == "p"


def test_each_call_is_recorded_with_its_cost(stub_client):
    stub_client.replies = [GOOD]
    ledger = Ledger(5)
    ClaudeLLM(stub_client, ledger).complete_json(
        model=MODEL_SUMMARY, system="s", user="u", schema=FileSummary)
    assert len(ledger.entries) == 1 and ledger.total_usd == pytest.approx(0.00015)


def test_calls_are_streamed_so_long_replies_do_not_time_out(stub_client):
    stub_client.replies = [GOOD]
    ClaudeLLM(stub_client, Ledger(5)).complete_json(
        model=MODEL_COURSE, system="s", user="u", schema=FileSummary)
    assert stub_client.used == ["stream"]


def test_reply_cut_off_at_the_output_limit_is_not_sent_again(stub_client):
    from tutor_engine.llm import TruncatedResponseError

    stub_client.replies = ["", ""]
    llm = ClaudeLLM(stub_client, Ledger(5))
    with pytest.raises(TruncatedResponseError):
        llm.complete_json(model="claude-sonnet-5-5", system="s", user="u", schema=FileSummary)
    assert len(stub_client.requests) == 1
