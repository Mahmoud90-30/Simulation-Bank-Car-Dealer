"""FCFS queue and routing model for the bank (Member 1)."""

from collections import deque
from typing import Deque, Dict, Optional


class Customer:
    """One customer entity and its bank journey."""

    def __init__(
        self,
        customer_id: int,
        arrival_time: float,
        inter_arrival_time: int,
        customer_type: str,
        rand_iat: Optional[float],
        rand_type: float,
    ) -> None:
        self.customer_id = customer_id
        self.arrival_time = arrival_time
        self.inter_arrival_time = inter_arrival_time
        self.customer_type = customer_type
        self.rand_iat = rand_iat
        self.rand_type = rand_type
        self.assigned_station: Optional[str] = None
        self.overflowed_to_inside = False
        self.queue_enter_time = arrival_time
        self.service_start_time: Optional[float] = None
        self.waiting_time = 0.0
        self.service_time: Optional[float] = None
        self.rand_service: Optional[float] = None
        self.completion_time: Optional[float] = None
        self.departure_time: Optional[float] = None
        self.server_id: Optional[str] = None


class BankQueueSystem:
    """Track three FCFS queues and their maximum waiting lengths."""

    DRIVE_IN_QUEUE_CAPACITY = 2

    def __init__(self, num_drive_in: int = 1, num_inside_teller: int = 1,
                 num_customer_service: int = 1, queue_capacity: int = 2) -> None:
        if queue_capacity < 0:
            raise ValueError("queue_capacity must be non-negative")
        if min(num_drive_in, num_inside_teller, num_customer_service) <= 0:
            raise ValueError("Each bank station must have at least one server")
        self.DRIVE_IN_QUEUE_CAPACITY = queue_capacity
        self.server_counts = {
            "drive_in": num_drive_in,
            "inside_teller": num_inside_teller,
            "customer_service": num_customer_service,
        }
        self.queues: Dict[str, Deque[Customer]] = {
            "drive_in": deque(),
            "inside_teller": deque(),
            "customer_service": deque(),
        }
        self.max_queue_lengths = {station: 0 for station in self.queues}
        self.area_under_queue = {station: 0.0 for station in self.queues}
        self.last_event_time = 0.0

    def route_customer(self, customer: Customer, drive_in_available: bool = False) -> str:
        """Route accounts to CSE; cash to drive-in or overflow to inside teller."""
        if customer.customer_type == "account":
            customer.assigned_station = "customer_service"
            return "customer_service"
        # FIX (review): queue capacity limits waiting cars only; a free teller can
        # always take the arriving car directly, including when capacity is zero.
        if drive_in_available or len(self.queues["drive_in"]) < self.DRIVE_IN_QUEUE_CAPACITY:
            customer.assigned_station = "drive_in"
            return "drive_in"
        customer.assigned_station = "inside_teller"
        customer.overflowed_to_inside = True
        return "inside_teller"

    def enqueue(self, customer: Customer, current_time: float) -> str:
        """Append a customer to the routed queue and update waiting max."""
        self.update_time_weighted_stats(current_time)
        station = self.route_customer(customer)
        self.enqueue_at(station, customer, current_time)
        return station

    def enqueue_at(self, station: str, customer: Customer, current_time: float) -> None:
        """Enqueue at a previously selected station without routing a second time."""
        self.update_time_weighted_stats(current_time)
        customer.assigned_station = station
        customer.queue_enter_time = current_time
        self.queues[station].append(customer)
        length = len(self.queues[station])
        self.max_queue_lengths[station] = max(
            self.max_queue_lengths[station], length
        )

    def dequeue(self, station: str) -> Optional[Customer]:
        """Return the next customer in FCFS order."""
        return self.queues[station].popleft() if self.queues[station] else None

    def has_waiting(self, station: str) -> bool:
        return bool(self.queues[station])

    def queue_length(self, station: str) -> int:
        return len(self.queues[station])

    def update_time_weighted_stats(self, current_time: float) -> None:
        elapsed = current_time - self.last_event_time
        if elapsed > 0:
            for station, queue in self.queues.items():
                self.area_under_queue[station] += len(queue) * elapsed
        self.last_event_time = current_time
