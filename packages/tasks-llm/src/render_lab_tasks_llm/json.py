import json
import re
from typing import Any


def _reject_constant(value: str) -> Any:
    raise ValueError(f"Invalid JSON constant: {value}")


def extract_json(text: str) -> Any:
    """Match the TS best-effort parser; malformed output is not a task failure."""
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    candidates = [cleaned]
    first, last = cleaned.find("{"), cleaned.rfind("}")
    if first != -1 and last > first:
        candidates.append(cleaned[first : last + 1])
    for candidate in candidates:
        try:
            return json.loads(candidate, parse_constant=_reject_constant)
        except ValueError:
            pass
    return None


def count_or_default(value: int | None, default: int, name: str) -> int:
    value = default if value is None else value
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return value
