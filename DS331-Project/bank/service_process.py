"""Service-time distributions and random service-time generation (Member 2)."""

import random


class BankServiceProcess:
    """Generates service times for the bank's three service stations.

    Drive-in and inside tellers share the teller distribution. Customer service
    employees use the account/customer-service distribution.
    """

    TELLER_TABLE = (
        {"value": 2, "prob": 0.20},
        {"value": 3, "prob": 0.30},
        {"value": 4, "prob": 0.50},
    )
    CUSTOMER_SERVICE_TABLE = (
        {"value": 4, "prob": 0.20},
        {"value": 6, "prob": 0.50},
        {"value": 8, "prob": 0.30},
    )
    STATIONS = ("drive_in", "inside_teller", "customer_service")

    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.distributions = {
            "drive_in": [dict(row) for row in self.TELLER_TABLE],
            "inside_teller": [dict(row) for row in self.TELLER_TABLE],
            "customer_service": [dict(row) for row in self.CUSTOMER_SERVICE_TABLE],
        }
        self.cdfs = {
            station: self.build_cdf(table)
            for station, table in self.distributions.items()
        }

    @staticmethod
    def build_cdf(distribution):
        """Return CDF rows with [low, high) random-number intervals."""
        total_probability = sum(row["prob"] for row in distribution)
        if not distribution or any(row["prob"] < 0 for row in distribution):
            raise ValueError("A distribution must contain non-negative probabilities.")
        if abs(total_probability - 1.0) > 1e-9:
            raise ValueError("Distribution probabilities must sum to 1.")

        result = []
        cumulative = 0.0
        for row in distribution:
            low = cumulative
            cumulative += row["prob"]
            result.append({
                "value": row["value"],
                "prob": row["prob"],
                "cdf": round(cumulative, 10),
                "low": round(low, 10),
                "high": round(cumulative, 10),
            })
        result[-1]["cdf"] = result[-1]["high"] = 1.0
        return result

    def generate_service_time(self, station, rand_num=None):
        """Sample a service duration (minutes) for the requested station."""
        if station not in self.cdfs:
            raise ValueError(
                f"Unknown station {station!r}. Expected one of: {', '.join(self.STATIONS)}"
            )
        if rand_num is None:
            rand_num = self.rng.random()
        if not 0.0 <= rand_num <= 1.0:
            raise ValueError("rand_num must be between 0 and 1 inclusive.")
        for row in self.cdfs[station]:
            if row["low"] <= rand_num < row["high"]:
                return row["value"]
        return self.cdfs[station][-1]["value"]

    def get_theoretical_average(self, station):
        """Calculate E[S] = sum(service time * probability)."""
        if station not in self.distributions:
            raise ValueError(f"Unknown station: {station}")
        return sum(row["value"] * row["prob"] for row in self.distributions[station])

    def get_distribution_table(self, station):
        """Return a copy of the probability table for a station."""
        if station not in self.distributions:
            raise ValueError(f"Unknown station: {station}")
        return [dict(row) for row in self.distributions[station]]

    def get_cdf_table(self, station):
        """Return a copy of the CDF table for a station."""
        if station not in self.cdfs:
            raise ValueError(f"Unknown station: {station}")
        return [dict(row) for row in self.cdfs[station]]
