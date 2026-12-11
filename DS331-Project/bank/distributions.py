import random


class BankDistributions:
    """
    Handles probability distributions, CDF calculations, random variate generation,
    and theoretical averages for the Bank Multi-Channel Queue simulation (Member 1).
    """

    def __init__(self, seed=None):
        if seed is not None:
            random.seed(seed)

        # Table 1: Time between Arrivals (Minutes) & Probabilities
        self.inter_arrival_table = [
            {"value": 0, "prob": 0.15},
            {"value": 1, "prob": 0.25},
            {"value": 2, "prob": 0.25},
            {"value": 3, "prob": 0.35},
        ]

        # Customer Type Probabilities: 0.3 Account-related, 0.7 Cash deposit/withdraw
        self.customer_type_table = [
            {"value": "account", "prob": 0.30},
            {"value": "cash", "prob": 0.70},
        ]

        # Precompute CDF ranges
        self.inter_arrival_cdf = self.build_cdf(self.inter_arrival_table)
        self.customer_type_cdf = self.build_cdf(self.customer_type_table)

    @staticmethod
    def build_cdf(dist_table):
        """Builds cumulative distribution ranges [low, high) from a probability table."""
        cdf_list = []
        cumulative = 0.0
        for row in dist_table:
            low = round(cumulative, 4)
            cumulative = round(cumulative + row["prob"], 4)
            cdf_list.append({
                "value": row["value"],
                "prob": row["prob"],
                "cdf": cumulative,
                "low": low,
                "high": cumulative,
            })
        return cdf_list

    @staticmethod
    def sample_from_cdf(cdf_list, rand_num=None):
        """Maps a random number in [0, 1) to a value using the CDF table."""
        if rand_num is None:
            rand_num = random.random()
        for entry in cdf_list:
            if entry["low"] <= rand_num < entry["high"]:
                return entry["value"], rand_num
        return cdf_list[-1]["value"], rand_num

    def generate_inter_arrival_time(self, rand_num=None):
        """Generates a single inter-arrival time and returns (time, random_number)."""
        return self.sample_from_cdf(self.inter_arrival_cdf, rand_num)

    def generate_customer_type(self, rand_num=None):
        """Generates customer service type ('account' or 'cash') and returns (type, random_number)."""
        return self.sample_from_cdf(self.customer_type_cdf, rand_num)

    def get_theoretical_avg_inter_arrival(self):
        """Calculates theoretical expected inter-arrival time: E[X] = sum(x * P(x))."""
        return sum(row["value"] * row["prob"] for row in self.inter_arrival_table)

    def generate_arrivals(self, num_customers):
        """
        Generates arrival records for a given number of customers.
        First customer arrives at clock = 0.
        """
        arrivals = []
        current_arrival_time = 0

        for cust_id in range(1, num_customers + 1):
            if cust_id == 1:
                iat, r_iat = 0, None
            else:
                iat, r_iat = self.generate_inter_arrival_time()
                current_arrival_time += iat

            cust_type, r_type = self.generate_customer_type()

            arrivals.append({
                "customer_id": cust_id,
                "rand_iat": round(r_iat, 4) if r_iat is not None else "-",
                "inter_arrival_time": iat,
                "arrival_time": current_arrival_time,
                "rand_type": round(r_type, 4),
                "customer_type": cust_type,
            })

        return arrivals
