"""Probability distributions and random-number mapping for the dealer model."""

import random

DEMAND_VALUES = [0, 1, 2, 3]
DEMAND_PROBABILITIES = [0.20, 0.34, 0.36, 0.10]

LEAD_TIME_VALUES = [1, 2, 3]
LEAD_TIME_PROBABILITIES = [0.40, 0.35, 0.25]


def calculate_cdf(probabilities):
    cdf = []
    total = 0

    for probability in probabilities:
        total += probability
        cdf.append(round(total, 2))

    return cdf


def generate_demand(rng=None):
    rng = rng or random

    return rng.choices(
        DEMAND_VALUES,
        weights=DEMAND_PROBABILITIES
    )[0]


def generate_lead_time(rng=None):
    rng = rng or random

    return rng.choices(
        LEAD_TIME_VALUES,
        weights=LEAD_TIME_PROBABILITIES
    )[0]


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
