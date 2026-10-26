"""Small, deterministic scoring primitives shared by recommendation code."""

import math


def clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    if minimum > maximum:
        raise ValueError("minimum must not exceed maximum")
    return min(max(float(value), minimum), maximum)


def weighted_score(components: dict[str, float], weights: dict[str, float]) -> float:
    """Return a normalized weighted mean, ignoring absent component values."""
    available = [(key, float(value), float(weights.get(key, 0))) for key, value in components.items()]
    available = [(key, value, weight) for key, value, weight in available
                 if math.isfinite(value) and math.isfinite(weight) and weight > 0]
    total_weight = sum(weight for _, _, weight in available)
    if total_weight <= 0:
        return 0.0
    return sum(clamp(value) * weight for _, value, weight in available) / total_weight
