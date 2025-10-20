"""Claude LLM client wrapper."""

import os
from anthropic import AsyncAnthropic
from langchain_anthropic import ChatAnthropic


def get_llm(model: str | None = None, temperature: float = 0.0) -> ChatAnthropic:
    """
    Get a configured Claude LLM instance.

    Args:
        model: Model name (defaults to env var or claude-sonnet-4-5)
        temperature: Sampling temperature

    Returns:
        Configured ChatAnthropic instance
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY environment variable not set")

    default_model = os.getenv("DEFAULT_MODEL", "claude-sonnet-4-5-20250929")
    model_name = model or default_model

    return ChatAnthropic(
        model=model_name,
        anthropic_api_key=api_key,
        temperature=temperature,
        max_tokens=4096,
    )


def get_anthropic_client() -> AsyncAnthropic:
    """
    Get a direct Anthropic API client for advanced usage.

    Returns:
        AsyncAnthropic client
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY environment variable not set")

    return AsyncAnthropic(api_key=api_key)


# Model tiers for routing
MODEL_TIERS = {
    "fast": "claude-3-5-haiku-20241022",
    "balanced": "claude-3-5-sonnet-20241022",
    "advanced": "claude-sonnet-4-5-20250929",
}


def get_model_for_tier(tier: str) -> str:
    """
    Get model name for a given tier.

    Args:
        tier: "fast", "balanced", or "advanced"

    Returns:
        Model name
    """
    return MODEL_TIERS.get(tier, MODEL_TIERS["balanced"])
