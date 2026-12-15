"""Bank simulation controller (Members 1, 2, and 5 integration)."""

import random
from typing import Dict, Optional

from .bank_statistics import BankStatistics
from .distributions import BankDistributions
from .queue_system import BankQueueSystem, Customer
from .service_process import BankServiceProcess


class BankSimulationController:
    """Run one reproducible bank simulation replication."""

    def __init__(
        self,
        num_customers: int = 1000,
        num_drive_in: int = 1,
        num_inside_teller: int = 1,
        num_customer_service: int = 1,
        seed: Optional[int] = None,
        service_provider: Optional[BankServiceProcess] = None,
        queue_capacity: int = 2,
    ) -> None:
        if num_customers <= 0:
            raise ValueError("num_customers must be greater than zero")
        self.num_customers = num_customers
        self.distributions = BankDistributions(seed=seed)
        service_seed = None if seed is None else seed + 200000
        self.service_provider = service_provider or BankServiceProcess(seed=service_seed)
        self.queue_system = BankQueueSystem(
            num_drive_in=num_drive_in,
            num_inside_teller=num_inside_teller,
            num_customer_service=num_customer_service,
            queue_capacity=queue_capacity,
        )
        self.servers_free_at = {
            station: [0.0] * count
            for station, count in self.queue_system.server_counts.items()
        }
        self.server_busy_time = {
            station: [0.0] * count
            for station, count in self.queue_system.server_counts.items()
        }
        self.customers = []
        self.total_sim_time = 0.0

    def _start_available(self, station: str, current_time: float) -> None:
        """Start queued customers on free servers in FCFS order."""
        while self.queue_system.has_waiting(station):
            available_index = min(
                (i for i, free_at in enumerate(self.servers_free_at[station])
                 if free_at <= current_time),
                key=lambda i: self.servers_free_at[station][i],
                default=None,
            )
            if available_index is None:
                break
            customer = self.queue_system.queues[station][0]
            start = max(customer.queue_enter_time,
                        self.servers_free_at[station][available_index])
            self._schedule_queued_customer(station, available_index, start)
        self.queue_system.update_time_weighted_stats(current_time)

    def _schedule_queued_customer(self, station: str, server_index: int,
                                  start: float) -> None:
        """Schedule the FCFS head customer on a particular server."""
        # Integrate the queue length immediately before the departure from the
        # waiting line, at the actual service-start event time.
        self.queue_system.update_time_weighted_stats(start)
        customer = self.queue_system.dequeue(station)
        customer.rand_service = self.service_provider.rng.random()
        service_time = self.service_provider.generate_service_time(station, customer.rand_service)
        customer.service_start_time = start
        customer.waiting_time = max(0.0, start - customer.arrival_time)
        customer.service_time = service_time
        customer.completion_time = start + service_time
        customer.departure_time = customer.completion_time
        customer.server_id = f"{station}_{server_index + 1}"
        self.servers_free_at[station][server_index] = customer.completion_time
        self.server_busy_time[station][server_index] += service_time

    def _next_queued_start(self):
        """Find the next queued service start across all stations."""
        candidates = []
        for station_order, station in enumerate(self.queue_system.queues):
            if not self.queue_system.has_waiting(station):
                continue
            server_index = min(
                range(len(self.servers_free_at[station])),
                key=lambda i: self.servers_free_at[station][i],
            )
            customer = self.queue_system.queues[station][0]
            start = max(customer.queue_enter_time,
                        self.servers_free_at[station][server_index])
            candidates.append((start, station_order, station, server_index))
        return min(candidates) if candidates else None

    def _start_waiting_through(self, current_time: float) -> None:
        """Process queued service starts in chronological order through a time."""
        while True:
            candidate = self._next_queued_start()
            if candidate is None or candidate[0] > current_time:
                self.queue_system.update_time_weighted_stats(current_time)
                return
            start, _, station, server_index = candidate
            self._schedule_queued_customer(station, server_index, start)

    def _get_free_server(self, station: str, current_time: float) -> Optional[int]:
        for index, free_at in enumerate(self.servers_free_at[station]):
            if free_at <= current_time:
                return index
        return None

    def _start_direct(self, customer: Customer, station: str,
                      server_index: int, current_time: float) -> None:
        customer.assigned_station = station
        customer.queue_enter_time = current_time
        start = max(current_time, self.servers_free_at[station][server_index])
        customer.rand_service = self.service_provider.rng.random()
        service_time = self.service_provider.generate_service_time(station, customer.rand_service)
        customer.service_start_time = start
        customer.waiting_time = 0.0
        customer.service_time = service_time
        customer.completion_time = start + service_time
        customer.departure_time = customer.completion_time
        customer.server_id = f"{station}_{server_index + 1}"
        self.servers_free_at[station][server_index] = customer.completion_time
        self.server_busy_time[station][server_index] += service_time

    def _drain_all_queues(self) -> None:
        """Start every remaining waiting customer at the earliest available server."""
        while True:
            candidate = self._next_queued_start()
            if candidate is None:
                return
            start, _, station, server_index = candidate
            self._schedule_queued_customer(station, server_index, start)

    def run(self) -> Dict:
        """Execute the run and return display-ready metrics."""
        arrivals = self.distributions.generate_arrivals(self.num_customers)
        for record in arrivals:
            arrival_time = record["arrival_time"]
            self._start_waiting_through(arrival_time)

            customer = Customer(
                customer_id=record["customer_id"],
                arrival_time=arrival_time,
                inter_arrival_time=record["inter_arrival_time"],
                customer_type=record["customer_type"],
                rand_iat=record["rand_iat"],
                rand_type=record["rand_type"],
            )
            self.customers.append(customer)

            drive_in_available = self._get_free_server("drive_in", arrival_time) is not None
            station = self.queue_system.route_customer(customer, drive_in_available)

            server_index = self._get_free_server(station, arrival_time)
            if server_index is not None:
                self._start_direct(customer, station, server_index, arrival_time)
            else:
                self.queue_system.enqueue_at(station, customer, arrival_time)

        self._drain_all_queues()

        self.total_sim_time = max(
            (customer.completion_time for customer in self.customers
             if customer.completion_time is not None),
            default=0.0,
        )
        self.queue_system.update_time_weighted_stats(self.total_sim_time)

        statistics = BankStatistics(
            customers=self.customers,
            queue_system=self.queue_system,
            distributions=self.distributions,
            total_sim_time=self.total_sim_time,
            service_provider=self.service_provider,
            server_busy_time=self.server_busy_time,
        )
        return statistics.summary()
