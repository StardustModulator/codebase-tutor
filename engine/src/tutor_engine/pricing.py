from dataclasses import dataclass


@dataclass(frozen=True)
class Price:
    input: float
    output: float
    cache_read: float


@dataclass(frozen=True)
class ModelPricing:
    base: Price
    long_prompt_threshold: int | None = None
    long: Price | None = None


PRICES: dict[str, ModelPricing] = {
    "claude-sonnet-5-5": ModelPricing(base=Price(input=2.00, output=10.00, cache_read=0.10)),
    "claude-haiku-5-5": ModelPricing(
        base=Price(input=0.10, output=0.50, cache_read=0.01),
        long_prompt_threshold=100_000,
        long=Price(input=0.50, output=2.50, cache_read=0.05),
    ),
}


def cost_usd(model: str, input_tokens: float, output_tokens: float, cache_read_tokens: float = 0) -> float:
    pricing = PRICES[model]
    price = pricing.base
    prompt = input_tokens + cache_read_tokens
    if pricing.long is not None and prompt > pricing.long_prompt_threshold:
        price = pricing.long
    return (
        input_tokens * price.input + output_tokens * price.output + cache_read_tokens * price.cache_read
    ) / 1_000_000
