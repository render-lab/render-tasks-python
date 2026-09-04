"""Estimated prices copied from the TS baseline, not current billing rates."""

import json
import math
from collections.abc import Mapping
from importlib.resources import files
from typing import TypedDict, cast

from .types import LlmUsage


class ModelPricing(TypedDict, total=False):
    inputUsdPerMTok: float
    outputUsdPerMTok: float


def get_pricing(env: Mapping[str, str]) -> dict[str, ModelPricing]:
    defaults = json.loads(files(__package__).joinpath("pricing.json").read_text())
    if not env.get("LLM_PRICING"):
        return cast(dict[str, ModelPricing], defaults)
    try:
        overrides = json.loads(env["LLM_PRICING"])
        if not isinstance(overrides, dict):
            raise ValueError
        for entry in overrides.values():
            if not isinstance(entry, dict) or "inputUsdPerMTok" not in entry:
                raise ValueError
            for key in ("inputUsdPerMTok", "outputUsdPerMTok"):
                if key in entry and (
                    isinstance(entry[key], bool)
                    or not isinstance(entry[key], int | float)
                    or not math.isfinite(entry[key])
                ):
                    raise ValueError
    except (ValueError, TypeError):
        raise ValueError(
            "LLM_PRICING must contain model-keyed objects with finite numeric prices"
        ) from None
    return cast(dict[str, ModelPricing], defaults | overrides)


def estimate_cost(model: str, usage: LlmUsage, env: Mapping[str, str]) -> float | None:
    pricing = get_pricing(env).get(model)
    if pricing is None or not any(key in usage for key in ("inputTokens", "outputTokens")):
        return None
    return (
        usage.get("inputTokens", 0) * pricing["inputUsdPerMTok"]
        + usage.get("outputTokens", 0) * pricing.get("outputUsdPerMTok", 0)
    ) / 1_000_000
