from __future__ import annotations

import math


def maintenance_priority(
    severity_weight: float,
    asset_cost: float,
    remaining_useful_life: float,
) -> float:
    """Calculate the paper's priority score for a machine awaiting maintenance."""
    values = {
        "severity_weight": severity_weight,
        "asset_cost": asset_cost,
        "remaining_useful_life": remaining_useful_life,
    }
    if not all(math.isfinite(value) for value in values.values()):
        raise ValueError("priority inputs must be finite")
    if not 1 <= severity_weight <= 5:
        raise ValueError("severity_weight must be between 1 and 5")
    if not 0 <= asset_cost <= 1:
        raise ValueError("asset_cost must be normalized between 0 and 1")
    if remaining_useful_life <= 0:
        raise ValueError("remaining_useful_life must be positive")

    return severity_weight * asset_cost / remaining_useful_life
