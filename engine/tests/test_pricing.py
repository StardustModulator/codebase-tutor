import pytest

from tutor_engine.pricing import cost_usd


def test_cost_sonnet():
    assert cost_usd("claude-sonnet-5-5", 1_000_000, 100_000) == pytest.approx(3.00)


def test_cost_haiku_short_prompt():
    assert cost_usd("claude-haiku-5-5", 50_000, 10_000) == pytest.approx(0.01)


def test_cost_haiku_long_prompt():
    assert cost_usd("claude-haiku-5-5", 200_000, 10_000) == pytest.approx(0.125)
