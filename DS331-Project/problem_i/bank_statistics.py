class BankStatistics:
    """
    Computes queue, waiting-time, inter-arrival, and bonus metrics for Member 1
    (and leaves clear hooks for Member 2 service/idle metrics).
    """

    STATIONS = ["drive_in", "inside_teller", "customer_service"]

    def __init__(self, customers, queue_system, distributions, total_sim_time,
                 service_provider=None, server_busy_time=None):
        self.customers = customers
        self.queue_system = queue_system
        self.distributions = distributions
        self.total_sim_time = total_sim_time
        self.service_provider = service_provider
        self.server_busy_time = server_busy_time or {
            station: [0.0] * count
            for station, count in queue_system.server_counts.items()
        }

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

    def get_customer_table(self, customers=None):
        """Return display-ready records for the selected customers."""
        rows = []
        for c in self.customers if customers is None else customers:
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
                "Rand (Service)": None if c.rand_service is None else round(c.rand_service, 6),
                "Completion Time": c.completion_time,
                "Departure Time": c.departure_time,
                "Server ID": c.server_id,
            })
        return rows

    def get_first_10_customers_table(self):
        """Requirement: Arrival and routing information for the first 10 customers."""
        return self.get_customer_table(self.customers[:10])


    # --- MEMBER 2: SERVICE-TIME AND EMPLOYEE-PERFORMANCE METRICS ---
    def average_service_time_per_station(self):
        """Experimental average service duration at each station."""
        result = {}
        for station in self.STATIONS:
            times = [c.service_time for c in self.get_station_customers(station)
                     if c.service_time is not None]
            result[station] = round(sum(times) / len(times), 4) if times else 0.0
        return result

    def average_service_time_by_customer_type(self):
        """Average service time for cash/teller and account/customer-service customers."""
        teller_times = [c.service_time for c in self.customers
                        if c.assigned_station in ("drive_in", "inside_teller")
                        and c.service_time is not None]
        account_times = [c.service_time for c in self.customers
                         if c.assigned_station == "customer_service"
                         and c.service_time is not None]
        return {
            "cash_teller": round(sum(teller_times) / len(teller_times), 4) if teller_times else 0.0,
            "account_customer_service": round(sum(account_times) / len(account_times), 4) if account_times else 0.0,
        }

    def theoretical_vs_experimental_service_time(self):
        """Compare observed service averages with the distribution expectations."""
        result = {}
        for station in self.STATIONS:
            theoretical = self.service_provider.get_theoretical_average(station)
            experimental = self.average_service_time_per_station()[station]
            result[station] = {
                "theoretical_average": round(theoretical, 4),
                "experimental_average": experimental,
                "absolute_difference": round(abs(theoretical - experimental), 4),
            }
        teller_values = [c.service_time for c in self.customers
                         if c.assigned_station in ("drive_in", "inside_teller")
                         and c.service_time is not None]
        teller_avg = sum(teller_values) / len(teller_values) if teller_values else 0.0
        result["all_tellers_combined"] = {
            "theoretical_average": round(self.service_provider.get_theoretical_average("drive_in"), 4),
            "experimental_average": round(teller_avg, 4),
            "absolute_difference": round(abs(self.service_provider.get_theoretical_average("drive_in") - teller_avg), 4),
        }
        return result

    def employee_idle_and_utilization(self):
        """Calculate busy/idle time and utilization for every employee and station."""
        result = {}
        for station in self.STATIONS:
            busy_times = self.server_busy_time.get(station, [])
            employee_rows = []
            for index, busy in enumerate(busy_times, start=1):
                available = self.total_sim_time
                idle = max(0.0, available - busy)
                utilization = (busy / available * 100.0) if available > 0 else 0.0
                employee_rows.append({
                    "server_id": f"{station}_{index}",
                    "busy_time": round(busy, 4),
                    "idle_time": round(idle, 4),
                    "idle_percentage": round((idle / available * 100.0) if available > 0 else 0.0, 2),
                    "utilization_percentage": round(utilization, 2),
                })
            total_busy = sum(busy_times)
            total_available = self.total_sim_time * len(busy_times)
            total_idle = max(0.0, total_available - total_busy)
            result[station] = {
                "employee_count": len(busy_times),
                "total_busy_time": round(total_busy, 4),
                "total_idle_time": round(total_idle, 4),
                "idle_portion": round((total_idle / total_available) if total_available > 0 else 0.0, 6),
                "utilization_portion": round((total_busy / total_available) if total_available > 0 else 0.0, 6),
                "idle_percentage": round((total_idle / total_available * 100.0) if total_available > 0 else 0.0, 2),
                "utilization_percentage": round((total_busy / total_available * 100.0) if total_available > 0 else 0.0, 2),
                "employees": employee_rows,
            }
        return result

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
            "customer_log": self.get_customer_table(),
            "average_service_time_per_station": self.average_service_time_per_station(),
            "average_service_time_by_customer_type": self.average_service_time_by_customer_type(),
            "service_time_comparison": self.theoretical_vs_experimental_service_time(),
            "service_time_distributions": {
                station: {
                    "probability_table": self.service_provider.get_distribution_table(station),
                    "cdf_table": self.service_provider.get_cdf_table(station),
                    "theoretical_average": round(self.service_provider.get_theoretical_average(station), 4),
                }
                for station in self.STATIONS
            },
            "employee_performance": self.employee_idle_and_utilization(),
        }

