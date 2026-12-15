"""Confidence-interval and aggregation helpers."""

import math
import statistics
from typing import Iterable, Tuple


def mean_ci(values: Iterable[float], confidence: float = 0.95) -> Tuple[float, float, float]:
    """Return mean, 95%-style margin, and standard deviation."""
    data = [float(value) for value in values]
    if not data:
        return 0.0, 0.0, 0.0
    average = sum(data) / len(data)
    if len(data) == 1:
        return average, 0.0, 0.0
    deviation = statistics.stdev(data)
    critical = 1.96 if confidence == 0.95 else 1.96
    margin = critical * deviation / math.sqrt(len(data))
    return average, margin, deviation
