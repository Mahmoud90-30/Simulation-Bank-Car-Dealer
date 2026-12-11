from .distributions import BankDistributions
from .queue_system import Customer, BankQueueSystem
from .bank_statistics import BankStatistics


class BankSimulationController:
    """
    Coordinates the Bank Multi-Channel Queue simulation.
    Member 1 handles arrivals, routing, FCFS queues, and queue statistics.
    Member 2 hooks in service-time distributions and server idle/utilization tracking.
    """

    def __init__(self, num_customers=100, num_drive_in=1, num_inside_teller=1,
                 num_customer_service=1, seed=None, service_provider=None):
        self.num_customers = num_customers
        self.distributions = BankDistributions(seed=seed)
        self.queue_system = BankQueueSystem(
            num_drive_in=num_drive_in,
            num_inside_teller=num_inside_teller,
            num_customer_service=num_customer_service,
        )
        # Member 2 can pass their service generator object here; otherwise uses fallback
        self.service_provider = service_provider

        # Track when each server becomes free (list of completion times per station)
        self.servers_free_at = {
            "drive_in": [0.0] * num_drive_in,
            "inside_teller": [0.0] * num_inside_teller,
            "customer_service": [0.0] * num_customer_service,
        }
        self.customers = []
        self.total_sim_time = 0.0

    def _get_service_time(self, station):
        """
        Calls Member 2's service time generator if provided,
        otherwise falls back to Table 2 & Table 3 distributions for standalone testing.
        """
        if self.service_provider is not None:
            return self.service_provider.generate_service_time(station)

        if station in ("drive_in", "inside_teller"):
            table = [{"value": 2, "prob": 0.20}, {"value": 3, "prob": 0.30}, {"value": 4, "prob": 0.50}]
        else:
            table = [{"value": 4, "prob": 0.20}, {"value": 6, "prob": 0.50}, {"value": 8, "prob": 0.30}]
        cdf = self.distributions.build_cdf(table)
        val, _ = self.distributions.sample_from_cdf(cdf)
        return val

    def _advance_clock_to(self, target_time):
        """Processes any service completions that occur up to target_time in FCFS order."""
        while True:
            next_station = None
            next_server_idx = None
            earliest_time = target_time + 1

            for station, times in self.servers_free_at.items():
                if self.queue_system.has_waiting(station):
                    for idx, free_time in enumerate(times):
                        if free_time <= target_time and free_time < earliest_time:
                            earliest_time = free_time
                            next_station = station
                            next_server_idx = idx

            if next_station is None:
                break

            # Dequeue next FCFS customer and start service at earliest_time
            cust = self.queue_system.dequeue(next_station, earliest_time)
            service_time = self._get_service_time(next_station)
            cust.service_time = service_time
            cust.completion_time = earliest_time + service_time
            cust.server_id = f"{next_station}_{next_server_idx + 1}"
            self.servers_free_at[next_station][next_server_idx] = cust.completion_time

    def run(self):
        """Executes the full simulation and returns Member 1 statistics summary."""
        raw_arrivals = self.distributions.generate_arrivals(self.num_customers)

        for record in raw_arrivals:
            arrival_t = record["arrival_time"]
            # First process any queued customers whose servers became free before this arrival
            self._advance_clock_to(arrival_t)

            customer = Customer(
                customer_id=record["customer_id"],
                arrival_time=arrival_t,
                inter_arrival_time=record["inter_arrival_time"],
                customer_type=record["customer_type"],
                rand_iat=record["rand_iat"],
                rand_type=record["rand_type"],
            )
            self.customers.append(customer)
            self.queue_system.enqueue(customer, arrival_t)

            # Immediately assign to a server if one is free right now
            self._advance_clock_to(arrival_t)

        # Drain remaining customers in queues after all arrivals have occurred
        self._advance_clock_to(float("inf"))

        all_completion_times = [c.completion_time for c in self.customers if c.completion_time is not None]
        self.total_sim_time = max(all_completion_times) if all_completion_times else 0.0
        self.queue_system.update_time_weighted_stats(self.total_sim_time)

        stats = BankStatistics(self.customers, self.queue_system, self.distributions, self.total_sim_time)
        return stats.summary()
