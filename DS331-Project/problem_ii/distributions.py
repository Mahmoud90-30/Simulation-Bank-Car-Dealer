"""Probability distributions and random-number mapping for the dealer model."""

import random

DEMAND_VALUES = [0, 1, 2, 3]
DEMAND_PROBABILITIES = [0.20, 0.34, 0.36, 0.10]

LEAD_TIME_VALUES = [1, 2, 3]
LEAD_TIME_PROBABILITIES = [0.40, 0.35, 0.25]


def calculate_cdf(probabilities):
    """Return cumulative probabilities with exact upper boundaries."""
    if abs(sum(probabilities) - 1.0) > 1e-9:
        raise ValueError("Distribution probabilities must sum to 1.")
    cdf = []
    total = 0.0
    for probability in probabilities:
        total += probability
        cdf.append(round(total, 10))
    cdf[-1] = 1.0
    return cdf


def sample_cdf(values, probabilities, rand_num):
    """Sample a half-open CDF interval [low, high)."""
    if not 0.0 <= rand_num < 1.0:
        raise ValueError("rand_num must be in [0, 1).")
    cdf = calculate_cdf(probabilities)
    low = 0.0
    for value, high in zip(values, cdf):
        if low <= rand_num < high:
            return value
        low = high
    return values[-1]


def generate_demand(rng=None):
    rng = rng or random
    return sample_cdf(DEMAND_VALUES, DEMAND_PROBABILITIES, rng.random())


def generate_demand_sample(rng=None):
    """Return one demand value and the random number used to sample it."""
    rng = rng or random
    rand_num = rng.random()
    return sample_cdf(DEMAND_VALUES, DEMAND_PROBABILITIES, rand_num), rand_num


def generate_lead_time(rng=None):
    rng = rng or random
    return sample_cdf(LEAD_TIME_VALUES, LEAD_TIME_PROBABILITIES, rng.random())


def generate_lead_time_sample(rng=None):
    """Return one lead time and the random number used to sample it."""
    rng = rng or random
    rand_num = rng.random()
    return sample_cdf(LEAD_TIME_VALUES, LEAD_TIME_PROBABILITIES, rand_num), rand_num


def theoretical_average(values, probabilities):
    return sum(
        value * probability
        for value, probability in zip(values, probabilities)
    )


def get_distribution_tables():

    demand_cdf = calculate_cdf(DEMAND_PROBABILITIES)
    lead_cdf = calculate_cdf(LEAD_TIME_PROBABILITIES)

    demand_table = []

    for i in range(len(DEMAND_VALUES)):
        demand_table.append({
            "Demand": DEMAND_VALUES[i],
            "Probability": DEMAND_PROBABILITIES[i],
            "CDF": demand_cdf[i]
        })

    lead_time_table = []

    for i in range(len(LEAD_TIME_VALUES)):
        lead_time_table.append({
            "Lead Time": LEAD_TIME_VALUES[i],
            "Probability": LEAD_TIME_PROBABILITIES[i],
            "CDF": lead_cdf[i]
        })

    return demand_table, lead_time_table
