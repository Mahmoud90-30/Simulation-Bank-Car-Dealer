"""Bank probability distributions and random-variate generation (Member 1)."""

import random
from typing import Dict, Iterable, List, Optional


class BankDistributions:
    """Generate bank arrivals and customer types with isolated streams."""

    INTER_ARRIVAL_TABLE = [
        {"value": 0, "prob": 0.15},
        {"value": 1, "prob": 0.25},
        {"value": 2, "prob": 0.25},
        {"value": 3, "prob": 0.35},
    ]
    CUSTOMER_TYPE_TABLE = [
        {"value": "account", "prob": 0.30},
        {"value": "cash", "prob": 0.70},
    ]

    def __init__(self, seed: Optional[int] = None) -> None:
        self.iat_rng = random.Random(None if seed is None else seed)
        type_seed = None if seed is None else seed + 100000
        self.type_rng = random.Random(type_seed)

        self.inter_arrival_table = [dict(row) for row in self.INTER_ARRIVAL_TABLE]
        self.customer_type_table = [dict(row) for row in self.CUSTOMER_TYPE_TABLE]
        self.inter_arrival_cdf = self.build_cdf(self.inter_arrival_table)
        self.customer_type_cdf = self.build_cdf(self.customer_type_table)

    @staticmethod
    def build_cdf(dist_table: Iterable[Dict]) -> List[Dict]:
        """Build exact [low, high) intervals and validate probabilities."""
        table = list(dist_table)
        if not table or any(row["prob"] < 0 for row in table):
            raise ValueError("A distribution must contain non-negative probabilities.")
        if abs(sum(row["prob"] for row in table) - 1.0) > 1e-9:
            raise ValueError("Distribution probabilities must sum to 1.")
        result = []
        cumulative = 0.0
        for row in table:
            low = cumulative
            cumulative += row["prob"]
            result.append({
                "value": row["value"],
                "prob": row["prob"],
                "cdf": round(cumulative, 10),
                "low": round(low, 10),
                "high": 1.0 if row is table[-1] else round(cumulative, 10),
            })
        return result

    @staticmethod
    def sample_from_cdf(cdf_list: List[Dict], rand_num: float) -> object:
        """Sample using half-open CDF intervals."""
        if not 0.0 <= rand_num < 1.0:
            raise ValueError("rand_num must be in [0, 1).")
        for entry in cdf_list:
            if entry["low"] <= rand_num < entry["high"]:
                return entry["value"]
        return cdf_list[-1]["value"]

    def generate_inter_arrival_time(self, rand_num: Optional[float] = None) -> tuple:
        u = self.iat_rng.random() if rand_num is None else rand_num
        return self.sample_from_cdf(self.inter_arrival_cdf, u), u

    def generate_customer_type(self, rand_num: Optional[float] = None) -> tuple:
        u = self.type_rng.random() if rand_num is None else rand_num
        return self.sample_from_cdf(self.customer_type_cdf, u), u

    def get_theoretical_avg_inter_arrival(self) -> float:
        """Return E[IAT]."""
        return sum(row["value"] * row["prob"] for row in self.inter_arrival_table)

    def generate_arrivals(self, num_customers: int) -> List[Dict]:
        """Generate arrivals; customer 1 is at time zero and has IAT zero."""
        arrivals = []
        current_time = 0.0
        for customer_id in range(1, num_customers + 1):
            if customer_id == 1:
                iat, rand_iat = 0, None
            else:
                iat, rand_iat = self.generate_inter_arrival_time()
                current_time += iat
            customer_type, rand_type = self.generate_customer_type()
            arrivals.append({
                "customer_id": customer_id,
                "rand_iat": None if rand_iat is None else round(rand_iat, 6),
                "inter_arrival_time": iat,
                "arrival_time": current_time,
                "rand_type": round(rand_type, 6),
                "customer_type": customer_type,
            })
        return arrivals
