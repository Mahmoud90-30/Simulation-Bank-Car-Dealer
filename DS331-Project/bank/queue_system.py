from collections import deque


class Customer:
    """Represents a bank customer moving through arrival, queue, and service."""

    def __init__(self, customer_id, arrival_time, inter_arrival_time, customer_type,
                 rand_iat=None, rand_type=None):
        self.customer_id = customer_id
        self.arrival_time = arrival_time
        self.inter_arrival_time = inter_arrival_time
        self.customer_type = customer_type  # 'account' or 'cash'
        self.rand_iat = rand_iat
        self.rand_type = rand_type

        # Routing & Queue tracking (Member 1)
        self.assigned_station = None  # 'drive_in', 'inside_teller', or 'customer_service'
        self.overflowed_to_inside = False
        self.queue_enter_time = arrival_time
        self.service_start_time = None
        self.waiting_time = 0

        # Service tracking (To be populated by Member 2)
        self.service_time = None
        self.completion_time = None
        self.departure_time = None  # Customer leaves the bank when service is completed.
        self.server_id = None


class BankQueueSystem:
    """
    Manages FCFS queues, customer routing, Drive-in capacity (max 2 waiting cars),
    and queue length tracking (Member 1).
    """

    DRIVE_IN_QUEUE_CAPACITY = 2  # Room for 2 additional waiting cars

    def __init__(self, num_drive_in=1, num_inside_teller=1, num_customer_service=1):
        self.queues = {
            "drive_in": deque(),
            "inside_teller": deque(),
            "customer_service": deque(),
        }
        self.server_counts = {
            "drive_in": num_drive_in,
            "inside_teller": num_inside_teller,
            "customer_service": num_customer_service,
        }
        # Track max queue length and time-weighted queue area for average queue length (Bonus)
        self.max_queue_lengths = {
            "drive_in": 0,
            "inside_teller": 0,
            "customer_service": 0,
        }
        self.area_under_queue = {
            "drive_in": 0.0,
            "inside_teller": 0.0,
            "customer_service": 0.0,
        }
        self.last_event_time = 0.0

    def update_time_weighted_stats(self, current_time):
        """Updates area under Q(t) curve before any queue state changes (Bonus)."""
        dt = current_time - self.last_event_time
        if dt > 0:
            for station, q in self.queues.items():
                self.area_under_queue[station] += len(q) * dt
            self.last_event_time = current_time

    def route_customer(self, customer):
        """
        Determines target service station:
        - 'account' -> 'customer_service'
        - 'cash' -> 'drive_in' if waiting queue < 2, else overflow to 'inside_teller'
        """
        if customer.customer_type == "account":
            customer.assigned_station = "customer_service"
        else:
            # Cash deposit/withdraw
            if len(self.queues["drive_in"]) < self.DRIVE_IN_QUEUE_CAPACITY:
                customer.assigned_station = "drive_in"
            else:
                customer.assigned_station = "inside_teller"
                customer.overflowed_to_inside = True
        return customer.assigned_station

    def enqueue(self, customer, current_time):
        """Adds customer to the routed FCFS queue and updates max queue length."""
        self.update_time_weighted_stats(current_time)
        station = self.route_customer(customer)
        customer.queue_enter_time = current_time
        self.queues[station].append(customer)

        current_len = len(self.queues[station])
        if current_len > self.max_queue_lengths[station]:
            self.max_queue_lengths[station] = current_len
        return station

    def dequeue(self, station, current_time):
        """Removes and returns the next FCFS customer from the specified station queue."""
        self.update_time_weighted_stats(current_time)
        if self.queues[station]:
            customer = self.queues[station].popleft()
            customer.service_start_time = current_time
            customer.waiting_time = current_time - customer.queue_enter_time
            return customer
        return None

    def has_waiting(self, station):
        return len(self.queues[station]) > 0

    def queue_length(self, station):
        return len(self.queues[station])
