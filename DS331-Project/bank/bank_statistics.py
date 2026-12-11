class BankStatistics:
    """
    Computes queue, waiting-time, inter-arrival, and bonus metrics for Member 1
    (and leaves clear hooks for Member 2 service/idle metrics).
    """

    STATIONS = ["drive_in", "inside_teller", "customer_service"]

    def __init__(self, customers, queue_system, distributions, total_sim_time):
        self.customers = customers
        self.queue_system = queue_system
        self.distributions = distributions
        self.total_sim_time = total_sim_time

    def get_station_customers(self, station):
        return [c for c in self.customers if c.assigned_station == station]

    def average_waiting_time_per_queue(self):
        """Requirement: Average waiting time in each of the 3 queues."""
        result = {}
        for station in self.STATIONS:
            custs = self.get_station_customers(station)
            result[station] = (
                sum(c.waiting_time for c in custs) / len(custs) if custs else 0.0
            )
        return result

    def average_waiting_time_all(self):
        """Requirement: Average waiting time for all customers."""
        if not self.customers:
            return 0.0
        return sum(c.waiting_time for c in self.customers) / len(self.customers)

    def max_queue_length_per_queue(self):
        """Requirement: Maximum queue length for each queue."""
        return dict(self.queue_system.max_queue_lengths)

    def probability_of_waiting_per_queue(self):
        """Requirement: Probability that customers wait (waiting_time > 0) at each queue."""
        result = {}
        for station in self.STATIONS:
            custs = self.get_station_customers(station)
            if not custs:
                result[station] = 0.0
            else:
                waited = sum(1 for c in custs if c.waiting_time > 0)
                result[station] = waited / len(custs)
        return result

    def compare_inter_arrival_times(self):
        """Requirement: Compare theoretical vs experimental average inter-arrival time."""
        theoretical = self.distributions.get_theoretical_avg_inter_arrival()
        if len(self.customers) <= 1:
            experimental = 0.0
        else:
            # Exclude first customer (arrives at t=0)
            iats = [c.inter_arrival_time for c in self.customers[1:]]
            experimental = sum(iats) / len(iats)
        return {
            "theoretical_avg_iat": round(theoretical, 4),
            "experimental_avg_iat": round(experimental, 4),
            "difference": round(abs(theoretical - experimental), 4),
        }

    # --- BONUS FEATURES (Member 1) ---
    def max_waiting_time_per_queue(self):
        """Bonus: Maximum waiting time for customers at each queue."""
        result = {}
        for station in self.STATIONS:
            custs = self.get_station_customers(station)
            result[station] = max((c.waiting_time for c in custs), default=0.0)
        return result

    def average_queue_length_per_queue(self):
        """Bonus: Time-average queue length for each queue."""
        if self.total_sim_time <= 0:
            return {s: 0.0 for s in self.STATIONS}
        return {
            station: round(self.queue_system.area_under_queue[station] / self.total_sim_time, 4)
            for station in self.STATIONS
        }

    def get_first_10_customers_table(self):
        """Requirement: Arrival and routing information for the first 10 customers."""
        rows = []
        for c in self.customers[:10]:
            rows.append({
                "Customer ID": c.customer_id,
                "Rand (IAT)": c.rand_iat,
                "IAT": c.inter_arrival_time,
                "Arrival Time": c.arrival_time,
                "Rand (Type)": c.rand_type,
                "Service Type": c.customer_type,
                "Routed Station": c.assigned_station,
                "Overflowed": "Yes" if c.overflowed_to_inside else "No",
                "Service Start": c.service_start_time,
                "Waiting Time": c.waiting_time,
                "Service Time": c.service_time,
                "Completion Time": c.completion_time,
            })
        return rows

    def summary(self):
        """Returns a dictionary of all Member 1 mandatory and bonus statistics."""
        return {
            "avg_waiting_time_per_queue": self.average_waiting_time_per_queue(),
            "avg_waiting_time_all": self.average_waiting_time_all(),
            "max_queue_length": self.max_queue_length_per_queue(),
            "prob_wait_per_queue": self.probability_of_waiting_per_queue(),
            "inter_arrival_comparison": self.compare_inter_arrival_times(),
            "bonus_max_waiting_time": self.max_waiting_time_per_queue(),
            "bonus_avg_queue_length": self.average_queue_length_per_queue(),
            "first_10_customers": self.get_first_10_customers_table(),
        }
